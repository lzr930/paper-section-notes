#!/usr/bin/env python3
"""Run the note builder on the three bundled benchmark cases and score structure."""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def quote_in_segments(quote: str, segments: list[dict]) -> bool:
    q = " ".join(quote.split())
    return any(q in " ".join(str(s.get("text", "")).split()) for s in segments)


def score_case(name: str) -> dict:
    case_dir = os.path.join(HERE, "cases", name)
    out_dir = os.path.join(HERE, "out", name)
    work_dir = os.path.join(HERE, "work", name)
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "build_notes.py"),
         "--input", case_dir, "--work", work_dir, "--output", out_dir, "--quiet"],
        text=True, capture_output=True, cwd=ROOT,
    )
    result_path = os.path.join(out_dir, "result.json")
    if not os.path.exists(result_path):
        return {"case": name, "status": "failed", "error": proc.stderr[-800:]}
    data = load(result_path)
    segments = data.get("segments", [])
    sections = data.get("sections", [])
    evidence = [e for s in sections for e in s.get("evidence", [])]
    kp_evidence = [e for k in data.get("knowledge_points", []) for e in k.get("evidence", [])]
    all_ev = evidence + kp_evidence
    quote_ok = sum(1 for e in all_ev if quote_in_segments(e.get("quote", ""), segments))
    outline = load(os.path.join(out_dir, "outline.json")) if os.path.exists(os.path.join(out_dir, "outline.json")) else []
    outline_titles = [s.get("title") for s in outline]
    sec_titles = [s.get("title") for s in sections]
    projected = [t for t in outline_titles if t in sec_titles]
    order_ok = projected == sec_titles
    card = data.get("paper_card", {})
    required_card = ("research_question", "data", "methods", "findings")
    card_ok = sum(1 for k in required_card if card.get(k) and not str(card.get(k)).startswith("No explicit "))
    return {
        "case": name,
        "case_id": data.get("case_id"),
        "status": data.get("status"),
        "exit_code": proc.returncode,
        "pages": data.get("source", {}).get("pages", 0),
        "sections": len(sections),
        "sections_with_evidence": sum(1 for s in sections if s.get("evidence")),
        "knowledge_points": len(data.get("knowledge_points", [])),
        "missing_key_fields": data.get("qa", {}).get("missing_key_fields", []),
        "anchor_coverage": round(sum(1 for e in all_ev if e.get("page") is not None and e.get("bbox")) / max(1, len(all_ev)), 4),
        "quote_fidelity": round(quote_ok / max(1, len(all_ev)), 4),
        "section_order_matches_outline": order_ok,
        "paper_card_field_coverage": round(card_ok / len(required_card), 4),
        "warnings": data.get("qa", {}).get("warnings", []),
    }


def main() -> int:
    names = sorted(os.listdir(os.path.join(HERE, "cases")))
    rows = [score_case(n) for n in names if os.path.isdir(os.path.join(HERE, "cases", n))]
    success = sum(1 for r in rows if r.get("status") == "success")
    partial = sum(1 for r in rows if r.get("status") == "partial")
    payload = {
        "generated_by": "benchmark/run_benchmark.py",
        "case_count": len(rows),
        "success": success,
        "partial": partial,
        "failed": sum(1 for r in rows if r.get("status") == "failed"),
        "mean_anchor_coverage": round(sum(r.get("anchor_coverage", 0) for r in rows) / max(1, len(rows)), 4),
        "mean_quote_fidelity": round(sum(r.get("quote_fidelity", 0) for r in rows) / max(1, len(rows)), 4),
        "mean_paper_card_field_coverage": round(sum(r.get("paper_card_field_coverage", 0) for r in rows) / max(1, len(rows)), 4),
        "cases": rows,
    }
    out = os.path.join(HERE, "results.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: payload[k] for k in ("case_count", "success", "partial", "failed", "mean_anchor_coverage", "mean_quote_fidelity", "mean_paper_card_field_coverage")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
