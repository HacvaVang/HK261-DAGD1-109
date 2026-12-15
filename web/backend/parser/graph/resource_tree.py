"""
resource_tree.py
Dựng cây quan hệ tài nguyên (Resource Tree) từ danh sách endpoint đã có depends_on.

Mỗi node là một đoạn path:
  - namespace  : tiền tố không phải tài nguyên (vd '/identity/api/v2'); chuỗi namespace
                 không có endpoint được gộp thành một node
  - collection : tập tài nguyên (vd '/pet', '/community/posts')
  - item       : một tài nguyên cụ thể, segment là {param} (vd '/pet/{petId}')
  - action     : thao tác đặt tên bằng động từ (vd 'uploadImage', 'add_vehicle', 'findByStatus')

Mỗi thao tác trên node được gán nhãn CRUD: list | create | read | update | delete | action.
Node item có 'id_sources': endpoint nào cung cấp giá trị id (lấy từ depends_on), để dựng
chuỗi gọi kiểu "tạo -> đọc/sửa/xóa" (nền cho kịch bản BOLA).

Input : list[dict] endpoint đã qua attach_depends_on (có endpoint_id, depends_on).
Output: dict {"root": node, "stats": {...}}
"""
import re
from typing import Any, Dict, List, Optional

from .dependency_graph import (CREATE_VERBS, STOP_SEGMENTS, _param_resource,
                               _singular, _words)

DELETE_VERBS = {"delete", "remove", "destroy"}
UPDATE_VERBS = {"update", "edit", "change", "reset", "modify", "set", "upload", "apply"}
READ_VERBS = {"get", "find", "search", "list", "check", "receive", "download", "export", "view"}
OTHER_VERBS = {"validate", "verify", "convert", "contact", "login", "logout", "signin", "signout",
               "buy", "order", "return", "share", "send", "forget", "forgot", "resend", "refresh"}
ACTION_VERBS = CREATE_VERBS | DELETE_VERBS | UPDATE_VERBS | READ_VERBS | OTHER_VERBS
# 'order', 'return' vừa là danh từ vừa là động từ: chỉ coi là động từ khi đứng đầu VÀ còn từ khác phía sau
AMBIGUOUS = {"order", "return", "share", "set", "check", "list", "view", "export"}


def _is_param(seg: str) -> bool:
    return seg.startswith("{") and seg.endswith("}")


def _verb_of(seg: str) -> Optional[str]:
    """Động từ đứng đầu segment, nếu có: 'add_vehicle' -> 'add', 'findByStatus' -> 'find'."""
    ws = _words(seg)
    if not ws or ws[0] not in ACTION_VERBS:
        return None
    if ws[0] in AMBIGUOUS and len(ws) == 1:
        return None
    return ws[0]


FILLER = {"by", "with", "for", "of", "to", "from"}
VERSION_RE = re.compile(r"^v\d+(\.\d+)*$")


def _sing(w: str) -> str:
    return w if w.endswith(("us", "ss", "is")) else _singular(w)   # status, address, analysis


def _noun_of(seg: str) -> Optional[str]:
    """Danh từ chính của segment. 'findByStatus' -> None (phần sau 'by' chỉ là điều kiện lọc)."""
    if VERSION_RE.match(seg.lower()):
        return None
    ws = _words(seg)
    for f in FILLER:
        if f in ws:
            ws = ws[:ws.index(f)]
    ws = [w for w in ws if w not in ACTION_VERBS and w not in STOP_SEGMENTS]
    return _sing(ws[-1]) if ws else None


def _new_node(segment: str, path: str) -> Dict[str, Any]:
    return {"segment": segment, "path": path, "kind": None, "resource": None, "id_param": None,
            "operations": [], "id_sources": [], "children": {}}


def _response_shape(ep: dict) -> Optional[str]:
    """Hình dạng response 2xx đầu tiên có schema: 'array' | 'object' | None (không rõ).
    Object bọc mảng ở tầng đầu ({"articles": [...], "count": n}) vẫn tính là 'array'."""
    for r in ep.get("responses") or []:
        if not str(r.get("status_code", "")).startswith("2"):
            continue
        sch = r.get("json_schema")
        if not sch:
            continue
        if sch.get("type") == "array":
            return "array"
        if sch.get("type") == "object":
            props = sch.get("properties") or {}
            if any((v or {}).get("type") == "array" for v in props.values()):
                return "array"
            return "object"
        return None
    return None


def _op_action(kind: str, method: str, verb: Optional[str], ep: Optional[dict] = None) -> str:
    if verb:
        if verb in CREATE_VERBS:
            return "create"
        if verb in DELETE_VERBS:
            return "delete"
        if verb in UPDATE_VERBS:
            return "update"
        if verb in READ_VERBS:
            return "list" if method == "GET" else "action"
        return "action"
    if method == "DELETE":
        return "delete"
    if method in ("PUT", "PATCH"):
        return "update"
    if kind == "item":
        return "read" if method == "GET" else "update"
    if method == "GET":
        # GET đơn thể (/me, /profile, /user/dashboard): đường dẫn không kết thúc bằng {id}
        # nhưng response là một đối tượng, không phải danh sách -> read (luật thêm 2026-12-15)
        return "read" if ep is not None and _response_shape(ep) == "object" else "list"
    return "create"   # collection / namespace


# ------------------------------------------------------------------------ dựng cây
def _insert(root: dict, ep: dict) -> None:
    node, path = root, ""
    for seg in [s for s in ep["path"].split("/") if s]:
        path += "/" + seg
        node = node["children"].setdefault(seg, _new_node(seg, path))
    node["operations"].append(ep)


def _classify(node: dict, parent: Optional[dict]) -> None:
    seg = node["segment"]
    children = list(node["children"].values())
    inherited = parent["resource"] if parent else None      # 'books/v1', 'orders/all' dùng tên của cha
    if _is_param(seg):
        node["kind"] = "item"
        node["id_param"] = seg[1:-1]
        node["resource"] = _param_resource(node["id_param"]) or inherited
    elif _verb_of(seg):
        node["kind"] = "action"
        node["resource"] = _noun_of(seg) or inherited
    elif node["operations"] or any(_is_param(c["segment"]) for c in children) \
            or (parent and parent["kind"] in ("item", "collection")):
        node["kind"] = "collection"
        node["resource"] = _noun_of(seg) or inherited
    else:
        node["kind"] = "namespace"
        node["resource"] = _noun_of(seg) or inherited    # chỉ để truyền tên xuống con, không in ra
    for c in children:
        _classify(c, node)


def _id_sources(node: dict) -> List[dict]:
    """Producer của id_param, gom từ depends_on của mọi endpoint trong cây con."""
    best: Dict[str, dict] = {}
    stack = [node]
    while stack:
        n = stack.pop()
        stack.extend(n["children"].values())
        for ep in n["operations"]:
            for d in ep.get("depends_on", []):
                if d["param"] != node["id_param"] or d["location"] != "path":
                    continue
                if d["kind"] not in ("resource_id", "path_structure"):
                    continue
                cur = best.get(d["producer"])
                if cur is None or d["score"] > cur["score"]:
                    best[d["producer"]] = {"producer": d["producer"], "producer_field": d["producer_field"],
                                           "kind": d["kind"], "confidence": d["confidence"],
                                           "score": d["score"]}
    return sorted(best.values(), key=lambda x: (-x["score"], x["producer"]))


def _finalize(node: dict) -> dict:
    verb = _verb_of(node["segment"]) if node["kind"] == "action" else None
    out = {
        "segment": node["segment"],
        "path": node["path"],
        "kind": node["kind"],
        "resource": node["resource"] if node["kind"] != "namespace" else None,
        "id_param": node["id_param"],
        "operations": [{"endpoint_id": ep["endpoint_id"], "method": ep["method"],
                        "action": _op_action(node["kind"], ep["method"], verb, ep),
                        "auth_required": bool(ep.get("auth_required"))}
                       for ep in sorted(node["operations"], key=lambda e: e["method"])],
        "id_sources": _id_sources(node) if node["kind"] == "item" else [],
        "children": [_finalize(c) for c in sorted(node["children"].values(), key=lambda c: c["segment"])],
    }
    return out


def _compress(node: dict) -> dict:
    """Gộp chuỗi namespace không có thao tác: '/identity' > 'api' > 'v2'  ->  'identity/api/v2'."""
    node["children"] = [_compress(c) for c in node["children"]]
    while (node["kind"] == "namespace" and not node["operations"] and len(node["children"]) == 1
           and node["children"][0]["kind"] == "namespace"):
        child = node["children"][0]
        seg = child["segment"] if node["segment"] == "/" else f"{node['segment']}/{child['segment']}"
        node.update({**child, "segment": seg})
    return node


def _stats(root: dict) -> Dict[str, Any]:
    kinds: Dict[str, int] = {}
    items_without_source = []
    stack = [root]
    while stack:
        n = stack.pop()
        stack.extend(n["children"])
        kinds[n["kind"]] = kinds.get(n["kind"], 0) + 1
        if n["kind"] == "item" and not n["id_sources"]:
            items_without_source.append(n["path"])
    return {"nodes_by_kind": kinds, "items_without_id_source": sorted(items_without_source)}


def build_resource_tree(endpoints: List[dict]) -> Dict[str, Any]:
    root = _new_node("/", "/")
    for ep in endpoints:
        _insert(root, ep)
    root["kind"] = "namespace"
    for c in root["children"].values():
        _classify(c, root)
    tree = _compress(_finalize(root))
    return {"root": tree, "stats": _stats(tree)}


def render_text(tree: Dict[str, Any]) -> str:
    """In cây dạng text để xem nhanh / đưa vào prompt."""
    lines: List[str] = []

    def walk(n: dict, depth: int) -> None:
        ops = ", ".join(f"{o['method']}:{o['action']}{'*' if o['auth_required'] else ''}" for o in n["operations"])
        label = f"{'  ' * depth}{n['segment']}  [{n['kind']}" + (f" {n['resource']}" if n["resource"] else "") + "]"
        if ops:
            label += f"  {ops}"
        if n["id_sources"]:
            label += "  id<- " + " | ".join(s["producer"] for s in n["id_sources"][:3])
        lines.append(label)
        for c in n["children"]:
            walk(c, depth + 1)

    walk(tree["root"], 0)
    return "\n".join(lines)
