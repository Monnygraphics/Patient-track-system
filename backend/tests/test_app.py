import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["PTS_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["PTS_DEMO_PASSWORD"] = "Test-pass-" + os.urandom(4).hex() + "1"

from fastapi.testclient import TestClient  # noqa: E402

import auth  # noqa: E402
import rules  # noqa: E402
import seed  # noqa: E402
from main import app  # noqa: E402

PASSWORD = os.environ["PTS_DEMO_PASSWORD"]
USERS = {"admin": "admin.harleen", "reception": "reception.amina", "nurse": "nurse.joyce",
         "lab": "lab.peter", "doctor": "doctor.neema"}


def sign_in(username, password=PASSWORD):
    browser = TestClient(app)
    answer = browser.post("/api/auth/login", json={"username": username, "password": password})
    return browser, answer


class Clients:
    """Sends each request with the signed in browser of the role named in the test."""

    def __init__(self):
        self.browsers = {}

    def start(self):
        self.browsers = {r: sign_in(u)[0] for r, u in USERS.items()}
        self.browsers["visitor"] = TestClient(app)

    def _send(self, method, url, headers=None, **kw):
        who = (headers or {}).get("X-Role", "reception")
        return self.browsers[who].request(method, url, **kw)

    def get(self, url, **kw):
        return self._send("GET", url, **kw)

    def post(self, url, **kw):
        return self._send("POST", url, **kw)

    def put(self, url, **kw):
        return self._send("PUT", url, **kw)


client = Clients()
BY = {}


@pytest.fixture(autouse=True)
def fresh():
    seed.seed()
    auth.path().unlink(missing_ok=True)
    auth.setup()
    client.start()


def h(role):
    return {"X-Role": role}


def get(pid, role="reception"):
    return client.get(f"/api/patients/{pid}", headers=h(role)).json()


def find(q):
    return client.get("/api/patients", params={"q": q}, headers=h("reception")).json()


def post(url, role, body=None):
    return client.post(url, headers=h(role), json=body or BY)


def step(profile, key):
    return next(s for s in profile["steps"] if s["key"] == key)


def test_search_lookalike_file_number_unknown_and_order():
    warning = find("Mohamed Ahmed")[0]["similar_names"]
    assert warning and warning[0]["full_name"] == "Mohammed Ahmed"
    assert [p["id"] for p in find("F-0007")] == [7]
    assert find("Nobody Here") == []
    assert [p["id"] for p in find("otieno amina")] == [1]
    assert find("a") == []


def test_exactly_three_lookalike_pairs():
    pairs = {tuple(sorted((p["id"], s["id"]))) for i in range(1, 31)
             for p in [get(i)] for s in p["similar_names"]}
    assert len(pairs) == 3


def test_delay_flags():
    assert step(get(1), "in_lab")["delayed"]
    flagged = [i for i in range(1, 31) if any(s["delayed"] for s in get(i)["steps"])]
    assert flagged == [1, 12, 18]


def test_exactly_expected_is_not_delayed():
    now = rules.now()
    steps = {k: {"status": "pending"} for k in rules.KEYS}
    steps["in_lab"] = {"status": "in_progress", "started_at": (now - timedelta(minutes=45)).isoformat()}
    assert not step({"steps": rules.step_views(steps, now)}, "in_lab")["delayed"]
    steps["in_lab"]["started_at"] = (now - timedelta(minutes=46)).isoformat()
    assert step({"steps": rules.step_views(steps, now)}, "in_lab")["delayed"]


def test_missing_update():
    flagged = [i for i in range(1, 31) if any(s["missing"] for s in get(i)["steps"])]
    assert flagged == [5, 16]


@pytest.mark.parametrize("pid", range(1, 31))
def test_reception_never_receives_clinical_fields(pid):
    body = get(pid)
    text = json.dumps(body)
    for word in ("reason_for_visit", "allergies", "doctor_notes", "sample_number", "urgency", '"test"', "draft", "result\":"):
        assert word not in text


def test_lab_has_no_phone_or_summary_and_unknown_role_is_refused():
    lab = get(1, "lab")
    assert "phone" not in lab and "summary" not in lab and lab["test"]["sample_number"]
    assert client.get("/api/patients/1", headers=h("visitor")).status_code == 401
    assert client.get("/api/patients/999", headers=h("doctor")).status_code == 404


def test_nurse_sees_result_only_after_doctor_review():
    assert "result" not in get(28, "nurse")["test"]
    assert "result" in get(3, "nurse")["test"]


def test_order_and_role_checks():
    assert post("/api/patients/1/summary/approve", "reception").status_code == 403
    assert post("/api/patients/1/steps/result_ready/complete", "lab").status_code == 409
    assert post("/api/patients/1/steps/in_lab/complete", "reception").status_code == 403
    assert post("/api/patients/1/steps/in_lab/complete", "lab").status_code == 200
    assert post("/api/patients/1/steps/in_lab/complete", "lab").status_code == 409
    assert step(get(1), "result_ready")["status"] == "in_progress"


def test_missing_update_can_be_completed_and_moves_on():
    assert post("/api/patients/5/steps/sample_taken/complete", "nurse").status_code == 200
    assert get(5)["current_step"] == "result_ready"


def test_no_test_needed():
    assert post("/api/patients/13/steps/test_ordered/not-needed", "doctor").status_code == 200
    p = get(13)
    assert p["current_step"] == "summary_approved"
    assert [s["status"] for s in p["steps"][2:7]] == ["not_needed"] * 5


def test_draft_hidden_until_approved():
    notes = {"notes": "Malaria suspected. Return to Room 3. Needs wheelchair.", "use_ai": False}
    draft = post("/api/patients/9/summary/draft", "doctor", notes).json()
    assert draft["go_to"] == "Room 3" and draft["help_needed"] == "Wheelchair"
    assert "Malaria" not in json.dumps(draft)
    assert get(9)["summary"] == {"status": "pending"}
    assert post("/api/patients/9/summary/approve", "doctor").status_code == 200
    seen = get(9)
    assert seen["summary"]["status"] == "approved" and seen["summary"]["go_to"] == "Room 3"
    assert seen["current_step"] is None
    edit = {"next_step": "Wait", "go_to": "", "tell_patient": "Please wait.", "help_needed": ""}
    client.put("/api/patients/9/summary", headers=h("doctor"), json=edit)
    assert get(9)["summary"] == {"status": "pending"} and get(9)["current_step"] == "summary_approved"


def test_cannot_approve_early_or_empty():
    post("/api/patients/1/summary/draft", "doctor", {"notes": ""})
    assert post("/api/patients/1/summary/approve", "doctor").status_code == 409
    assert post("/api/patients/9/summary/approve", "doctor").status_code == 409


def test_message_reaches_lab_and_reply_returns():
    sent = post("/api/patients/1/messages", "reception", {"by": "Reception A", "note": "Any update?"})
    assert sent.status_code == 200
    inbox = client.get("/api/messages", headers=h("lab")).json()
    assert inbox[0]["file_number"] == "F-0001" and inbox[0]["note"] == "Any update?"
    url = f"/api/messages/{inbox[0]['id']}/reply"
    assert post(url, "reception", {"by": "R", "reply": "Ready soon"}).status_code == 403
    assert post(url, "lab", {"by": "L", "reply": "Result is positive"}).status_code == 422
    assert post(url, "lab", {"by": "Lab A", "reply": "Ready soon"}).status_code == 200
    assert get(1)["messages"][0]["reply"] == "Ready soon"
    assert get(1)["current_step"] == "in_lab"
    assert client.get("/api/messages", headers=h("lab")).json() == []


def board(role="reception"):
    return client.get("/api/board", headers=h(role)).json()


def test_board_orders_delays_first_and_hides_names_and_clinical_detail():
    data = board()
    assert [r["id"] for r in data["rows"][:3]] == [1, 12, 18]
    assert data["counts"]["delayed"] == 3 and data["counts"]["missing"] == 2
    assert sum(data["counts"].values()) == 30
    text = json.dumps(data)
    for word in ("Amina", "Otieno", "full_name", "phone", '"test"', "sample_number", "urgency", "result\":", "allergies", "reason"):
        assert word not in text
    assert data["rows"][0]["initials"] == "A.W.O."
    assert client.get("/api/board", headers=h("visitor")).status_code == 401


def test_say_to_patient_follows_delay_message_and_reply():
    assert get(1)["say"].endswith("This is taking longer than usual. Let me ask for an update.")
    post("/api/patients/1/messages", "reception", {"by": "R", "note": "Any update?"})
    assert get(1)["say"].endswith("We have asked for an update.")
    mid = get(1)["messages"][0]["id"]
    post(f"/api/messages/{mid}/reply", "lab", {"by": "L", "reply": "Sample needs repeating"})
    assert "repeat" not in get(1)["say"].lower()
    post("/api/patients/21/messages", "reception", {"by": "R", "note": "Any update?"})
    mid = get(21)["messages"][0]["id"]
    post(f"/api/messages/{mid}/reply", "lab", {"by": "L", "reply": "Ready soon"})
    assert get(21)["say"] == "Your sample is in the laboratory. We have been told it will be ready soon."


def test_say_uses_only_approved_text_and_admits_missing_updates():
    assert get(5)["say"] == "Let me confirm where your visit has reached."
    assert get(9)["say"] == "The doctor is preparing your next steps."
    post("/api/patients/9/summary/draft", "doctor", {"notes": ""})
    assert get(9)["say"] == "The doctor is preparing your next steps."
    post("/api/patients/9/summary/approve", "doctor")
    assert get(9)["say"] == "We will call your name when the doctor is ready"
    assert "say" not in get(9, "lab")


NEW = {"by": "Reception A", "full_name": "Ruth Chepkemoi Lagat", "date_of_birth": "1994-05-02", "phone": "0700 000 031"}


def test_register_patient_then_walk_the_visit():
    for other in ("nurse", "lab", "doctor", "admin"):
        assert post("/api/patients", other, NEW).status_code == 403
    made = post("/api/patients", "reception", NEW).json()
    pid = made["id"]
    assert made["file_number"] == "F-0031" and made["current_step"] == "registered"
    post(f"/api/patients/{pid}/steps/registered/complete", "reception")
    post(f"/api/patients/{pid}/steps/with_doctor/complete", "doctor")
    order = {"by": "Doctor A", "test_name": "Urine test", "urgency": "urgent"}
    post(f"/api/patients/{pid}/steps/test_ordered/complete", "doctor", order)
    post(f"/api/patients/{pid}/steps/sample_taken/complete", "nurse")
    lab = get(pid, "lab")
    assert lab["test"]["name"] == "Urine test" and lab["test"]["sample_number"] == "S-1031"
    assert "test" not in get(pid) and get(pid)["steps"][0]["by"] == "Amina Njeri Hassan"


def test_register_warns_about_similar_names_and_bad_input():
    twin = {**NEW, "full_name": "Mohammed Ahmed"}
    refused = post("/api/patients", "reception", twin)
    assert refused.status_code == 409 and "F-0007" in refused.json()["detail"]
    assert post("/api/patients", "reception", {**twin, "confirm_different": True}).status_code == 200
    for bad in ({"phone": "0712 345 678"}, {"full_name": "Cher"}, {"date_of_birth": "2999-01-01"}):
        assert post("/api/patients", "reception", {**NEW, **bad}).status_code == 422


def test_lists_reports_history_and_reset():
    assert len(client.get("/api/board?everyone=true", headers=h("reception")).json()["rows"]) == 30
    report = client.get("/api/reports", headers=h("reception")).json()
    assert report["patients"] == 30 and report["complete"] == 5 and len(report["steps"]) == 8
    assert "Amina" not in json.dumps(report)
    post("/api/patients/1/messages", "reception", {"by": "R", "note": "Any update?"})
    mid = client.get("/api/messages", headers=h("lab")).json()[0]["id"]
    post(f"/api/messages/{mid}/reply", "lab", {"by": "L", "reply": "Ready soon"})
    assert len(client.get("/api/messages?history=true", headers=h("lab")).json()) == 1
    post("/api/patients", "reception", NEW)
    assert post("/api/reset", "reception").status_code == 403
    assert post("/api/reset", "admin").json() == {"patients": 30}


def test_settings_change_delay_rule_and_are_validated():
    before = client.get("/api/settings").json()
    keep = {"steps": [{k: s[k] for k in ("key", "expected_minutes", "room")} for s in before["steps"]],
            "quick_messages": before["quick_messages"]}
    slow = json.loads(json.dumps(keep))
    slow["steps"][4]["expected_minutes"] = 120
    assert client.put("/api/settings", headers=h("admin"), json=slow).status_code == 200
    assert not step(get(1), "in_lab")["delayed"]
    slow["steps"][4]["expected_minutes"] = 0
    assert client.put("/api/settings", headers=h("admin"), json=slow).status_code == 422
    client.put("/api/settings", headers=h("admin"), json=keep)
    assert step(get(1), "in_lab")["delayed"]
