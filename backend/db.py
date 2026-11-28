"""SQLite storage. The database file is built by seed.py and is never committed."""
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE patients (
  id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, date_of_birth TEXT NOT NULL,
  file_number TEXT NOT NULL UNIQUE, phone TEXT NOT NULL, checked_in_at TEXT NOT NULL,
  reason_for_visit TEXT, allergies TEXT, doctor_notes TEXT);
CREATE TABLE tests (
  patient_id INTEGER PRIMARY KEY REFERENCES patients(id) ON DELETE CASCADE,
  name TEXT NOT NULL, urgency TEXT NOT NULL CHECK (urgency IN ('routine','urgent')),
  sample_number TEXT UNIQUE, result TEXT);
CREATE TABLE steps (
  patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  key TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('pending','in_progress','done','not_needed')),
  started_at TEXT, finished_at TEXT, "by" TEXT, role TEXT,
  PRIMARY KEY (patient_id, key));
CREATE TABLE messages (
  id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  step TEXT NOT NULL, to_role TEXT NOT NULL, note TEXT NOT NULL, "by" TEXT NOT NULL,
  from_role TEXT NOT NULL, at TEXT NOT NULL, reply TEXT, replied_by TEXT, replied_at TEXT);
CREATE TABLE summaries (
  patient_id INTEGER PRIMARY KEY REFERENCES patients(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('pending','approved')), draft TEXT,
  next_step TEXT NOT NULL DEFAULT '', go_to TEXT NOT NULL DEFAULT '',
  tell_patient TEXT NOT NULL DEFAULT '', help_needed TEXT NOT NULL DEFAULT '',
  approved_by TEXT, approved_at TEXT,
  CHECK (status = 'pending' OR (next_step != '' AND tell_patient != ''
         AND approved_by IS NOT NULL AND approved_at IS NOT NULL)));
"""


def path() -> Path:
    return Path(os.environ.get("PTS_DB") or Path(__file__).with_name("patients.db"))


@contextmanager
def connect():
    """One transaction: saved if the block succeeds, rolled back if it fails."""
    con = sqlite3.connect(path(), timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def insert(con, table: str, row: dict) -> int:
    cols = ", ".join(f'"{c}"' for c in row)
    marks = ", ".join("?" for _ in row)
    return con.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(row.values())).lastrowid


def all_patient_names(con) -> list:
    return [(r["id"], r["full_name"]) for r in con.execute("SELECT id, full_name FROM patients ORDER BY id")]


def search_patients(con, query: str) -> list:
    """Up to three name parts in any order, or an exact file number."""
    parts = [p.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") for p in query.split()[:3]]
    likes = [f"%{p}%" for p in parts] + ["%"] * (3 - len(parts))
    sql = """SELECT * FROM patients WHERE file_number = ? COLLATE NOCASE
             OR (full_name LIKE ? ESCAPE '\\' AND full_name LIKE ? ESCAPE '\\'
                 AND full_name LIKE ? ESCAPE '\\') ORDER BY full_name"""
    return [dict(r) for r in con.execute(sql, [query.strip(), *likes])]


def messages_for(con, patient_id: int) -> list:
    return [dict(r) for r in con.execute("SELECT * FROM messages WHERE patient_id = ? ORDER BY id", [patient_id])]


def get_patient(con, patient_id: int) -> dict | None:
    """Full record, unfiltered. Only rules.view_profile may send it to a screen."""
    patient = con.execute("SELECT * FROM patients WHERE id = ?", [patient_id]).fetchone()
    if not patient:
        return None
    test = con.execute("SELECT * FROM tests WHERE patient_id = ?", [patient_id]).fetchone()
    steps = {r["key"]: dict(r) for r in con.execute("SELECT * FROM steps WHERE patient_id = ?", [patient_id])}
    summary = dict(con.execute("SELECT * FROM summaries WHERE patient_id = ?", [patient_id]).fetchone())
    summary["draft"] = json.loads(summary["draft"]) if summary["draft"] else None
    return {"patient": dict(patient), "test": dict(test) if test else None, "steps": steps,
            "summary": summary, "messages": messages_for(con, patient_id)}


def save_step(con, patient_id: int, key: str, **fields) -> None:
    sets = ", ".join(f'"{c}" = ?' for c in fields)
    con.execute(f"UPDATE steps SET {sets} WHERE patient_id = ? AND key = ?",
                [*fields.values(), patient_id, key])


def save_summary(con, patient_id: int, **fields) -> None:
    if isinstance(fields.get("draft"), dict):
        fields["draft"] = json.dumps(fields["draft"])
    sets = ", ".join(f"{c} = ?" for c in fields)
    con.execute(f"UPDATE summaries SET {sets} WHERE patient_id = ?", [*fields.values(), patient_id])
