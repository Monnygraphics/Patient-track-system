"""Shared account database (Supabase Postgres), used when SUPABASE_DB_URL is set.

It accepts the same simple SQL as the local SQLite file, so auth.py works with both.
The connection string is a secret: set it on the host, never in the code.
"""
import os
from contextlib import contextmanager
from urllib.parse import quote


# This project's transaction pooler. None of this is secret; the password is.
POOLER = "postgresql://postgres.aofsdervkamxthnjlzmv:{}@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"


def url() -> str:
    """SUPABASE_DB_URL may hold the whole connection line, or only the database password."""
    value = os.environ.get("SUPABASE_DB_URL", "").strip()
    if not value or "://" in value:
        return value
    return POOLER.format(quote(value, safe=""))


class Row(dict):
    """Read a column by name, or by position like sqlite3.Row."""

    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


def translate(sql: str) -> str | None:
    if sql.lstrip().upper().startswith("BEGIN"):
        return None                       # psycopg already runs inside a transaction
    return sql.replace("%", "%%").replace("?", "%s")


def row_factory(cursor):
    names = [c.name for c in cursor.description] if cursor.description else []
    return lambda values: Row(zip(names, values))


class Connection:
    def __init__(self, real):
        self.real = real

    def execute(self, sql: str, params=()):
        text = translate(sql)
        if text is None:
            return None
        cursor = self.real.cursor(row_factory=row_factory)
        cursor.execute(text, list(params))
        return cursor

    def commit(self):
        self.real.commit()


@contextmanager
def connect():
    import psycopg                        # only needed when a shared database is set

    try:
        real = psycopg.connect(url(), connect_timeout=10, prepare_threshold=None)
    except psycopg.OperationalError as problem:
        # The reason only (wrong password, unknown host...). The connection line is never logged.
        reason = str(problem).replace(os.environ.get("SUPABASE_DB_URL", "") or "-", "[hidden]")
        print("DB-CONNECT-REASON:", " ".join(reason.split())[-240:])
        raise
    try:
        yield Connection(real)
        real.commit()
    except BaseException:
        real.rollback()
        raise
    finally:
        real.close()
