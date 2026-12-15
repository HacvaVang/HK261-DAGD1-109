import argparse
import json
from pathlib import Path

from .context_loader import load_context
from .scenarizer import scenarize
from .template_library import TemplateLibrary
from .template_loader import load_templates


def main():
    parser = argparse.ArgumentParser(description="Generate Level 2 scenarios without sending HTTP requests")
    parser.add_argument("--ir", required=True)
    parser.add_argument("--semantic", required=True)
    parser.add_argument("--actors", required=True)
    parser.add_argument("--templates", default=str(Path(__file__).resolve().parents[1] / "templates"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    actors = json.loads(Path(args.actors).read_text(encoding="utf-8-sig"))
    result = scenarize(load_context(args.ir, args.semantic, actors), TemplateLibrary(load_templates(args.templates)))
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"generated": len(result["scenarios"]), "failed": len(result["report"]),
                      "coverage": result["coverage"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
