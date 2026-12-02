"""End-to-end tests for the section-aligned notes builder."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "scripts", "build_notes.py")
CASE = os.path.join(ROOT, "tests", "sample_case")


def run_build(input_dir: str, out_dir: str, work_dir: str, extra: list | None = None) -> subprocess.CompletedProcess:
    cmd = [
        sys.executable, BUILD,
        "--input", input_dir,
        "--output", out_dir,
        "--work", work_dir,
        "--quiet",
    ] + (extra or [])
    return subprocess.run(cmd, text=True, capture_output=True, cwd=ROOT)


class NotesBuilderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="paper-notes-test-")
        self.out = os.path.join(self.tmp, "out")
        self.work = os.path.join(self.tmp, "work")
        self.result = run_build(CASE, self.out, self.work)
        self.data = {}
        path = os.path.join(self.out, "result.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self.data = json.load(fh)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_exit_and_status(self) -> None:
        self.assertEqual(self.result.returncode, 0, self.result.stderr)
        self.assertEqual(self.data.get("status"), "success")
        self.assertEqual(self.data.get("source", {}).get("pages"), 3)

    def test_paper_card_is_present_and_sourced(self) -> None:
        card = self.data["paper_card"]
        self.assertIn("Reading Order", card["title"])
        self.assertTrue(card["research_question"])
        self.assertTrue(card["data"])
        self.assertTrue(card["methods"])
        self.assertTrue(card["findings"])
        for field in ("research_question", "data", "methods", "findings"):
            self.assertTrue(card["field_evidence"].get(field), field)

    def test_sections_follow_paper_order_and_have_anchors(self) -> None:
        sections = self.data["sections"]
        titles = [s["title"] for s in sections]
        self.assertEqual(titles[0], "Abstract")
        self.assertEqual(titles[-1], "References")
        self.assertGreaterEqual(len(sections), 6)
        for sec in sections:
            self.assertTrue(sec["summary"], sec["title"])
            if sec["role"] != "references":
                self.assertTrue(sec["evidence"], sec["title"])
            for ev in sec["evidence"]:
                self.assertIsNotNone(ev["page"])
                self.assertTrue(ev["bbox"])
                self.assertTrue(ev["seg_id"])

    def test_reference_section_is_not_a_fake_summary(self) -> None:
        ref = next(s for s in self.data["sections"] if s["role"] == "references")
        self.assertIn("Reference list", ref["summary"])

    def test_knowledge_points_have_evidence(self) -> None:
        self.assertGreaterEqual(len(self.data["knowledge_points"]), 8)
        for kp in self.data["knowledge_points"]:
            self.assertIn(kp["type"], {"concept", "method", "finding", "data", "limitation"})
            self.assertTrue(kp["statement"])
            self.assertTrue(kp["evidence"])

    def test_contract_fields_are_resolved(self) -> None:
        for key in ("case_id", "status", "paper_card", "sections", "knowledge_points", "notes_markdown", "evidence", "uncertainty"):
            self.assertIn(key, self.data)
        self.assertEqual(self.data["_contract_resolution"]["unresolved"], [])

    def test_markdown_and_structured_view_exist(self) -> None:
        self.assertIn("## Paper card", self.data["notes_markdown"])
        self.assertIn("## Section notes", self.data["notes_markdown"])
        self.assertIn("paper_card", self.data["structured_notes"])
        self.assertIn("sections", self.data["structured_notes"])
        with open(os.path.join(self.out, "notes.md"), encoding="utf-8") as fh:
            self.assertIn("## Knowledge points", fh.read())

    def test_failure_mode_is_explicit(self) -> None:
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        out = os.path.join(self.tmp, "failed")
        proc = run_build(empty, out, os.path.join(self.tmp, "failed-work"))
        self.assertEqual(proc.returncode, 2)
        with open(os.path.join(out, "result.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["status"], "failed")
        self.assertTrue(data["uncertainty"])

    def test_agent_overlay_can_replace_prose_without_losing_anchors(self) -> None:
        overlay = {
            "paper_card": {"research_question": "How can reading order be reconstructed?"},
            "sections": [{"section_id": "sec07", "summary": "The parser recovers most paragraphs correctly."}],
        }
        path = os.path.join(self.tmp, "overlay.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(overlay, fh)
        out = os.path.join(self.tmp, "overlay-out")
        proc = run_build(CASE, out, os.path.join(self.tmp, "overlay-work"), ["--notes", path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with open(os.path.join(out, "result.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["paper_card"]["research_question"], "How can reading order be reconstructed?")
        sec = next(s for s in data["sections"] if s["section_id"] == "sec07")
        self.assertEqual(sec["summary"], "The parser recovers most paragraphs correctly.")
        self.assertTrue(sec["evidence"])

    def test_dict_contract_fields_and_aliases(self) -> None:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        from notes import resolve_contract
        result = {
            "case_id": "x",
            "status": "success",
            "paper_card": {"title": "T"},
            "sections": [{"section_id": "s1"}],
            "knowledge_points": [],
            "notes_markdown": "# T",
            "evidence": [],
        }
        out = resolve_contract(result, {"output_contract": {"fields": ["section_notes", "notes", "unknown_field"]}})
        self.assertEqual(out["section_notes"], out["sections"])
        self.assertEqual(out["notes"], out["notes_markdown"])
        self.assertIsNone(out["unknown_field"])
        self.assertEqual(out["_contract_resolution"]["unresolved"], ["unknown_field"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
