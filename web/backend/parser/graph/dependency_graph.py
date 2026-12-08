"""
dependency_graph.py
Suy ra quan hệ phụ thuộc giữa các endpoint từ output của extractor
("endpoint B cần giá trị X, mà X do endpoint A trả về").

Ba loại cạnh:
  - auth_token     : endpoint cần auth  -> endpoint đăng nhập cấp token
  - resource_id    : tham số (path/query/body) -> field trong response của endpoint khác
  - path_structure : tham số path {p} -> endpoint có path == phần đứng trước {p}
                     (dự phòng khi spec không mô tả response, vd FastAPI)

Đây là HEURISTIC. Mỗi cạnh có score, confidence và evidence để kiểm tra lại.
Input : list[dict] từ extractor.extract_endpoints (hoặc EndpointModel.model_dump()).
Output: dict {"edges": [...], "stats": {...}}
"""
import re
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

MIN_SCORE = 3          # dưới ngưỡng này thì bỏ cạnh
MAX_PRODUCERS = 5      # tối đa số producer giữ lại cho mỗi (consumer, param)
MAX_DEPTH = 1          # field lồng sâu hơn mức này bị coi là "nhúng", không dùng

STOP_SEGMENTS = {"api", "v1", "v2", "v3", "v4", "all", "new", "recent", "list", "lists",
                 "get", "add", "create", "update", "delete", "receive"}
GENERIC_BODY_NAMES = {"email", "password", "name", "number", "username", "title", "content",
                      "message", "status", "type", "amount", "quantity", "description",
                      "price", "first_name", "last_name", "phone", "address", "comment"}
TOKEN_FIELDS = {"token", "access_token", "accesstoken", "auth_token", "authtoken",
                "jwt", "id_token", "idtoken"}
LOGIN_HINT = re.compile(r"login|signin|sign-in|authenticate|/token|session", re.I)
NUMERIC = {"integer", "number"}
CREATE_VERBS = {"add", "create", "new", "register", "signup", "sign"}
# query/body chỉ coi là "tham chiếu tới thứ khác" khi tên kết thúc bằng id/uuid/code/vin/key/ref/pin.
# Văn bản tự do (problem_details, image_url, video_name...) do người dùng nhập, không phải phụ thuộc.
REF_RE = re.compile(r"(id|uuid|code|vin|key|ref|pin)$")
# Hậu tố tham chiếu ngoài id/uuid: 'referral_code' -> field 'code' của endpoint nói về 'referral'.
REF_SUFFIXES = {"code", "key", "ref", "pin"}
# Định danh tài khoản trong body của thao tác SỬA (PUT/PATCH/DELETE): trỏ tới tài khoản có sẵn,
# không phải dữ liệu người dùng nhập (khác với register/login, nơi chính người dùng gõ vào).
IDENTITY_BODY_NAMES = {"username"}
UPDATE_METHODS = {"PUT", "PATCH", "DELETE"}


def _is_ref_name(name: str) -> bool:
    return bool(REF_RE.search(re.sub(r"[^a-z0-9]", "", name.lower())))


# ----------------------------------------------------------------- tiện ích tên
def endpoint_id(e: dict) -> str:
    return f"{e['method']} {e['path']}"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _words(name: str) -> List[str]:
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return [w for w in re.split(r"[_\-\s]+", name.lower()) if w]


def _singular(w: str) -> str:
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        return w[:-1]
    return w


def _param_resource(name: str) -> Optional[str]:
    """'vehicleId' -> 'vehicle', 'order_id' -> 'order', 'mechanic_code' -> None."""
    w = _words(name)
    if len(w) >= 2 and w[-1] in ("id", "uuid"):
        return _singular("_".join(w[:-1]))
    return None


def _static_segments(path: str) -> List[str]:
    return [s for s in path.split("/") if s and not s.startswith("{")]


def _path_resources(path: str) -> set:
    out = set()
    for seg in _static_segments(path):
        for w in _words(seg):
            w = _singular(w)
            if w not in STOP_SEGMENTS:
                out.add(w)
    return out


def _last_resource(path: str) -> set:
    segs = _static_segments(path)
    if not segs:
        return set()
    return {_singular(w) for w in _words(segs[-1]) if _singular(w) not in STOP_SEGMENTS}


# ------------------------------------------------------------ làm phẳng schema
def _flatten(schema: Any, path: str = "", depth: int = 0, container: Optional[str] = None,
             out: Optional[list] = None) -> List[dict]:
    """Trả list field lá: {path, name, depth, container, type, format}.
    depth     = số đối tượng/mảng thuộc tính bao quanh field ('id' ở gốc: 0; 'products[].id': 1).
    container = key (số ít) của đối tượng/mảng bao quanh gần nhất."""
    out = [] if out is None else out
    if not isinstance(schema, dict):
        return out
    t = schema.get("type")
    if t == "array":
        return _flatten(schema.get("items"), path + "[]", depth, container, out)
    if "properties" in schema or t == "object":
        for k, v in (schema.get("properties") or {}).items():
            child = f"{path}.{k}" if path else k
            if _is_container(v):
                _flatten(v, child, depth + 1, _singular_key(k), out)
            else:
                out.append({"path": child, "name": k, "depth": depth, "container": container,
                            "type": v.get("type") if isinstance(v, dict) else None,
                            "format": v.get("format") if isinstance(v, dict) else None})
        return out
    if path:   # mảng các giá trị đơn: '[].uuid' không xảy ra ở đây, bỏ qua
        return out
    return out


def _is_container(v: Any) -> bool:
    return isinstance(v, dict) and (v.get("type") in ("object", "array") or "properties" in v)


def _singular_key(k: str) -> str:
    return "_".join(_singular(w) if i == len(_words(k)) - 1 else w for i, w in enumerate(_words(k)))


def _response_fields(e: dict) -> List[dict]:
    fields = []
    for r in e.get("responses", []):
        if str(r.get("status_code", "")).startswith("2") and r.get("json_schema"):
            fields += _flatten(r["json_schema"])
    return fields


def _prev_resource(path: str, pname: str) -> Optional[str]:
    segs = path.split("/")
    for i, seg in enumerate(segs):
        if seg == "{" + pname + "}" and i > 0:
            ws = [_singular(w) for w in _words(segs[i - 1])]
            return ws[-1] if ws else None
    return None


def _consumer_params(e: dict) -> List[dict]:
    out = []
    for p in e.get("path_params", []):
        d = {"name": p["name"], "location": "path", "type": p.get("type"), "format": p.get("format")}
        if _norm(p["name"]) in ("id", "uuid"):
            d["resource"] = _prev_resource(e["path"], p["name"])     # {id} trần: hỏi segment đứng trước
        out.append(d)
    for p in e.get("query_params", []):
        out.append({"name": p["name"], "location": "query", "type": p.get("type"), "format": p.get("format")})
    rb = e.get("request_body")
    if rb and rb.get("json_schema"):
        for f in _flatten(rb["json_schema"]):
            if f["depth"] <= 1:
                out.append({"name": f["name"], "location": "body", "type": f["type"], "format": f["format"]})
    return out


def _own_param_names(e: dict) -> set:
    """Tên các giá trị endpoint tự NHẬN vào: path, query, và với thao tác SỬA (PUT/PATCH) cả field
    cấp 0 của body. Thao tác sửa nhận X rồi trả lại X, nên không phải nguồn của X.
    Không áp dụng cho POST: endpoint tạo mới nhận định danh do client chọn (POST /user {username})
    và chính nó sinh ra tài khoản đó, nên vẫn là nguồn."""
    names = [p["name"] for p in e.get("path_params", []) + e.get("query_params", [])]
    rb = e.get("request_body")
    if e.get("method") in UPDATE_METHODS and rb and rb.get("json_schema"):
        names += [f["name"] for f in _flatten(rb["json_schema"]) if f["depth"] == 0]
    return {_norm(n) for n in names}


VERSION_SEG = re.compile(r"^v\d+(\.\d+)*$", re.I)
# Đuôi chung của danh từ ghép: 'menu_item' là phần tử của 'menu'. 'pet_type' KHÔNG phải phần tử của 'pet'.
GENERIC_TAILS = {"item", "entry", "element", "record"}


def _collection_base(path: str) -> str:
    """'/store/order/{orderId}' -> '/store/order' (bỏ các {param} ở cuối).
    Bỏ cả đoạn phiên bản: '/v2/pets' và '/pets' là cùng một collection."""
    segs = [s for s in path.rstrip("/").split("/") if not VERSION_SEG.match(s)]
    while segs and segs[-1].startswith("{"):
        segs.pop()
    return "/".join(segs)


def _echoed_inputs(by_id: dict) -> Dict[str, set]:
    """Theo từng collection: tên các tham số query/body (dạng tham chiếu) mà collection NHẬN vào.
    Vd POST /store/order nhận petId -> response của /store/order và /store/order/{orderId} có petId
    chỉ là giá trị được trả lại (khóa ngoại), không phải nơi sinh ra petId."""
    out: Dict[str, set] = defaultdict(set)
    for e in by_id.values():
        names = [p["name"] for p in e.get("query_params", [])]
        rb = e.get("request_body")
        if rb and rb.get("json_schema"):
            # cấp 1: phần tử của mảng con, vd POST /orders {items: [{menu_item_id}]}
            names += [f["name"] for f in _flatten(rb["json_schema"]) if f["depth"] <= 1]
        out[_collection_base(e["path"])] |= {_norm(n) for n in names if _is_ref_name(n)}
    return out


# --------------------------------------------------------------------- chấm điểm
def _score(param: dict, f: dict, prod: dict, cons: dict) -> Tuple[int, List[str]]:
    score, ev = 0, []
    pname = _norm(param["name"])
    fname = _norm(f["name"])
    res = param.get("resource") or _param_resource(param["name"])
    bare_id = pname in ("id", "uuid")
    exact = fname == pname and not bare_id
    if f["depth"] > MAX_DEPTH:
        return 0, []                       # field lồng sâu: dữ liệu "nhúng", không dùng làm nguồn

    if exact:
        score += 3
        ev.append(f"tên field trùng tên tham số ({f['path']})")
    elif fname in ("id", "uuid") and res:
        prod_res = _path_resources(prod["path"])
        parts = res.split("_")
        # danh từ ghép 'menu_item' -> 'menu'; chỉ khi phần sau là đuôi chung ('pet_type' giữ nguyên)
        head = parts[0] if len(parts) > 1 and set(parts[1:]) <= GENERIC_TAILS else res
        if f["container"] == res and f["depth"] <= MAX_DEPTH:
            score += 3
            ev.append(f"'{f['path']}' nằm trong đối tượng '{res}'")
        elif (res in prod_res or head in prod_res) and f["depth"] == 0:
            score += 2
            ev.append(f"path của producer nói về '{res if res in prod_res else head}' và trả '{f['path']}'")
    else:
        w = _words(param["name"])
        if (len(w) >= 2 and w[-1] in REF_SUFFIXES and fname == w[-1] and f["depth"] == 0
                and set(_singular(x) for x in w[:-1]) <= _path_resources(prod["path"])):
            score += 2                     # 'referral_code' <- field 'code' của /referral-code
            ev.append(f"path của producer nói về '{'_'.join(w[:-1])}' và trả '{f['path']}'")
    if score <= 0:
        return 0, []

    pt, ft = param.get("type"), f.get("type")
    if pt and ft and pt != "any" and ft != "any":
        if pt == ft or (pt in NUMERIC and ft in NUMERIC):
            pass
        else:
            score -= 1
            ev.append(f"kiểu khác nhau ({pt} và {ft})")
    if param.get("format") == "uuid" and fname == "uuid":
        score += 1
        ev.append("cùng là uuid")
    if prod["method"] == "POST":
        score += 1
        ev.append("producer là POST (tạo mới)")
    elif prod["method"] == "GET" and not prod.get("path_params"):
        score += 1
        ev.append("producer là GET danh sách")
    return score, ev


def _confidence(score: int) -> str:
    return "high" if score >= 5 else "medium"


def _is_creator(c: dict) -> bool:
    """POST mà segment cuối có động từ tạo mới: add_vehicle, signup, register..."""
    if c["method"] != "POST":
        return False
    segs = _static_segments(c["path"])
    return bool(segs) and bool({w for w in _words(segs[-1])} & CREATE_VERBS)


def _creates_same(c: dict, prod: dict, f: dict) -> bool:
    mine = _path_resources(c["path"])
    if f["container"]:
        return f["container"] in mine
    return bool(_last_resource(prod["path"]) & mine)


# ------------------------------------------------------------------------- main
def build_dependency_graph(endpoints: List[dict]) -> Dict[str, Any]:
    by_id = {endpoint_id(e): e for e in endpoints}
    resp_fields = {eid: _response_fields(e) for eid, e in by_id.items()}
    echoed = _echoed_inputs(by_id)
    edges: List[dict] = []

    # ---- 1. resource_id: tham số <- field của response ----
    for cid, c in by_id.items():
        for p in _consumer_params(c):
            identity = (p["location"] == "body" and c["method"] in UPDATE_METHODS
                        and _norm(p["name"]) in IDENTITY_BODY_NAMES)
            if (not identity and p["location"] == "body"
                    and _norm(p["name"]) in {_norm(g) for g in GENERIC_BODY_NAMES}):
                continue
            if not identity and p["location"] in ("body", "query") and not _is_ref_name(p["name"]):
                continue
            if _norm(p["name"]) in ("id", "uuid") and not p.get("resource"):
                continue                                  # id trần ở body/query: quá mơ hồ
            cands = []
            for pid, prod in by_id.items():
                if pid == cid:
                    continue
                if prod["method"] == "DELETE":
                    continue                      # response của DELETE là đối tượng vừa xóa, không phải nguồn
                if _norm(p["name"]) in _own_param_names(prod):
                    continue                      # producer chính nó cần giá trị này
                if _norm(p["name"]) in echoed[_collection_base(prod["path"])]:
                    continue                      # collection nhận giá trị này làm input: response chỉ trả lại
                creator = _is_creator(c)
                best = None
                for f in resp_fields[pid]:
                    if _norm(f["name"]) in {_norm(t) for t in TOKEN_FIELDS}:
                        continue                  # token đăng nhập do quy tắc auth xử lý
                    if (prod["method"] in ("POST", "PUT", "PATCH") and "[]" in f["path"]
                            and not f["path"].startswith("[]")):
                        # phần tử của MẢNG nhúng trong response của thao tác ghi (POST /owners -> pets[].id):
                        # mảng con rỗng khi vừa tạo, hoặc chỉ là input được trả lại. Đối tượng nhúng đơn lẻ
                        # (author.vehicleid của POST /posts) vẫn là nguồn vì server điền vào.
                        continue
                    if creator and p["location"] != "path" and _creates_same(c, prod, f):
                        continue                  # endpoint đang tạo tài nguyên này: giá trị do người dùng nhập
                    s, ev = _score(p, f, prod, c)
                    if s >= MIN_SCORE and (best is None or s > best[0]):
                        best = (s, ev, f)
                if best:
                    cands.append((best[0], pid, best[2], best[1]))
            cands.sort(key=lambda x: (-x[0], x[1]))
            for s, pid, f, ev in cands[:MAX_PRODUCERS]:
                edges.append({"consumer": cid, "param": p["name"], "location": p["location"],
                              "producer": pid, "producer_field": f["path"], "kind": "resource_id",
                              "confidence": _confidence(s), "score": s, "evidence": ev})

    # ---- 2. path_structure: dự phòng cho path param chưa có cạnh ----
    covered = {(e["consumer"], e["param"]) for e in edges}
    for cid, c in by_id.items():
        segs = c["path"].split("/")
        for i, seg in enumerate(segs):
            m = re.fullmatch(r"\{(.+)\}", seg)
            if not m or (cid, m.group(1)) in covered:
                continue
            prefix = "/".join(segs[:i])
            for pid, prod in by_id.items():
                if prod["path"] == prefix and pid != cid and prod["method"] in ("GET", "POST"):
                    edges.append({"consumer": cid, "param": m.group(1), "location": "path",
                                  "producer": pid, "producer_field": None, "kind": "path_structure",
                                  "confidence": "medium", "score": 3,
                                  "evidence": [f"path của producer ('{prefix}') đứng ngay trước {{{m.group(1)}}}"]})

    # ---- 3. auth_token ----
    login = _find_login(by_id, resp_fields)
    if login:
        for cid, c in by_id.items():
            if c.get("auth_required") and cid != login[0]:
                edges.append({"consumer": cid, "param": "Authorization", "location": "header",
                              "producer": login[0], "producer_field": login[1], "kind": "auth_token",
                              "confidence": "high" if login[1] else "medium",
                              "score": 5 if login[1] else 3,
                              "evidence": ["endpoint yêu cầu xác thực; producer cấp token đăng nhập"]})

    kinds = defaultdict(int)
    for e in edges:
        kinds[e["kind"]] += 1
    return {"edges": edges, "stats": {"endpoints": len(by_id), "edges": len(edges), "by_kind": dict(kinds),
                                      "login_endpoint": login[0] if login else None}}


def _find_login(by_id: dict, resp_fields: dict) -> Optional[Tuple[str, Optional[str]]]:
    """Chọn endpoint cấp token: ưu tiên path có 'login' và response có field token."""
    best = None
    for eid, e in by_id.items():
        if e.get("auth_required"):
            continue
        tok = next((f for f in resp_fields[eid] if _norm(f["name"]) in {_norm(t) for t in TOKEN_FIELDS}), None)
        hint = bool(LOGIN_HINT.search(e["path"]))
        if not tok and not (hint and e["method"] == "POST"):
            continue
        rank = (0 if e["path"].rstrip("/").endswith("login") else 1,
                0 if tok else 1,
                0 if e["method"] == "POST" else 1,
                len(e["path"]))
        if best is None or rank < best[0]:
            best = (rank, eid, tok["path"] if tok else None)
    return (best[1], best[2]) if best else None


def attach_depends_on(endpoints: List[dict], graph: Dict[str, Any]) -> List[dict]:
    """Gắn edges vào từng endpoint dưới key 'depends_on' (không đổi key sẵn có)."""
    by_consumer = defaultdict(list)
    for e in graph["edges"]:
        by_consumer[e["consumer"]].append({k: v for k, v in e.items() if k != "consumer"})
    for ep in endpoints:
        ep["endpoint_id"] = endpoint_id(ep)
        ep["depends_on"] = by_consumer.get(ep["endpoint_id"], [])
    return endpoints