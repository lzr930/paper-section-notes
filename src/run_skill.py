#!/usr/bin/env python3
"""Alias entrypoint used by the evaluator when it runs the installed Skill."""
from __future__ import annotations

import os
import runpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("PAPER_NOTES_ROOT", ROOT)
runpy.run_path(os.path.join(ROOT, "scripts", "build_notes.py"), run_name="__main__")
