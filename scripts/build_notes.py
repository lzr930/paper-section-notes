#!/usr/bin/env python3
"""One-command entry point: PDF -> section-aligned structured notes."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import platform
from typing import Any, Dict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pdfdoc import pipeline  # noqa: E402
from notes import load_json, write_json, make_notes, resolve_contract  # noqa: E402


def load_case(input_dir: str) -> Dict[str, Any]:
    case = load_json(os.path.join(input_dir, "case.json"), {}) or {}
    task = ""
    task_path = os.path.join(input_dir, "task.md")
    if os.path.exists(task_path):
        with open(task_path, encoding="utf-8") as fh:
            task = fh.read()
    return {"case": case, "task": task}


def merge_agent_notes(result: Dict[str, Any], supplied: Dict[str, Any]) -> None:
    """Overlay Agent-authored prose while retaining source anchors from the parser."""
    card = supplied.get("paper_card") or {}
    for key, value in card.items():
        if value not in (None, "", [], {}):
            result["paper_card"][key] = value
    if supplied.get("sections"):
        by_id = {s.get("section_id"): s for s in result.get("sections", [])}
        for sec in supplied["sections"]:
            sid = sec.get("section_id")
            if sid in by_id:
                for key in ("summary", "key_points", "evidence"):
                    if sec.get(key) not in (None, "", [], {}):
                        by_id[sid][key] = sec[key]
    if supplied.get("knowledge_points"):
        existing = {kp.get("statement") for kp in result.get("knowledge_points", [])}
        for kp in supplied["knowledge_points"]:
            if kp.get("statement") and kp["statement"] not in existing:
                result["knowledge_points"].append(kp)
                existing.add(kp["statement"])


def main() -> int:
    ap = argparse.ArgumentParser(description="Build section-aligned structured notes from a scientific PDF")
    ap.add_argument("--input", default="/input", help="directory with case.json, task.md and one PDF")
    ap.add_argument("--work", default="/app/work", help="working directory for parse artifacts")
    ap.add_argument("--output", default="/app/output", help="final output directory")
    ap.add_argument("--notes", default="", help="optional Agent-authored notes JSON to overlay")
    ap.add_argument("--max-pages", type=int, default=0)
    ap.add_argument("--ocr", default="auto", choices=["auto", "on", "off"])
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    started = time.time()
    os.makedirs(args.work, exist_ok=True)
    os.makedirs(args.output, exist_ok=True)
    loaded = load_case(args.input)
    case = loaded["case"]
    task = loaded["task"]
    parse_dir = os.path.join(args.work, "parse")

    parse_result = pipeline.run(
        args.input,
        parse_dir,
        table_strategy="auto",
        ocr=args.ocr,
        max_pages=args.max_pages or None,
        verbose=False,
    )
    document = load_json(os.path.join(parse_dir, "document.json"), {}) or {}
    result = make_notes(document, case, task) if document.get("blocks") else {
        "case_id": case.get("case_id", ""),
        "status": "failed",
        "error": parse_result.get("error", "no parsed document"),
        "paper_card": {},
        "sections": [],
        "knowledge_points": [],
        "notes_markdown": "",
        "evidence": [],
        "qa": {"warnings": [parse_result.get("error", "no parsed document")]},
        "uncertainty": [{"code": "parse_failed", "message": parse_result.get("error", "no parsed document"), "severity": "error"}],
    }

    if args.notes and os.path.exists(args.notes):
        supplied = load_json(args.notes, {}) or {}
        if result.get("status") != "failed":
            merge_agent_notes(result, supplied)

    # Copy parse artifacts next to the result so a reviewer can recompute the notes.
    for name in ("document.json", "document.md", "selfcheck.json", "answer_draft.json", "evidence_pack.json"):
        src = os.path.join(parse_dir, name)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(args.output, name))

    result["_run"] = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
        "duration_s": round(time.time() - started, 2),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "command": "build_notes.py --input %s --work %s --output %s" % (args.input, args.work, args.output),
    }
    result["artifacts"] = [
        "result.json", "notes.md", "paper_card.json", "sections.json",
        "knowledge_points.json", "outline.json", "segments.json", "document.json", "document.md",
    ]
    result = resolve_contract(result, case)

    write_json(os.path.join(args.output, "result.json"), result)
    with open(os.path.join(args.output, "notes.md"), "w", encoding="utf-8") as fh:
        fh.write(result.get("notes_markdown", ""))
    write_json(os.path.join(args.output, "paper_card.json"), result.get("paper_card", {}))
    write_json(os.path.join(args.output, "sections.json"), result.get("sections", []))
    write_json(os.path.join(args.output, "knowledge_points.json"), result.get("knowledge_points", []))
    write_json(os.path.join(args.output, "outline.json"), document.get("sections", []))
    write_json(os.path.join(args.output, "segments.json"), result.get("segments", []))

    if not args.quiet:
        print(json.dumps({
            "status": result.get("status"),
            "pages": document.get("page_count", 0),
            "sections": result.get("qa", {}).get("section_count", 0),
            "sections_with_evidence": result.get("qa", {}).get("sections_with_evidence", 0),
            "knowledge_points": result.get("qa", {}).get("knowledge_point_count", 0),
            "missing_key_fields": result.get("qa", {}).get("missing_key_fields", []),
            "out": args.output,
        }, ensure_ascii=False))
    return 0 if result.get("status") in ("success", "partial") else 2


if __name__ == "__main__":
    raise SystemExit(main())
