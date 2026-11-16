"""
Đo đồ thị phụ thuộc mà RESTler suy ra (Compile/dependencies.json) bằng cùng ground truth và
cùng định nghĩa recall/precision với backend/tests/evaluate_dependencies.py (không tính auth).

Chạy trong container api, từ /app:
    python baseline/restler/evaluate_restler_deps.py baseline/restler/vampi/Compile/dependencies.json vampi.json
"""
import json
import sys
from pathlib import Path

GT_DIR = Path(__file__).resolve().parents[2] / "backend" / "tests" / "ground_truth"


def restler_edges(dep_file: Path):
    """Chỉ lấy các cạnh RESTler đã gắn được producer."""
    edges = []
    for path, methods in json.loads(dep_file.read_text(encoding="utf-8")).items():
        for method, locs in methods.items():
            for loc, items in locs.items():
                for d in items:
                    if not d.get("producer_endpoint"):
                        continue
                    edges.append({"consumer": f"{method.upper()} {path}", "param": d["consumer_param"],
                                  "location": loc,
                                  "producer": f"{d['producer_method'].upper()} {d['producer_endpoint']}",
                                  "producer_field": d.get("producer_resource_name")})
    return edges


def main(dep_file: str, gt_file: str):
    gt = json.loads((GT_DIR / gt_file).read_text(encoding="utf-8"))
    gt_map = {(g["consumer"], g["param"]): set(g["accepted_producers"]) for g in gt["nonauth"]}
    edges = restler_edges(Path(dep_file))
    hit = {k for k in gt_map if any(e["consumer"] == k[0] and e["param"] == k[1] and e["producer"] in gt_map[k]
                                    for e in edges)}
    good = [e for e in edges if e["producer"] in gt_map.get((e["consumer"], e["param"]), set())]
    print(f"=== RESTler: {gt['app']} ===")
    print(f"  recall {len(hit)}/{len(gt_map)} = {len(hit) / max(1, len(gt_map)):.0%}   "
          f"precision {len(good)}/{len(edges)} = {len(good) / max(1, len(edges)):.0%}")
    for k in gt_map:
        if k not in hit:
            print(f"  BỎ SÓT: {k[0]} [{k[1]}]")
    for e in edges:
        if e not in good:
            print(f"  THỪA  : {e['consumer']} [{e['param']}] <- {e['producer']} ({e['producer_field']})")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
