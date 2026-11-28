"""Deletes and rebuilds the demo database from data/patients.json. Run before recording."""
import json
from datetime import timedelta
from pathlib import Path

import db
import rules

DATA = Path(__file__).resolve().parent.parent / "data" / "patients.json"


def seed() -> int:
    patients = json.loads(DATA.read_text(encoding="utf-8"))["patients"]
    now = rules.now().replace(microsecond=0)
    ago = lambda m: None if m is None else (now - timedelta(minutes=m)).isoformat()
    db.path().unlink(missing_ok=True)
    with db.connect() as con:
        con.executescript(db.SCHEMA)
        for p in patients:
            pid = p["id"]
            db.insert(con, "patients", {
                **{k: p[k] for k in ("id", "full_name", "date_of_birth", "file_number", "phone",
                                     "reason_for_visit", "allergies", "doctor_notes")},
                "checked_in_at": ago(p["checked_in_minutes_ago"])})
            if p["test"]:
                db.insert(con, "tests", {"patient_id": pid, **p["test"]})
            for s in p["steps"]:
                db.insert(con, "steps", {
                    "patient_id": pid, "key": s["key"], "status": s["status"],
                    "started_at": ago(s.get("started_minutes_ago")),
                    "finished_at": ago(s.get("finished_minutes_ago")),
                    "by": s.get("by"), "role": s.get("role")})
            summary = dict(p["summary"])
            approved = summary.pop("approved_minutes_ago", None)
            if summary.get("draft"):
                summary["draft"] = json.dumps(summary["draft"])
            db.insert(con, "summaries", {"patient_id": pid, **summary, "approved_at": ago(approved)})
            for m in p.get("messages", []):
                m = dict(m)
                at = ago(m.pop("minutes_ago"))
                db.insert(con, "messages", {"patient_id": pid, **m, "at": at})
    return len(patients)


if __name__ == "__main__":
    print(f"Seeded {seed()} patients into {db.path().name}")
