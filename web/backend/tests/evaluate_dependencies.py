"""
Đo độ chính xác Dependency Graph so với ground truth viết tay.
Chạy từ thư mục backend/:   python tests/evaluate_dependencies.py [-v]

Định nghĩa:
  Recall    = số quan hệ ground truth được tìm thấy (có ít nhất 1 cạnh trùng producer chấp nhận) / tổng ground truth
  Precision = số cạnh sinh ra có (consumer, param) trong ground truth và producer được chấp nhận / tổng cạnh sinh ra
Auth được đo RIÊNG vì quá dễ (mọi endpoint có auth đều trỏ về login), gộp vào sẽ làm đẹp số liệu.
"""
import json, sys
from pathlib import Path
import yaml

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from parser.extractors.endpoint_extractor import extract_endpoints
from parser.graph.dependency_graph import build_dependency_graph, endpoint_id
from fastapi_old_spec import build as build_fastapi

VERBOSE = "-v" in sys.argv


def load_spec(name):
    if name.startswith("(dựng"):
        return build_fastapi()
    text = (HERE / name).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def evaluate(gt_file):
    gt = json.loads((HERE / "ground_truth" / gt_file).read_text(encoding="utf-8"))
    eps = extract_endpoints(load_spec(gt["spec"]))
    graph = build_dependency_graph(eps)
    edges = graph["edges"]

    # ---- non-auth ----
    gt_map = {(g["consumer"], g["param"]): set(g["accepted_producers"]) for g in gt["nonauth"]}
    na = [e for e in edges if e["kind"] != "auth_token"]
    hit = {k for k in gt_map if any(e["consumer"] == k[0] and e["param"] == k[1] and e["producer"] in gt_map[k] for e in na)}
    good = [e for e in na if e["producer"] in gt_map.get((e["consumer"], e["param"]), set())]
    bad = [e for e in na if e not in good]
    missed = [k for k in gt_map if k not in hit]

    # ---- auth ----
    auth_ok = set(gt["auth"]["producers"])
    auth_consumers = [endpoint_id(e) for e in eps if e["auth_required"]]
    auth_edges = {e["consumer"]: e for e in edges if e["kind"] == "auth_token"}
    auth_hit = [c for c in auth_consumers if c in auth_edges and auth_edges[c]["producer"] in auth_ok]
    if not auth_ok:                                   # spec không có endpoint cấp token: đúng là KHÔNG có cạnh auth
        auth_consumers = ["(không có)"] if not auth_edges else list(auth_edges)
        auth_hit = ["(không có)"] if not auth_edges else []

    r = {"app": gt["app"], "gt": len(gt_map), "hit": len(hit), "edges": len(na), "good": len(good),
         "auth_total": len(auth_consumers), "auth_hit": len(auth_hit)}
    print(f"\n=== {gt['app']}: {len(eps)} endpoint ===")
    print(f"  Không tính auth: recall {len(hit)}/{len(gt_map)} = {len(hit)/max(1,len(gt_map)):.0%}   "
          f"precision {len(good)}/{len(na)} = {len(good)/max(1,len(na)):.0%}")
    print(f"  Auth (riêng)   : {len(auth_hit)}/{len(auth_consumers)} endpoint trỏ đúng về login "
          f"({graph['stats']['login_endpoint']})")
    if missed:
        print("  BỎ SÓT:")
        for k in missed: print(f"    - {k[0]}  [{k[1]}]")
    if bad:
        print(f"  CẠNH THỪA / KHÔNG CÓ TRONG GROUND TRUTH ({len(bad)}):")
        for e in bad[:(99 if VERBOSE else 12)]:
            print(f"    - {e['consumer']} [{e['param']}] <- {e['producer']} ({e['producer_field']}) score={e['score']}")
    return r


if __name__ == "__main__":
    rows = [evaluate(f) for f in ("crapi.json", "vampi.json", "fastapi_old.json", "petstore.json", "restaurant.json", "petclinic.json")]
    g = sum(r["gt"] for r in rows); h = sum(r["hit"] for r in rows)
    e = sum(r["edges"] for r in rows); ok = sum(r["good"] for r in rows)
    print(f"\n### TỔNG (không tính auth): recall {h}/{g} = {h/g:.0%}   precision {ok}/{e} = {ok/e:.0%}")