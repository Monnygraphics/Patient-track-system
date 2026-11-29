"""API. The X-Role header is a demo switch, not security: real use needs staff logins."""
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db
import rules
from summary import draft_summary

app = FastAPI(title="Patient Track System")


def role(x_role: str = Header("")) -> str:
    if x_role not in rules.ROLES:
        raise HTTPException(403, "Your role cannot do this step.")
    return x_role


def allow(current: str, *roles: str) -> None:
    if current not in roles:
        raise HTTPException(403, "Your role cannot do this step.")


def load(con, patient_id: int) -> dict:
    record = db.get_patient(con, patient_id)
    if not record:
        raise HTTPException(404, "Patient not found.")
    return record


def profile(con, r: str, patient_id: int) -> dict:
    return rules.view_profile(r, load(con, patient_id), db.all_patient_names(con))


def stamp() -> str:
    return rules.now().replace(microsecond=0).isoformat()


def start_next(con, patient_id: int) -> None:
    """Start the timer of the first unfinished step."""
    steps = load(con, patient_id)["steps"]
    key = rules.current_step(steps)
    if key and steps[key]["status"] == "pending":
        db.save_step(con, patient_id, key, status="in_progress", started_at=stamp())


class By(BaseModel):
    by: str = Field(min_length=1, max_length=60)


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


@app.get("/api/board")
def board(r: str = Depends(role)):
    """Who needs attention. Longest overrun first."""
    order = ("delayed", "missing", "summary", "on_time", "complete")
    with db.connect() as con:
        rows = [rules.board_row(db.get_patient(con, i)) for i, _ in db.all_patient_names(con)]
    over = lambda x: (x["actual_minutes"] or 0) - (x["expected_minutes"] or 0)
    rows.sort(key=lambda x: (order.index(x["group"]), -over(x)))
    return {"counts": {g: sum(x["group"] == g for x in rows) for g in order},
            "rows": [x for x in rows if x["group"] != "complete"]}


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
        } for p in db.search_patients(con, q)]


@app.get("/api/patients/{patient_id}")
def get_profile(patient_id: int, r: str = Depends(role)):
    with db.connect() as con:
        return profile(con, r, patient_id)


@app.post("/api/patients/{patient_id}/steps/{key}/complete")
def complete(patient_id: int, key: str, body: By, r: str = Depends(role)):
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
                     started_at=steps[key]["started_at"] or stamp(), by=body.by, role=r)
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
                         by=body.by, role=r)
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
                                    "note": body.note.strip(), "by": body.by, "from_role": r, "at": stamp()})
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
                    [body.reply, body.by, stamp(), message_id])
        return {"ok": True}


@app.get("/api/messages")
def inbox(r: str = Depends(role)):
    """Reception and nurses see their sent messages. Lab and doctor see what waits for them."""
    where = ("from_role = ?" if r in ("reception", "nurse") else "to_role = ? AND reply IS NULL")
    with db.connect() as con:
        return [dict(m) for m in con.execute(
            f"""SELECT m.*, p.full_name, p.file_number FROM messages m
                JOIN patients p ON p.id = m.patient_id WHERE m.{where} ORDER BY m.id DESC LIMIT 20""", [r])]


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
        db.save_summary(con, patient_id, status="approved", approved_by=body.by, approved_at=stamp(), **d)
        db.save_step(con, patient_id, "summary_approved", status="done", finished_at=stamp(),
                     started_at=steps["summary_approved"]["started_at"] or stamp(), by=body.by, role=r)
        return profile(con, r, patient_id)


DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
