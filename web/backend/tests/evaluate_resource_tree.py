"""
Đo độ chính xác Resource Tree so với ground truth viết tay (tests/ground_truth/resource_tree/*.json).
Chạy từ thư mục backend/:   python tests/evaluate_resource_tree.py [-v]

Với mỗi operation trong ground truth:
  - Nhãn thao tác đúng   nếu action của operation trong cây thuộc accepted_actions
  - Tên tài nguyên đúng  nếu resource của node chứa operation thuộc accepted_resources
                         (chỉ chấm khi ground truth có accepted_resources, tức không phải null)
  - Phủ                  nếu operation có mặt trong cây
Đặc tả đánh dấu "blind": ground truth viết trước khi chạy parser; con số lần chạy đầu là con số chính thức.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from parser.pipeline import run

VERBOSE = "-v" in sys.argv
GT_DIR = HERE / "ground_truth" / "resource_tree"
ORDER = ["vampi", "restaurant", "crapi", "conduit"]


def norm(s):
    return None if s is None else s.lower().replace("-", "_")


def flatten(node, out):
    for op in node["operations"]:
        out[op["endpoint_id"]] = {"action": op["action"], "resource": norm(node["resource"]), "kind": node["kind"]}
    for c in node["children"]:
        flatten(c, out)
    return out


def evaluate(name):
    gt = json.loads((GT_DIR / f"{name}.json").read_text(encoding="utf-8"))
    spec_path = HERE / gt["spec"]
    result = run(spec_path.read_bytes(), filename=spec_path.name)
    tree = result.resource_tree.model_dump() if hasattr(result.resource_tree, "model_dump") else result.resource_tree
    got = flatten(tree["root"], {})

    n = len(gt["operations"])
    covered = act_ok = res_total = res_ok = 0
    wrong_act, wrong_res, missing = [], [], []
    for g in gt["operations"]:
        e = g["endpoint"]
        if e not in got:
            missing.append(e)
            continue
        covered += 1
        o = got[e]
        if o["action"] in g["accepted_actions"]:
            act_ok += 1
        else:
            wrong_act.append((e, o["action"], g["accepted_actions"]))
        if g["accepted_resources"] is not None:
            res_total += 1
            if o["resource"] in {norm(r) for r in g["accepted_resources"]}:
                res_ok += 1
            else:
                wrong_res.append((e, o["resource"], g["accepted_resources"]))

    tag = " (đặc tả mù)" if gt.get("blind") else ""
    print(f"=== {gt['app']}{tag}: {n} operation ===")
    print(f"  Phủ          : {covered}/{n}")
    print(f"  Nhãn thao tác: {act_ok}/{n} = {100 * act_ok / n:.0f}%")
    print(f"  Tên tài nguyên: {res_ok}/{res_total} = {100 * res_ok / res_total:.0f}%")
    if wrong_act:
        print(f"  NHÃN SAI ({len(wrong_act)}):")
        for e, a, acc in wrong_act:
            print(f"    - {e}: {a}  (đúng: {'|'.join(acc)})")
    if wrong_res:
        print(f"  TÀI NGUYÊN SAI ({len(wrong_res)}):")
        for e, r, acc in wrong_res:
            print(f"    - {e}: {r}  (đúng: {'|'.join(acc)})")
    if missing:
        print(f"  THIẾU TRONG CÂY: {missing}")
    print()
    return n, act_ok, res_total, res_ok, bool(gt.get("blind"))


if __name__ == "__main__":
    tot = [0, 0, 0, 0]
    for name in ORDER:
        n, a, rt, ro, blind = evaluate(name)
        if not blind:
            tot = [tot[0] + n, tot[1] + a, tot[2] + rt, tot[3] + ro]
    print(f"### TỔNG 3 lab (không mù): nhãn thao tác {tot[1]}/{tot[0]} = {100 * tot[1] / tot[0]:.0f}%   "
          f"tên tài nguyên {tot[3]}/{tot[2]} = {100 * tot[3] / tot[2]:.0f}%")
