import argparse, json
from .scenarizer import scenarize

def main():
    ap = argparse.ArgumentParser(prog="scenarization")
    ap.add_argument("llm_output"); ap.add_argument("--odg"); ap.add_argument("-o", "--out", default="scenarios.json")
    a = ap.parse_args()
    res = scenarize(json.load(open(a.llm_output)), json.load(open(a.odg)) if a.odg else None)
    json.dump(res, open(a.out, "w"), indent=2, ensure_ascii=False)
    print(f"{res['stats']['generated']}/{res['stats']['findings']} scenario -> {a.out}")
    for k, v in res["report"].items():
        for r in v: print(f"  [{k}] {r['finding']}: {r['reason']}")
main()
