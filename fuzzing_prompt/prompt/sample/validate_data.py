#!/usr/bin/env python3
"""Validate few-shot / eval JSONL files.

1. Every record is checked against record.schema.json.
2. Cross-record rules that JSON Schema cannot express are checked here:
   duplicate ids, id prefix vs target_category, input_modality vs input keys,
   duplicate inputs, and leakage between few-shot and eval (same app, same input).

Usage:
  python3 validate_data.py --schema record.schema.json \
      --fewshot sample_fewshot.jsonl --eval sample_eval.jsonl
Paths can be files or folders (folders are scanned for *.jsonl).
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft7Validator

def derive_modality(inp):
    """input_modality is not stored; it is derived from which keys `input` has."""
    spec = "spec_excerpt" in inp
    traffic = "request" in inp or "request_sequence" in inp
    if spec and traffic:
        return "spec_request_response"
    if spec:
        return "spec_only"
    if traffic:
        return "request_response"
    return None


def check_sequence(seq):
    """Ordering rules for request_sequence that JSON Schema cannot express."""
    steps = [x.get("step") for x in seq]
    if "probe" not in steps:
        return ["request_sequence needs at least one 'probe' step"]
    first = steps.index("probe")
    errs = []
    if any(st == "baseline" and i > first for i, st in enumerate(steps)):
        errs.append("a 'baseline' step comes after the first 'probe'")
    if any(st == "verify" and i < first for i, st in enumerate(steps)):
        errs.append("a 'verify' step comes before the first 'probe'")
    return errs


def app_of(rec):
    return (rec.get("origin") or "").split("/")[0] or None


EVAL_TARGET_PER_CATEGORY = 50   # soft target, warning only


def load(paths):
    out = []
    for p in map(Path, paths):
        files = sorted(p.rglob("*.jsonl")) if p.is_dir() else [p]
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip():
                    out.append((f"{f.name}:{n}", line))
    return out


def parse(lines, errors):
    recs = []
    for where, line in lines:
        try:
            recs.append((where, json.loads(line)))
        except json.JSONDecodeError as e:
            errors.append(f"{where}: invalid JSON ({e})")
    return recs


def input_hash(rec):
    blob = json.dumps(rec.get("input", {}), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def cat_number(category):
    m = re.match(r"API(\d+):", category or "")
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", required=True)
    ap.add_argument("--fewshot", nargs="*", default=[])
    ap.add_argument("--eval", nargs="*", default=[])
    ap.add_argument("--allow-shared-app", action="store_true",
                    help="do not fail when few-shot and eval use the same app")
    args = ap.parse_args()

    errors, warnings = [], []
    validator = Draft7Validator(json.loads(Path(args.schema).read_text(encoding="utf-8")))

    fewshot = parse(load(args.fewshot), errors)
    evals = parse(load(args.eval), errors)
    everything = [(w, r, "fewshot") for w, r in fewshot] + [(w, r, "eval") for w, r in evals]

    seen_ids, seen_hash = {}, {}
    for where, rec, expected_split in everything:
        for e in sorted(validator.iter_errors(rec), key=lambda x: list(x.path)):
            loc = ".".join(map(str, e.path)) or "(record)"
            if e.validator == "not" and list(e.path)[:1] == ["input"]:
                errors.append(f"{where}: input contains a source-code key (handler_code/source_code/supporting_code); "
                              "this project is black-box, keep code in ground_truth_basis instead")
            elif e.validator == "not":
                errors.append(
                    f"{where}: field not allowed for split '{rec.get('split')}' "
                    "(few-shot must not have annotation/expected_confidence_max; "
                    "eval must not have reasoning_trace/confidence)")
            else:
                errors.append(f"{where}: {loc}: {e.message[:160]}")
        if rec.get("split") != expected_split:
            errors.append(f"{where}: split is '{rec.get('split')}' but file was passed as --{expected_split}")

        rid = rec.get("id")
        if rid in seen_ids:
            errors.append(f"{where}: duplicate id '{rid}' (also {seen_ids[rid]})")
        seen_ids[rid] = where

        num = cat_number(rec.get("target_category"))
        if rid and num:
            prefix = f"api{num}_" if expected_split == "fewshot" else f"eval_api{num}_"
            if not rid.startswith(prefix):
                errors.append(f"{where}: id '{rid}' should start with '{prefix}' to match target_category")

        if derive_modality(rec.get("input", {})) is None:
            errors.append(f"{where}: input needs spec_excerpt and/or request/request_sequence (black-box inputs)")

        seq = rec.get("input", {}).get("request_sequence")
        if isinstance(seq, list) and all(isinstance(x, dict) for x in seq):
            for msg in check_sequence(seq):
                errors.append(f"{where}: {msg}")

        h = input_hash(rec)
        if h in seen_hash:
            kind = "LEAK" if seen_hash[h][1] != expected_split else "duplicate"
            errors.append(f"{where}: {kind} input, same as {seen_hash[h][0]}")
        seen_hash[h] = (where, expected_split)

    fs_apps = {app_of(r) for _, r in fewshot}
    ev_apps = {app_of(r) for _, r in evals}
    shared = (fs_apps & ev_apps) - {None}
    if shared:
        msg = f"few-shot and eval share app(s): {sorted(shared)} (use different apps to avoid optimistic scores)"
        (warnings if args.allow_shared_app else errors).append(msg)

    # Coverage reports
    cov = Counter((r.get("target_category"), r.get("type")) for _, r in fewshot)
    print("\nFew-shot coverage (target_category x type):")
    for (c, t), n in sorted(cov.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        print(f"  {c:45s} {t:22s} {n}")
    ev_cov = Counter(r.get("target_category") for _, r in evals)
    print("\nEval count per target_category:")
    for c, n in sorted(ev_cov.items(), key=lambda x: str(x[0])):
        print(f"  {c:45s} {n}")
        if n < EVAL_TARGET_PER_CATEGORY:
            warnings.append(f"eval has {n} cases for {c} (soft target {EVAL_TARGET_PER_CATEGORY})")

    print(f"\n{len(fewshot)} few-shot, {len(evals)} eval records checked.")
    for w in warnings:
        print("WARN :", w)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"FAILED ({len(errors)} errors)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
