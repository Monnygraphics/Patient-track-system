"""All business rules: steps, delays, missing updates, similar names, who sees what."""
import json
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

SETTINGS = json.loads((Path(__file__).resolve().parent.parent / "hospital.json").read_text(encoding="utf-8"))
STEPS = SETTINGS["steps"]
KEYS = [s["key"] for s in STEPS]
STEP = {s["key"]: s for s in STEPS}
ROLES = ("reception", "nurse", "lab", "doctor")
FINISHED = ("done", "not_needed")
SIMILAR_RATIO = 0.85

# Who receives a notification about each step.
NOTIFY = {"registered": None, "with_doctor": "doctor", "test_ordered": "doctor",
          "sample_taken": "lab", "in_lab": "lab", "result_ready": "lab",
          "doctor_review": "doctor", "summary_approved": "doctor"}

SUMMARY_FIELDS = ("next_step", "go_to", "tell_patient", "help_needed")

# Allow lists: a new field stays hidden until it is listed here.
BASE = ("id", "full_name", "date_of_birth", "file_number", "checked_in_at")
PATIENT_FIELDS = {
    "reception": BASE + ("phone",),
    "nurse": BASE + ("phone", "reason_for_visit", "allergies"),
    "lab": BASE,
    "doctor": BASE + ("phone", "reason_for_visit", "allergies", "doctor_notes"),
}
TEST_FIELDS = {
    "reception": (),
    "nurse": ("name", "urgency", "sample_number"),
    "lab": ("name", "urgency", "sample_number", "result"),
    "doctor": ("name", "urgency", "sample_number", "result"),
}
SEES_SUMMARY = ("reception", "nurse", "doctor")


def now() -> datetime:
    return datetime.now().astimezone()


def minutes_between(start: str, end: datetime) -> int:
    return int((end - datetime.fromisoformat(start)).total_seconds() // 60)


def age(date_of_birth: str) -> int:
    born, today = date.fromisoformat(date_of_birth), now().date()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def similar_ids(patient_id: int, name: str, everyone: list) -> list:
    return [other_id for other_id, other in everyone
            if other_id != patient_id
            and SequenceMatcher(None, name.lower(), other.lower()).ratio() >= SIMILAR_RATIO]


def current_step(steps: dict):
    """First step that is not done or not needed. None means the visit is complete."""
    return next((k for k in KEYS if steps[k]["status"] not in FINISHED), None)


def step_views(steps: dict, at: datetime | None = None) -> list:
    at = at or now()
    out = []
    for i, key in enumerate(KEYS):
        step, spec = steps[key], STEP[key]
        status, actual = step["status"], None
        if status == "done" and step.get("started_at") and step.get("finished_at"):
            actual = minutes_between(step["started_at"], datetime.fromisoformat(step["finished_at"]))
        elif status == "in_progress" and step.get("started_at"):
            actual = minutes_between(step["started_at"], at)
        missing = status not in FINISHED and any(steps[k]["status"] == "done" for k in KEYS[i + 1:])
        out.append({
            "key": key, "label": spec["label"], "room": spec["room"], "status": status,
            "expected_minutes": spec["expected_minutes"], "actual_minutes": actual,
            "delayed": status == "in_progress" and actual is not None and actual > spec["expected_minutes"],
            "missing": missing, "by": step.get("by"), "finished_at": step.get("finished_at"),
        })
    return out


def view_summary(role: str, summary: dict) -> dict | None:
    if role not in SEES_SUMMARY:
        return None
    view = {"status": summary["status"]}
    if summary["status"] == "approved":
        view.update({f: summary[f] for f in SUMMARY_FIELDS})
        view.update(approved_by=summary["approved_by"], approved_at=summary["approved_at"])
    if role == "doctor":
        view["draft"] = summary.get("draft")
    return view


def view_profile(role: str, record: dict, everyone: list) -> dict:
    """Build the response for one role from allow lists."""
    patient, steps = record["patient"], record["steps"]
    current = current_step(steps)
    out = {f: patient[f] for f in PATIENT_FIELDS[role]}
    out["age"] = age(patient["date_of_birth"])
    out["similar_names"] = [{"id": i, "full_name": n, "file_number": f"F-{i:04d}"}
                            for i, n in everyone
                            if i in similar_ids(patient["id"], patient["full_name"], everyone)]
    out["current_step"] = current
    out["steps"] = step_views(steps)
    out["lab_extension"] = SETTINGS["lab_extension"]
    out["messages"] = record["messages"]
    out["notify_to"] = NOTIFY.get(current) if current else None
    out["can_complete"] = bool(current and current != "summary_approved" and role in STEP[current]["roles"])
    out["can_skip_test"] = role == "doctor" and current == "test_ordered"
    summary = view_summary(role, record["summary"])
    if summary is not None:
        out["summary"] = summary
    test = record["test"]
    if test and TEST_FIELDS[role]:
        shown = {f: test[f] for f in TEST_FIELDS[role]}
        if role == "nurse" and steps["doctor_review"]["status"] == "done":
            shown["result"] = test["result"]
        out["test"] = shown
    return out
