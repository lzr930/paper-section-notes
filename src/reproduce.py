#!/usr/bin/env python3
"""Stable wrapper for the ARM entrypoint."""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMD = [sys.executable, os.path.join(ROOT, "scripts", "build_notes.py"),
       "--input", "/input", "--work", "/app/work", "--output", "/app/output"]
if len(sys.argv) > 1:
    CMD.extend(sys.argv[1:])
raise SystemExit(subprocess.call(CMD))
