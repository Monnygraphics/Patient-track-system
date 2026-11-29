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


def apply_settings(changes: dict) -> None:
    """Waiting times, rooms and quick messages. Replies stay fixed to protect privacy."""
    for item in changes.get("steps", []):
        spec = STEP.get(item["key"])
        if spec:
            spec.update(expected_minutes=item["expected_minutes"], room=item["room"].strip() or spec["room"])
    if changes.get("quick_messages"):
        SETTINGS["quick_messages"] = changes["quick_messages"]


def report(records: list) -> dict:
    rows = [board_row(r) for r in records]
    views = [step_views(r["steps"]) for r in records]
    steps = []
    for i, key in enumerate(KEYS):
        taken = [v[i]["actual_minutes"] for v in views
                 if v[i]["status"] == "done" and v[i]["actual_minutes"] is not None]
        steps.append({
            "key": key, "label": STEP[key]["label"], "expected_minutes": STEP[key]["expected_minutes"],
            "average_minutes": round(sum(taken) / len(taken)) if taken else None, "completed": len(taken),
            "over": sum(m > STEP[key]["expected_minutes"] for m in taken),
            "waiting": sum(row["step"] == key for row in rows)})
    sent = [m for r in records for m in r["messages"]]
    waits = [minutes_between(m["at"], datetime.fromisoformat(m["replied_at"])) for m in sent if m["reply"]]
    count = lambda g: sum(row["group"] == g for row in rows)
    return {"patients": len(rows), "open": len(rows) - count("complete"), "complete": count("complete"),
            "delayed": count("delayed"), "missing": count("missing"), "steps": steps,
            "messages": {"sent": len(sent), "answered": len(waits),
                         "average_reply_minutes": round(sum(waits) / len(waits)) if waits else None}}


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


SAY = {
    "registered": "You are being registered.",
    "with_doctor": "You are at the consultation stage.",
    "test_ordered": "The doctor is arranging your next step.",
    "sample_taken": "We are waiting to collect your sample.",
    "in_lab": "Your sample is in the laboratory.",
    "result_ready": "The laboratory is preparing your result.",
    "doctor_review": "Your result is with the doctor for review.",
    "summary_approved": "The doctor is preparing your next steps.",
}
# Only these replies are repeated to a patient. Others stay between staff.
SAY_REPLY = {"Ready soon": "We have been told it will be ready soon.",
             "Still processing": "We have been told it is still being processed."}


def say_to_patient(steps: list, current: str | None, summary: dict, messages: list) -> str:
    """A plain sentence built only from recorded steps and doctor-approved text."""
    if current is None:
        return summary["tell_patient"] if summary["status"] == "approved" else "Let me confirm your next step."
    if any(s["missing"] for s in steps):
        return "Let me confirm where your visit has reached."
    step = next(s for s in steps if s["key"] == current)
    line = SAY[current]
    asked = [m for m in messages if m["step"] == current]
    reply = asked[-1]["reply"] if asked else None
    if step["delayed"]:
        line += " This is taking longer than usual."
    if reply in SAY_REPLY:
        line += " " + SAY_REPLY[reply]
    elif asked and not reply:
        line += " We have asked for an update."
    elif step["delayed"]:
        line += " Let me ask for an update."
    return line


def initials(name: str) -> str:
    """For screens a patient may see."""
    return "".join(part[0].upper() + "." for part in name.split())


def board_row(record: dict) -> dict:
    """One line of the desk board: no names, no clinical fields."""
    patient = record["patient"]
    steps = step_views(record["steps"])
    current = current_step(record["steps"])
    step = next((s for s in steps if s["key"] == current), None)
    missing = any(s["missing"] for s in steps)
    if current is None:
        group = "complete"
    elif step["delayed"]:
        group = "delayed"
    elif missing:
        group = "missing"
    elif current == "summary_approved":
        group = "summary"
    else:
        group = "on_time"
    asked = [m for m in record["messages"] if m["step"] == current]
    return {
        "id": patient["id"], "file_number": patient["file_number"], "step": current,
        "initials": initials(patient["full_name"]), "group": group,
        "label": step["label"] if step else "Visit complete",
        "actual_minutes": step["actual_minutes"] if step else None,
        "expected_minutes": step["expected_minutes"] if step else None,
        "asked": bool(asked), "reply": asked[-1]["reply"] if asked else None,
    }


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
    if role in ("reception", "nurse"):
        out["say"] = say_to_patient(out["steps"], current, record["summary"], record["messages"])
    test = record["test"]
    if test and TEST_FIELDS[role]:
        shown = {f: test[f] for f in TEST_FIELDS[role]}
        if role == "nurse" and steps["doctor_review"]["status"] == "done":
            shown["result"] = test["result"]
        out["test"] = shown
    return out
