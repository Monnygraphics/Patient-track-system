"""Accounts, passwords, sessions and the activity log.

Users live in their own database file, so reloading patients never removes accounts.
Passwords are stored only as salted scrypt hashes. Sessions are stored as token hashes,
so suspending or deleting a person signs them out at once.
"""
import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

import db
import rules
import shared_db

CLINICAL = rules.ROLES                      # reception, nurse, lab, doctor
ALL_ROLES = ("admin",) + CLINICAL
DEPARTMENTS = {"admin": "IT and records", "reception": "Front desk", "nurse": "Nursing",
               "lab": "Laboratory", "doctor": "Outpatient"}
COOKIE = "pts_session"
SESSION_HOURS = 8
MAX_FAILS = 5
LOCK_MINUTES = 5
WRONG = "Wrong username or password."

# Online hosting runs several copies of the app, each with its own temporary database.
# Every copy therefore starts the same accounts from one password set on the host,
# and the sign in cookie is signed so any copy can check it.
# With a shared database every copy sees the same accounts, so none of that is needed.
SHARED = bool(shared_db.url())
HOSTED = os.environ.get("PTS_HOSTED") == "1" and not SHARED
HOSTED_MINIMUM = 12


def host_password() -> str:
    return os.environ.get("PTS_DEMO_PASSWORD", "")


def hosted_ready() -> bool:
    return len(host_password()) >= HOSTED_MINIMUM


def sign(text: str) -> str:
    key = hashlib.scrypt(host_password().encode(), salt=b"pts-session-key", n=2**14, r=8, p=1, dklen=32)
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()


def signed_token(username: str) -> str:
    body = f"{username}|{int(rules.now().timestamp()) + SESSION_HOURS * 3600}"
    return f"{body}|{sign(body)}"


def signed_username(token: str) -> str | None:
    parts = token.split("|")
    if not hosted_ready() or len(parts) != 3 or not parts[1].isdigit():
        return None
    good = hmac.compare_digest(sign(f"{parts[0]}|{parts[1]}"), parts[2])
    return parts[0] if good and int(parts[1]) > rules.now().timestamp() else None


def local_only() -> None:
    if HOSTED:
        raise HTTPException(409, "Account changes are turned off in the online demo. Use the version on the hospital computer.")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE, full_name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin','reception','nurse','lab','doctor')),
  department TEXT NOT NULL DEFAULT '', staff_number TEXT NOT NULL UNIQUE, email TEXT NOT NULL DEFAULT '',
  phone TEXT NOT NULL DEFAULT '', password_hash TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended')),
  must_change_password INTEGER NOT NULL DEFAULT 1, failed_attempts INTEGER NOT NULL DEFAULT 0,
  locked_until TEXT, last_login TEXT, password_changed_at TEXT,
  created_at TEXT NOT NULL, created_by TEXT NOT NULL, updated_at TEXT);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS activity (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  target TEXT NOT NULL DEFAULT '');
"""

# Starting accounts: invented staff. Passwords are generated, never written in the code.
STARTERS = [
    ("admin.harleen", "Harleen Kaur Sandhu", "admin", "active", 0),
    ("admin.david", "David Mwangi Kariuki", "admin", "active", 0),
    ("reception.amina", "Amina Njeri Hassan", "reception", "active", 0),
    ("nurse.joyce", "Joyce Akinyi Odera", "nurse", "active", 0),
    ("lab.peter", "Peter Kamau Gitonga", "lab", "active", 0),
    ("doctor.neema", "Neema Achieng Odhiambo", "doctor", "active", 0),
    ("doctor.arjun", "Arjun Singh Bhogal", "doctor", "suspended", 0),
    ("reception.brian", "Brian Otieno Ochieng", "reception", "active", 1),
]


def path() -> Path:
    return Path(os.environ.get("PTS_USERS_DB") or db.path().with_name("users.db"))


@contextmanager
def connect():
    if SHARED:
        with shared_db.connect() as shared:
            yield shared
        return
    con = sqlite3.connect(path(), timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def now() -> str:
    return rules.now().replace(microsecond=0).isoformat()


def later(**delta) -> str:
    return (rules.now().replace(microsecond=0) + timedelta(**delta)).isoformat()


def passed(stamp: str) -> bool:
    return rules.minutes_between(stamp, rules.now()) >= 0


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${key.hex()}"


def check_password(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[4])
    return hmac.compare_digest(hash_password(password, salt), stored)


# Used when the username does not exist, so both cases take the same time.
DUMMY = hash_password(secrets.token_urlsafe(16))


def strong_enough(password: str) -> None:
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(422, "Use at least 8 characters with letters and numbers.")


def new_password() -> str:
    words = ("Amber", "Cedar", "River", "Lotus", "Maple", "Coral", "Hazel", "Indigo")
    return f"{secrets.choice(words)}-{secrets.choice(words)}-{secrets.randbelow(9000) + 1000}"


def log(con, actor: str, action: str, target: str = "") -> None:
    con.execute("INSERT INTO activity (at, actor, action, target) VALUES (?, ?, ?, ?)",
                [now(), actor, action, target])


def create(con, *, username, full_name, role, password, created_by, email="", phone="", department="",
           staff_number="", status="active", must_change=1) -> int:
    number = staff_number or f"GN-{(con.execute('SELECT COALESCE(MAX(id), 0) FROM users').fetchone()[0] + 1):04d}"
    row = {
        "username": username, "full_name": full_name, "role": role,
        "department": department or DEPARTMENTS[role], "staff_number": number, "email": email, "phone": phone,
        "password_hash": hash_password(password), "status": status, "must_change_password": must_change,
        "created_at": now(), "created_by": created_by}
    marks = ", ".join("?" for _ in row)
    return con.execute(f"INSERT INTO users ({', '.join(row)}) VALUES ({marks}) RETURNING id",
                       list(row.values())).fetchone()[0]


def setup() -> None:
    """Make the tables, and on first run the starting accounts."""
    if SHARED and len(host_password()) < HOSTED_MINIMUM:
        return  # tables come from data/supabase-auth.sql; accounts need a starting password
    with connect() as con:
        if not SHARED:
            con.executescript(SCHEMA)
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            return
        shared = os.environ.get("PTS_DEMO_PASSWORD")
        if HOSTED and not hosted_ready():
            shared = None
        lines = ["Starting accounts for this computer. Keep this file private; it is not in git.", ""]
        for number, (username, name, role, status, must_change) in enumerate(STARTERS, 1):
            password = shared or new_password()
            create(con, username=username, full_name=name, role=role, password=password, created_by="setup",
                   email=f"{username}@example.org", phone=f"0700 000 {900 + number}",
                   status=status, must_change=1 if SHARED else 0 if HOSTED else must_change)
            note = " (suspended)" if status == "suspended" else " (must change password)" if must_change else ""
            lines.append(f"{role:<10} {username:<18} {password}{note}")
        log(con, "setup", "Created starting accounts")
        if not shared and not HOSTED and not SHARED:
            path().with_name("demo-logins.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


PUBLIC = ("id", "username", "full_name", "role", "department", "staff_number", "email", "phone", "status",
          "must_change_password", "last_login", "created_at", "created_by", "updated_at", "locked_until")


def public(row) -> dict:
    """Never includes the password hash."""
    return {k: row[k] for k in PUBLIC}


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def signed_in(request: Request) -> dict:
    token = request.cookies.get(COOKIE)
    if token and HOSTED:
        username = signed_username(token)
        if username:
            with connect() as con:
                row = con.execute("SELECT * FROM users WHERE username = ?", [username]).fetchone()
            if row and row["status"] == "active":
                return public(row)
    elif token:
        with connect() as con:
            row = con.execute(
                """SELECT u.*, s.expires_at AS session_ends FROM sessions s JOIN users u ON u.id = s.user_id
                   WHERE s.token_hash = ?""", [digest(token)]).fetchone()
        if row and row["status"] == "active" and not passed(row["session_ends"]):
            return public(row)
    raise HTTPException(401, "Please sign in.")


def ready(user: dict = Depends(signed_in)) -> dict:
    """Signed in and past the first password change."""
    if user["must_change_password"]:
        raise HTTPException(403, "Change your password to continue.")
    return user


def admin(user: dict = Depends(ready)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Only an administrator can do this.")
    return user


router = APIRouter(prefix="/api")

INTEGRITY: tuple = (sqlite3.IntegrityError,)
if SHARED:
    import psycopg

    INTEGRITY += (psycopg.IntegrityError,)


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class PasswordChange(BaseModel):
    current: str = Field(min_length=1, max_length=200)
    new: str = Field(min_length=1, max_length=200)


class Person(BaseModel):
    full_name: str = Field(min_length=3, max_length=80)
    role: str
    department: str = Field("", max_length=60)
    email: str = Field("", max_length=120, pattern=r"^$|^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str = Field("", max_length=30)
    staff_number: str = Field("", max_length=20)


class NewPerson(Person):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")
    password: str = Field(min_length=1, max_length=200)


class Status(BaseModel):
    status: str


class Reset(BaseModel):
    password: str = Field(min_length=1, max_length=200)


@router.post("/auth/login")
def login(body: Login, request: Request, response: Response):
    if HOSTED and not hosted_ready():
        raise HTTPException(503, "Sign in is not set up on this server yet.")
    username = body.username.strip().lower()
    with connect() as con:
        row = con.execute("SELECT * FROM users WHERE username = ?", [username]).fetchone()
        if row and row["locked_until"] and not passed(row["locked_until"]):
            raise HTTPException(429, f"Too many attempts. Try again in {LOCK_MINUTES} minutes.")
        good = check_password(body.password, row["password_hash"] if row else DUMMY)
        if not row or not good:
            if row:
                fails = row["failed_attempts"] + 1
                locked = later(minutes=LOCK_MINUTES) if fails >= MAX_FAILS else None
                con.execute("UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                            [0 if locked else fails, locked, row["id"]])
            log(con, username[:40], "Failed sign in")
            con.commit()
            raise HTTPException(401, WRONG)
        if row["status"] != "active":
            log(con, row["username"], "Blocked sign in (suspended)")
            con.commit()
            raise HTTPException(403, "This account is suspended. Contact your administrator.")
        token = signed_token(row["username"]) if HOSTED else secrets.token_urlsafe(32)
        con.execute("DELETE FROM sessions WHERE expires_at < ?", [now()])
        con.execute("INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                    [digest(token), row["id"], now(), later(hours=SESSION_HOURS)])
        con.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL, last_login = ? WHERE id = ?",
                    [now(), row["id"]])
        log(con, row["username"], "Signed in")
        user = public(con.execute("SELECT * FROM users WHERE id = ?", [row["id"]]).fetchone())
    response.set_cookie(COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https", path="/")
    return user


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token:
        with connect() as con:
            con.execute("DELETE FROM sessions WHERE token_hash = ?", [digest(token)])
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/auth/me")
def me(user: dict = Depends(signed_in)):
    return user


@router.post("/auth/password")
def change_password(body: PasswordChange, request: Request, user: dict = Depends(signed_in)):
    local_only()
    strong_enough(body.new)
    with connect() as con:
        row = con.execute("SELECT password_hash FROM users WHERE id = ?", [user["id"]]).fetchone()
        if not check_password(body.current, row["password_hash"]):
            raise HTTPException(403, "Your current password is wrong.")
        if body.new == body.current:
            raise HTTPException(422, "Choose a password you have not just used.")
        con.execute("""UPDATE users SET password_hash = ?, must_change_password = 0, password_changed_at = ?
                       WHERE id = ?""", [hash_password(body.new), now(), user["id"]])
        # Other devices are signed out.
        con.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?",
                    [user["id"], digest(request.cookies[COOKIE])])
        log(con, user["username"], "Changed own password")
    return {"ok": True}


@router.get("/auth/contacts")
def contacts():
    """Shown on the sign up page, before anyone signs in."""
    with connect() as con:
        return [dict(r) for r in con.execute(
            """SELECT full_name, department, email, phone FROM users
               WHERE role = 'admin' AND status = 'active' ORDER BY id""")]


def find(con, user_id: int):
    row = con.execute("SELECT * FROM users WHERE id = ?", [user_id]).fetchone()
    if not row:
        raise HTTPException(404, "User not found.")
    return row


def keep_an_admin(con, row, actor: dict) -> None:
    if row["id"] == actor["id"]:
        raise HTTPException(409, "You cannot do this to your own account.")
    if row["role"] == "admin" and row["status"] == "active":
        count = con.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND status = 'active'").fetchone()[0]
        if count <= 1:
            raise HTTPException(409, "There must be at least one active administrator.")


@router.get("/admin/users")
def users(_: dict = Depends(admin)):
    with connect() as con:
        return [public(r) for r in con.execute("SELECT * FROM users ORDER BY id")]


@router.get("/admin/activity")
def activity(_: dict = Depends(admin)):
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM activity ORDER BY id DESC LIMIT 100")]


@router.post("/admin/users")
def add_user(body: NewPerson, actor: dict = Depends(admin)):
    local_only()
    if body.role not in ALL_ROLES:
        raise HTTPException(422, "Choose a role.")
    strong_enough(body.password)
    data = body.model_dump()
    data["username"] = data["username"].lower()
    data["full_name"] = " ".join(data["full_name"].split())
    try:
        with connect() as con:
            uid = create(con, created_by=actor["username"], **data)
            log(con, actor["username"], "Added user", data["username"])
            return public(find(con, uid))
    except INTEGRITY:
        raise HTTPException(409, "That username or staff number is already used.")


@router.put("/admin/users/{user_id}")
def edit_user(user_id: int, body: Person, actor: dict = Depends(admin)):
    local_only()
    if body.role not in ALL_ROLES:
        raise HTTPException(422, "Choose a role.")
    try:
        with connect() as con:
            con.execute("BEGIN IMMEDIATE")
            row = find(con, user_id)
            if body.role != row["role"] and row["role"] == "admin":
                keep_an_admin(con, row, actor)
            data = body.model_dump()
            data["department"] = data["department"] or DEPARTMENTS[body.role]
            data["staff_number"] = data["staff_number"] or row["staff_number"]
            sets = ", ".join(f"{k} = ?" for k in data)
            con.execute(f"UPDATE users SET {sets}, updated_at = ? WHERE id = ?", [*data.values(), now(), user_id])
            if body.role != row["role"]:
                con.execute("DELETE FROM sessions WHERE user_id = ?", [user_id])
            log(con, actor["username"], "Edited user", row["username"])
            return public(find(con, user_id))
    except INTEGRITY:
        raise HTTPException(409, "That staff number is already used.")


@router.post("/admin/users/{user_id}/status")
def set_status(user_id: int, body: Status, actor: dict = Depends(admin)):
    local_only()
    if body.status not in ("active", "suspended"):
        raise HTTPException(422, "Choose active or suspended.")
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = find(con, user_id)
        if body.status == "suspended":
            keep_an_admin(con, row, actor)
            con.execute("DELETE FROM sessions WHERE user_id = ?", [user_id])
        con.execute("""UPDATE users SET status = ?, failed_attempts = 0, locked_until = NULL, updated_at = ?
                       WHERE id = ?""", [body.status, now(), user_id])
        log(con, actor["username"], "Suspended user" if body.status == "suspended" else "Reactivated user",
            row["username"])
        return public(find(con, user_id))


@router.post("/admin/users/{user_id}/password")
def reset_password(user_id: int, body: Reset, actor: dict = Depends(admin)):
    local_only()
    strong_enough(body.password)
    with connect() as con:
        row = find(con, user_id)
        if row["id"] == actor["id"]:
            raise HTTPException(409, "Change your own password from My account.")
        con.execute("""UPDATE users SET password_hash = ?, must_change_password = 1, failed_attempts = 0,
                       locked_until = NULL, updated_at = ? WHERE id = ?""",
                    [hash_password(body.password), now(), user_id])
        con.execute("DELETE FROM sessions WHERE user_id = ?", [user_id])
        log(con, actor["username"], "Reset password", row["username"])
    return {"ok": True}


@router.delete("/admin/users/{user_id}")
def delete_user(user_id: int, actor: dict = Depends(admin)):
    local_only()
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        row = find(con, user_id)
        keep_an_admin(con, row, actor)
        con.execute("DELETE FROM users WHERE id = ?", [user_id])
        log(con, actor["username"], "Deleted user", row["username"])
    return {"ok": True}
