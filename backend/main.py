"""API. The X-Role header is a demo switch, not security: real use needs staff logins."""
import json
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import auth
import db
import rules
import seed
from summary import draft_summary

app = FastAPI(title="Patient Track System", docs_url=None, redoc_url=None, openapi_url=None)
try:
    auth.setup()
except Exception as problem:  # a shared database that is unreachable must not stop the whole site
    if not auth.SHARED:
        raise
    print("Account setup failed:", type(problem).__name__)
app.include_router(auth.router)

# Changes made on the Settings page are kept beside the database, not in git.
SAVED = db.path().with_name("settings.local.json")
if SAVED.exists():
    rules.apply_settings(json.loads(SAVED.read_text(encoding="utf-8")))


class Role(str):
    """The signed in person's role. Their name goes on everything they record."""
    name = ""
    user = ""


def role(user: dict = Depends(auth.ready)) -> Role:
    """Patient information is for clinical roles only. The browser cannot choose its role."""
    if user["role"] not in rules.ROLES:
        raise HTTPException(403, "Administrators do not have access to patient information.")
    r = Role(user["role"])
    r.name, r.user = user["full_name"], user["username"]
    return r


# The steps each team may list. Reception and doctors see every visit.
QUEUES = {"nurse": ("sample_taken",), "lab": ("sample_taken", "in_lab", "result_ready")}


def may_open(r: str, record: dict) -> bool:
    """The laboratory only opens visits that involve a test."""
    return r != "lab" or bool(record["test"]) or rules.current_step(record["steps"]) in QUEUES["lab"]


def allow(current: str, *roles: str) -> None:
    if current not in roles:
        raise HTTPException(403, "Your role cannot do this step.")


def load(con, patient_id: int) -> dict:
    record = db.get_patient(con, patient_id)
    if not record:
        raise HTTPException(404, "Patient not found.")
    return record


def profile(con, r: str, patient_id: int) -> dict:
    record = load(con, patient_id)
    if not may_open(r, record):
        raise HTTPException(403, "This visit is not part of your work.")
    return rules.view_profile(r, record, db.all_patient_names(con))


def stamp() -> str:
    return rules.now().replace(microsecond=0).isoformat()


def start_next(con, patient_id: int) -> None:
    """Start the timer of the first unfinished step."""
    steps = load(con, patient_id)["steps"]
    key = rules.current_step(steps)
    if key and steps[key]["status"] == "pending":
        db.save_step(con, patient_id, key, status="in_progress", started_at=stamp())


class By(BaseModel):
    by: str = Field("", max_length=60)  # ignored: the signed in name is recorded


class Complete(By):
    test_name: str | None = Field(None, max_length=60)
    urgency: Literal["routine", "urgent"] = "routine"


class NewPatient(By):
    full_name: str = Field(min_length=3, max_length=80)
    date_of_birth: date
    phone: str = Field(pattern=r"^0700 000 \d{3}$")
    reason_for_visit: str = Field("", max_length=120)
    allergies: str = Field("", max_length=120)
    confirm_different: bool = False


class StepSetting(BaseModel):
    key: str
    expected_minutes: int = Field(ge=1, le=600)
    room: str = Field(min_length=1, max_length=60)


class SettingsIn(BaseModel):
    steps: list[StepSetting]
    quick_messages: list[str] = Field(min_length=1, max_length=8)


class Message(By):
    note: str = Field(min_length=1, max_length=200)


class Reply(By):
    reply: str


class DraftIn(BaseModel):
    notes: str = Field("", max_length=2000)
    use_ai: bool = False


class SummaryIn(BaseModel):
    next_step: str = Field("", max_length=140)
    go_to: str = Field("", max_length=60)
    tell_patient: str = Field("", max_length=200)
    help_needed: str = Field("", max_length=60)


@app.get("/api/settings")
def settings():
    keep = ("name", "short_name", "address", "hours", "system_name", "lab_extension", "steps",
            "quick_messages", "quick_replies")
    return {k: rules.SETTINGS[k] for k in keep}


@app.put("/api/settings")
def change_settings(body: SettingsIn, _: dict = Depends(auth.admin)):
    messages = [m.strip()[:200] for m in body.quick_messages if m.strip()]
    if not messages:
        raise HTTPException(422, "Keep at least one quick message.")
    changes = {"steps": [x.model_dump() for x in body.steps], "quick_messages": messages}
    rules.apply_settings(changes)
    SAVED.write_text(json.dumps(changes), encoding="utf-8")
    return settings()


@app.post("/api/reset")
def reset(_: dict = Depends(auth.admin)):
    """Reload the starting patients, with fresh timers."""
    return {"patients": seed.seed()}


@app.get("/api/reports")
def reports(r: str = Depends(role)):
    """Totals only: no names or clinical detail."""
    with db.connect() as con:
        records = [db.get_patient(con, i) for i, _ in db.all_patient_names(con)]
    return rules.report(records)


@app.post("/api/patients")
def register(body: NewPatient, r: str = Depends(role)):
    allow(r, "reception", "nurse")
    name = " ".join(body.full_name.split())
    if len(name.split()) < 2:
        raise HTTPException(422, "Enter at least two names.")
    if body.date_of_birth > rules.now().date():
        raise HTTPException(422, "Date of birth cannot be in the future.")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        everyone = db.all_patient_names(con)
        same = rules.similar_ids(0, name, everyone)
        if same and not body.confirm_different:
            names = dict(everyone)
            listed = ", ".join(f"{names[i]} (F-{i:04d})" for i in same)
            raise HTTPException(409, f"Similar name already registered: {listed}. Check this is a different person.")
        pid = max((i for i, _ in everyone), default=0) + 1
        at = stamp()
        db.insert(con, "patients", {
            "id": pid, "full_name": name, "date_of_birth": body.date_of_birth.isoformat(),
            "file_number": f"F-{pid:04d}", "phone": body.phone, "checked_in_at": at,
            "reason_for_visit": body.reason_for_visit.strip() or "Not recorded",
            "allergies": body.allergies.strip() or "None recorded", "doctor_notes": ""})
        for key in rules.KEYS:
            first = key == rules.KEYS[0]
            db.insert(con, "steps", {"patient_id": pid, "key": key,
                                     "status": "in_progress" if first else "pending",
                                     "started_at": at if first else None})
        db.insert(con, "summaries", {"patient_id": pid, "status": "pending"})
        return profile(con, r, pid)


@app.get("/api/board")
def board(everyone: bool = False, r: str = Depends(role)):
    """Who needs attention. Longest overrun first."""
    order = ("delayed", "missing", "summary", "on_time", "complete")
    with db.connect() as con:
        records = [db.get_patient(con, i) for i, _ in db.all_patient_names(con)]
    rows = [rules.board_row(x) for x in records
            if r not in QUEUES or rules.current_step(x["steps"]) in QUEUES[r] or (r == "lab" and x["test"])]
    over = lambda x: (x["actual_minutes"] or 0) - (x["expected_minutes"] or 0)
    rows.sort(key=lambda x: (order.index(x["group"]), -over(x)))
    return {"counts": {g: sum(x["group"] == g for x in rows) for g in order},
            "rows": [x for x in rows if everyone or x["group"] != "complete"]}


@app.get("/api/patients")
def search(q: str = "", r: str = Depends(role)):
    if len(q.strip()) < 2:
        return []
    with db.connect() as con:
        everyone = db.all_patient_names(con)
        names = dict(everyone)
        return [{
            "id": p["id"], "full_name": p["full_name"], "age": rules.age(p["date_of_birth"]),
            "date_of_birth": p["date_of_birth"], "file_number": p["file_number"],
            "checked_in_at": p["checked_in_at"],
            "similar_names": [{"id": i, "full_name": names[i], "file_number": f"F-{i:04d}"}
                              for i in rules.similar_ids(p["id"], p["full_name"], everyone)],
        } for p in db.search_patients(con, q) if may_open(r, db.get_patient(con, p["id"]))]


@app.get("/api/patients/{patient_id}")
def get_profile(patient_id: int, r: str = Depends(role)):
    with db.connect() as con:
        return profile(con, r, patient_id)


@app.post("/api/patients/{patient_id}/steps/{key}/complete")
def complete(patient_id: int, key: str, body: Complete, r: str = Depends(role)):
    if key not in rules.KEYS:
        raise HTTPException(404, "Step not found.")
    allow(r, *rules.STEP[key]["roles"])
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        steps = load(con, patient_id)["steps"]
        if steps[key]["status"] in rules.FINISHED:
            raise HTTPException(409, "Someone already updated this step.")
        if key != rules.current_step(steps):
            raise HTTPException(409, "This step is out of order.")
        if key == "summary_approved":
            raise HTTPException(409, "Approve the summary to finish this step.")
        db.save_step(con, patient_id, key, status="done", finished_at=stamp(),
                     started_at=steps[key]["started_at"] or stamp(), by=r.name, role=r)
        if key == "test_ordered" and body.test_name and body.test_name.strip():
            con.execute("INSERT OR IGNORE INTO tests (patient_id, name, urgency) VALUES (?, ?, ?)",
                        [patient_id, body.test_name.strip(), body.urgency])
        if key == "sample_taken":
            con.execute("UPDATE tests SET sample_number = ? WHERE patient_id = ? AND sample_number IS NULL",
                        [f"S-{1000 + patient_id}", patient_id])
        start_next(con, patient_id)
        return profile(con, r, patient_id)


@app.post("/api/patients/{patient_id}/steps/{key}/not-needed")
def not_needed(patient_id: int, key: str, body: By, r: str = Depends(role)):
    allow(r, "doctor")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        steps = load(con, patient_id)["steps"]
        tests = rules.KEYS[2:7]
        if key != "test_ordered" or rules.current_step(steps) != key or any(steps[k]["status"] == "done" for k in tests):
            raise HTTPException(409, "No test needed can only be chosen at Lab test ordered.")
        for k in tests:
            db.save_step(con, patient_id, k, status="not_needed", started_at=None, finished_at=None,
                         by=r.name, role=r)
        start_next(con, patient_id)
        return profile(con, r, patient_id)


@app.post("/api/patients/{patient_id}/messages")
def send_message(patient_id: int, body: Message, r: str = Depends(role)):
    allow(r, "reception", "nurse")
    with db.connect() as con:
        step = rules.current_step(load(con, patient_id)["steps"])
        to_role = rules.NOTIFY.get(step) if step else None
        if not to_role:
            raise HTTPException(409, "There is nobody to notify for this step.")
        db.insert(con, "messages", {"patient_id": patient_id, "step": step, "to_role": to_role,
                                    "note": body.note.strip(), "by": r.name, "from_role": r, "at": stamp()})
        return profile(con, r, patient_id)


@app.post("/api/messages/{message_id}/reply")
def reply(message_id: int, body: Reply, r: str = Depends(role)):
    # Replies come from a fixed list so clinical details cannot reach reception.
    if body.reply not in rules.SETTINGS["quick_replies"]:
        raise HTTPException(422, "Choose one of the listed replies.")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT * FROM messages WHERE id = ?", [message_id]).fetchone()
        if not row:
            raise HTTPException(404, "Message not found.")
        allow(r, row["to_role"])
        if row["reply"]:
            raise HTTPException(409, "Someone already replied.")
        con.execute("UPDATE messages SET reply = ?, replied_by = ?, replied_at = ? WHERE id = ?",
                    [body.reply, r.name, stamp(), message_id])
        return {"ok": True}


@app.get("/api/messages")
def inbox(history: bool = False, r: str = Depends(role)):
    """Reception and nurses see their sent messages. Lab and doctor see what waits for them."""
    if r in ("reception", "nurse"):
        where = "from_role = ?"
    else:
        where = "to_role = ?" if history else "to_role = ? AND reply IS NULL"
    with db.connect() as con:
        return [dict(m) for m in con.execute(
            f"""SELECT m.*, p.full_name, p.file_number FROM messages m
                JOIN patients p ON p.id = m.patient_id WHERE m.{where} ORDER BY m.id DESC LIMIT {100 if history else 20}""", [r])]


@app.post("/api/patients/{patient_id}/summary/draft")
def draft(patient_id: int, body: DraftIn, r: str = Depends(role)):
    allow(r, "doctor")
    result = draft_summary(body.notes, body.use_ai)
    fields = {f: result[f] for f in rules.SUMMARY_FIELDS}
    with db.connect() as con:
        load(con, patient_id)
        unapprove(con, patient_id, fields, body.notes)
    return result


def unapprove(con, patient_id: int, fields: dict, notes: str | None = None) -> None:
    """A new or edited draft is hidden from reception until it is approved."""
    db.save_summary(con, patient_id, status="pending", draft=fields, next_step="", go_to="",
                    tell_patient="", help_needed="", approved_by=None, approved_at=None)
    if notes:
        con.execute("UPDATE patients SET doctor_notes = ? WHERE id = ?", [notes, patient_id])
    steps = load(con, patient_id)["steps"]
    if steps["summary_approved"]["status"] == "done":
        db.save_step(con, patient_id, "summary_approved", status="in_progress",
                     started_at=stamp(), finished_at=None, by=None, role=None)


@app.put("/api/patients/{patient_id}/summary")
def save_draft(patient_id: int, body: SummaryIn, r: str = Depends(role)):
    allow(r, "doctor")
    with db.connect() as con:
        load(con, patient_id)
        unapprove(con, patient_id, body.model_dump())
        return profile(con, r, patient_id)


@app.post("/api/patients/{patient_id}/summary/approve")
def approve(patient_id: int, body: By, r: str = Depends(role)):
    allow(r, "doctor")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")
        record = load(con, patient_id)
        steps, summary = record["steps"], record["summary"]
        if summary["status"] == "approved":
            raise HTTPException(409, "This summary is already approved.")
        if rules.current_step(steps) not in ("summary_approved", None):
            raise HTTPException(409, "Finish the earlier steps before approving.")
        d = {f: (summary["draft"] or {}).get(f, "").strip() for f in rules.SUMMARY_FIELDS}
        if not d["next_step"] or not d["tell_patient"]:
            raise HTTPException(409, "Fill in what happens next and what to tell the patient, then save.")
        db.save_summary(con, patient_id, status="approved", approved_by=r.name, approved_at=stamp(), **d)
        db.save_step(con, patient_id, "summary_approved", status="done", finished_at=stamp(),
                     started_at=steps["summary_approved"]["started_at"] or stamp(), by=r.name, role=r)
        return profile(con, r, patient_id)


DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
