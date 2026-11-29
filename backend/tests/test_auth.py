from fastapi.testclient import TestClient

import auth
from main import app
from test_app import PASSWORD, USERS, client, fresh, sign_in  # noqa: F401

GOOD = "Brand-new-pass-42"
PERSON = {"username": "nurse.mary", "full_name": "Mary Wambui Kinyua", "role": "nurse", "password": GOOD}


def as_(role):
    return client.browsers[role]


def test_passwords_are_hashed_and_never_returned():
    with auth.connect() as con:
        rows = con.execute("SELECT password_hash FROM users").fetchall()
    assert all(r[0].startswith("scrypt$") and PASSWORD not in r[0] for r in rows)
    assert len({r[0] for r in rows}) == len(rows)
    listing = as_("admin").get("/api/admin/users").text
    assert "password_hash" not in listing and "scrypt$" not in listing


def test_nothing_about_patients_without_signing_in():
    visitor = TestClient(app)
    for url in ("/api/patients?q=amina", "/api/patients/1", "/api/board", "/api/messages", "/api/reports",
                "/api/admin/users", "/api/auth/me"):
        assert visitor.get(url).status_code == 401, url
    assert visitor.get("/api/patients/1", headers={"X-Role": "doctor"}).status_code == 401


def test_a_role_cannot_pretend_to_be_another():
    seen = as_("reception").get("/api/patients/1", headers={"X-Role": "doctor"}).json()
    assert "doctor_notes" not in seen and "test" not in seen
    assert as_("reception").post("/api/patients/9/summary/approve", json={}).status_code == 403


def test_each_team_lists_only_its_own_work():
    nurse = as_("nurse").get("/api/board?everyone=true").json()["rows"]
    assert nurse and {r["step"] for r in nurse} == {"sample_taken"}
    assert as_("lab").get("/api/patients/29").status_code == 403
    assert as_("lab").get("/api/patients?q=F-0029").json() == []


def test_only_admin_manages_users_and_admin_sees_no_patients():
    for role in ("reception", "nurse", "lab", "doctor"):
        assert as_(role).get("/api/admin/users").status_code == 403
        assert as_(role).get("/api/admin/activity").status_code == 403
        assert as_(role).post("/api/admin/users", json=PERSON).status_code == 403
    for url in ("/api/patients/1", "/api/board", "/api/messages", "/api/reports"):
        assert as_("admin").get(url).status_code == 403, url


def test_sign_in_errors_do_not_reveal_accounts_and_lock_after_five():
    assert sign_in("nobody", "x")[1].json() == sign_in(USERS["lab"], "x")[1].json()
    for _ in range(4):
        sign_in(USERS["lab"], "wrong")
    assert sign_in(USERS["lab"])[1].status_code == 429


def test_suspended_account_is_blocked():
    assert sign_in("doctor.arjun")[1].status_code == 403


def test_new_user_must_change_password_first():
    assert as_("admin").post("/api/admin/users", json=PERSON).status_code == 200
    browser, answer = sign_in("nurse.mary", GOOD)
    assert answer.json()["must_change_password"] == 1 and answer.json()["last_login"]
    assert browser.get("/api/board").status_code == 403
    weak = browser.post("/api/auth/password", json={"current": GOOD, "new": "short"})
    assert weak.status_code == 422
    assert browser.post("/api/auth/password", json={"current": GOOD, "new": "Another-pass-77"}).status_code == 200
    assert browser.get("/api/board").status_code == 200


def test_edit_suspend_reset_and_delete_sign_the_person_out():
    admin = as_("admin")
    users = {u["username"]: u for u in admin.get("/api/admin/users").json()}
    lab = users["lab.peter"]["id"]
    edit = {"full_name": "Peter K. Gitonga", "role": "lab", "phone": "0700 000 999", "email": "", "department": ""}
    assert admin.put(f"/api/admin/users/{lab}", json=edit).json()["phone"] == "0700 000 999"
    assert admin.post(f"/api/admin/users/{lab}/status", json={"status": "suspended"}).status_code == 200
    assert as_("lab").get("/api/board").status_code == 401
    admin.post(f"/api/admin/users/{lab}/status", json={"status": "active"})
    assert admin.post(f"/api/admin/users/{lab}/password", json={"password": GOOD}).status_code == 200
    assert sign_in("lab.peter", GOOD)[1].status_code == 200
    assert admin.delete(f"/api/admin/users/{lab}").status_code == 200
    assert sign_in("lab.peter", GOOD)[1].status_code == 401
    actions = [a["action"] for a in admin.get("/api/admin/activity").json()]
    assert {"Edited user", "Suspended user", "Reset password", "Deleted user"} <= set(actions)


def test_admins_cannot_lock_themselves_out_and_duplicates_are_refused():
    admin = as_("admin")
    me = admin.get("/api/auth/me").json()["id"]
    assert admin.delete(f"/api/admin/users/{me}").status_code == 409
    assert admin.post(f"/api/admin/users/{me}/status", json={"status": "suspended"}).status_code == 409
    assert admin.post("/api/admin/users", json={**PERSON, "username": "lab.peter"}).status_code == 409


def test_sign_up_page_lists_only_admin_contacts_and_logout_works():
    contacts = TestClient(app).get("/api/auth/contacts").json()
    assert len(contacts) == 2 and set(contacts[0]) == {"full_name", "department", "email", "phone"}
    browser, _ = sign_in(USERS["reception"])
    cookie = browser.cookies.get(auth.COOKIE)
    browser.post("/api/auth/logout")
    browser.cookies.set(auth.COOKIE, cookie)
    assert browser.get("/api/auth/me").status_code == 401


def test_online_mode_signs_in_across_copies_and_refuses_forgery(monkeypatch):
    monkeypatch.setattr(auth, "HOSTED", True)
    browser, answer = sign_in(USERS["reception"])
    assert answer.status_code == 200
    with auth.connect() as con:
        con.execute("DELETE FROM sessions")  # another copy has no stored sessions
    assert browser.get("/api/board").status_code == 200
    token = browser.cookies.get(auth.COOKIE).strip('"')
    forged = TestClient(app)
    forged.cookies.set(auth.COOKIE, token.replace(USERS["reception"], USERS["admin"]))
    assert forged.get("/api/admin/users").status_code == 401
    admin_browser = sign_in(USERS["admin"])[0]
    assert admin_browser.get("/api/admin/users").status_code == 200
    assert admin_browser.post("/api/admin/users", json=PERSON).status_code == 409


def test_online_mode_without_a_strong_password_lets_nobody_in(monkeypatch):
    monkeypatch.setattr(auth, "HOSTED", True)
    monkeypatch.setenv("PTS_DEMO_PASSWORD", "short1")
    assert sign_in(USERS["admin"], "short1")[1].status_code == 503


def test_shared_database_sql_is_translated():
    import shared_db

    assert shared_db.translate("BEGIN IMMEDIATE") is None
    assert shared_db.translate("SELECT * FROM users WHERE username = ?") == "SELECT * FROM users WHERE username = %s"
    row = shared_db.Row(id=7, role="lab")
    assert row[0] == 7 and row["role"] == "lab"


def test_shared_database_accepts_a_password_or_a_full_line(monkeypatch):
    import shared_db

    monkeypatch.setenv("SUPABASE_DB_URL", "p@ss word")
    assert ":p%40ss%20word@" in shared_db.url() and shared_db.url().startswith("postgresql://")
    monkeypatch.setenv("SUPABASE_DB_URL", "postgresql://someone:x@host:6543/postgres")
    assert shared_db.url() == "postgresql://someone:x@host:6543/postgres"
    monkeypatch.delenv("SUPABASE_DB_URL")
    assert shared_db.url() == ""
