"""Online demo entry point (Vercel). The local app does not use this file.

The online database lives in temporary storage. It is rebuilt from the made-up
patients whenever the server restarts, so changes there do not last.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("PTS_DB", "/tmp/patients.db")
os.environ["PTS_HOSTED"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import db  # noqa: E402
import seed  # noqa: E402
from main import app  # noqa: E402

if not db.path().exists():
    seed.seed()
