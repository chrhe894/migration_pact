"""Storage for the service: SQLite now, the same interface for PostgreSQL later.

Tables:
    commands        the command log, append-only. The truth: a case is rebuilt by replaying it
    cases           one row per case: configuration version, clock, next due time, cached state (JSON)
    outbox          warnings, outcomes and retractions to deliver to subscribers (at least once)
    subscriptions   which client wants which messages, and where to (target)
    external_ids    a client's own id for a case
    templates       templates created in the service (for example from the user interface), one row per
                    version: draft, published, superseded or retired
    stat_events     statistics: one row per change in a case, append-only (see statistics.py)
    stat_daily      statistics: counts of the time limits per day and combination of dimensions

Only the standard library is used (sqlite3). A PostgreSQL store implements the same methods,
with BEGIN ... FOR UPDATE on the case row instead of BEGIN IMMEDIATE, and JSONB columns.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS commands (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    client TEXT NOT NULL,
    idempotency_key TEXT,
    request_hash TEXT NOT NULL,
    command TEXT NOT NULL,
    result TEXT,
    config_version TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    UNIQUE (client, idempotency_key)
);
CREATE INDEX IF NOT EXISTS commands_case ON commands (case_id, seq);
CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    config_version TEXT NOT NULL,
    replayed_with TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    clock TEXT,
    next_due TEXT,
    last_seq INTEGER NOT NULL,
    state TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS cases_due ON cases (next_due);
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    key TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL,
    sent_at TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT
);
CREATE INDEX IF NOT EXISTS outbox_pending ON outbox (sent_at, id);
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client TEXT NOT NULL,
    target TEXT NOT NULL,
    kinds TEXT NOT NULL,
    case_pattern TEXT NOT NULL DEFAULT '*',
    refs TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS templates (
    template_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    status TEXT NOT NULL,
    definition TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    published_at TEXT,
    PRIMARY KEY (template_id, version)
);
CREATE TABLE IF NOT EXISTS stat_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_ref TEXT NOT NULL,
    deadline_ref TEXT,
    event TEXT NOT NULL,
    occurred_at TEXT,
    registered_at TEXT NOT NULL,
    client TEXT NOT NULL,
    seq INTEGER NOT NULL,
    template TEXT,
    template_version INTEGER,
    kind TEXT,
    category TEXT,
    refs TEXT NOT NULL DEFAULT '{}',
    data TEXT NOT NULL DEFAULT '{}',
    config_version TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS stat_events_occurred ON stat_events (occurred_at);
CREATE INDEX IF NOT EXISTS stat_events_registered ON stat_events (registered_at);
CREATE TABLE IF NOT EXISTS stat_daily (
    day TEXT NOT NULL,
    dims TEXT NOT NULL,
    count INTEGER NOT NULL,
    computed_at TEXT NOT NULL,
    PRIMARY KEY (day, dims)
);
CREATE TABLE IF NOT EXISTS external_ids (
    client TEXT NOT NULL,
    external_id TEXT NOT NULL,
    case_id TEXT NOT NULL,
    PRIMARY KEY (client, external_id)
);
"""
SCHEMA_VERSION = "3"


class SqliteStore:
    def __init__(self, path: str | Path = ":memory:"):
        self.path = str(path)
        # isolation_level=None: transactions are started explicitly with BEGIN IMMEDIATE
        self.db = sqlite3.connect(self.path, isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        if self.path != ":memory:":
            self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self.db.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
        self._depth = 0

    def close(self) -> None:
        self.db.close()

    @contextmanager
    def transaction(self):
        """One write transaction. BEGIN IMMEDIATE takes the write lock at once, so two commands
        for the same case can never be applied at the same time."""
        if self._depth:
            self._depth += 1
            try:
                yield
            finally:
                self._depth -= 1
            return
        self.db.execute("BEGIN IMMEDIATE")
        self._depth = 1
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        else:
            self.db.execute("COMMIT")
        finally:
            self._depth = 0

    # ------------------------------------------------------------------ commands
    def find_idempotent(self, client: str, key: str) -> dict | None:
        row = self.db.execute("SELECT * FROM commands WHERE client = ? AND idempotency_key = ?",
                              (client, key)).fetchone()
        return dict(row) if row else None

    def commands(self, case_id: str) -> list[dict]:
        rows = self.db.execute("SELECT seq, client, command, recorded_at FROM commands WHERE case_id = ? ORDER BY seq",
                               (case_id,)).fetchall()
        return [{"seq": r["seq"], "client": r["client"], "command": json.loads(r["command"]),
                 "recorded_at": r["recorded_at"]} for r in rows]

    def append_command(self, case_id: str, client: str, key: str | None, request_hash: str, command: dict,
                       result: dict, config_version: str, recorded_at: str) -> int:
        cur = self.db.execute(
            "INSERT INTO commands (case_id, client, idempotency_key, request_hash, command, result, config_version,"
            " recorded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (case_id, client, key, request_hash, json.dumps(command, ensure_ascii=False),
             json.dumps(result, ensure_ascii=False), config_version, recorded_at))
        return int(cur.lastrowid)

    # ------------------------------------------------------------------ cases
    def get_case(self, case_id: str) -> dict | None:
        row = self.db.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        return dict(row) if row else None

    def save_case(self, case_id: str, *, config_version: str, replayed_with: str, now: str, clock: str | None,
                  next_due: str | None, last_seq: int, state: dict) -> None:
        self.db.execute(
            "INSERT INTO cases (case_id, config_version, replayed_with, created_at, updated_at, clock, next_due,"
            " last_seq, state) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (case_id) DO UPDATE SET replayed_with = excluded.replayed_with,"
            " updated_at = excluded.updated_at, clock = excluded.clock, next_due = excluded.next_due,"
            " last_seq = excluded.last_seq, state = excluded.state",
            (case_id, config_version, replayed_with, now, now, clock, next_due, last_seq,
             json.dumps(state, ensure_ascii=False)))

    def case_ids(self) -> list[str]:
        return [r[0] for r in self.db.execute("SELECT case_id FROM cases ORDER BY case_id")]

    def due_cases(self, now: str) -> list[str]:
        return [r[0] for r in self.db.execute(
            "SELECT case_id FROM cases WHERE next_due IS NOT NULL AND next_due <= ? ORDER BY next_due", (now,))]

    def states(self):
        for r in self.db.execute("SELECT case_id, state FROM cases ORDER BY case_id"):
            yield r["case_id"], json.loads(r["state"])

    # ------------------------------------------------------------------ outbox
    def outbox_keys(self, case_id: str) -> set[str]:
        return {r[0] for r in self.db.execute("SELECT key FROM outbox WHERE case_id = ?", (case_id,))}

    def add_outbox(self, case_id: str, kind: str, key: str, payload: dict, now: str) -> None:
        self.db.execute("INSERT OR IGNORE INTO outbox (case_id, kind, key, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                        (case_id, kind, key, json.dumps(payload, ensure_ascii=False), now))

    def pending_outbox(self, limit: int = 100) -> list[dict]:
        rows = self.db.execute("SELECT * FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT ?", (limit,)).fetchall()
        return [{**dict(r), "payload": json.loads(r["payload"])} for r in rows]

    def outbox(self, case_id: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM outbox", ()
        if case_id:
            sql, args = sql + " WHERE case_id = ?", (case_id,)
        rows = self.db.execute(sql + " ORDER BY id", args).fetchall()
        return [{**dict(r), "payload": json.loads(r["payload"])} for r in rows]

    def mark_sent(self, outbox_id: int, now: str) -> None:
        self.db.execute("UPDATE outbox SET sent_at = ?, attempts = attempts + 1, last_error = NULL WHERE id = ?",
                        (now, outbox_id))

    def mark_failed(self, outbox_id: int, error: str) -> None:
        self.db.execute("UPDATE outbox SET attempts = attempts + 1, last_error = ? WHERE id = ?", (error, outbox_id))

    # ------------------------------------------------------------------ subscriptions and external ids
    def add_subscription(self, client: str, target: str, kinds: list[str], case_pattern: str = "*",
                         refs: dict | None = None) -> int:
        cur = self.db.execute("INSERT INTO subscriptions (client, target, kinds, case_pattern, refs) VALUES (?, ?, ?, ?, ?)",
                              (client, target, json.dumps(kinds), case_pattern, json.dumps(refs or {})))
        return int(cur.lastrowid)

    def subscriptions(self) -> list[dict]:
        rows = self.db.execute("SELECT * FROM subscriptions ORDER BY id").fetchall()
        return [{**dict(r), "kinds": json.loads(r["kinds"]), "refs": json.loads(r["refs"])} for r in rows]

    def link_external(self, client: str, external_id: str, case_id: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO external_ids (client, external_id, case_id) VALUES (?, ?, ?)",
                        (client, external_id, case_id))

    def resolve_external(self, client: str, external_id: str) -> str | None:
        row = self.db.execute("SELECT case_id FROM external_ids WHERE client = ? AND external_id = ?",
                              (client, external_id)).fetchone()
        return row[0] if row else None

    # ------------------------------------------------------------------ templates
    def add_template_version(self, template_id: str, definition: dict, created_by: str, now: str) -> int:
        row = self.db.execute("SELECT MAX(version) FROM templates WHERE template_id = ?", (template_id,)).fetchone()
        version = (row[0] or 0) + 1
        self.db.execute("INSERT INTO templates (template_id, version, status, definition, created_by, created_at)"
                        " VALUES (?, ?, 'draft', ?, ?, ?)",
                        (template_id, version, json.dumps(definition, ensure_ascii=False), created_by, now))
        return version

    def template_versions(self, template_id: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM templates", ()
        if template_id:
            sql, args = sql + " WHERE template_id = ?", (template_id,)
        rows = self.db.execute(sql + " ORDER BY template_id, version", args).fetchall()
        return [{**dict(r), "definition": json.loads(r["definition"])} for r in rows]

    def set_template_status(self, template_id: str, version: int, status: str, now: str | None = None) -> None:
        if status == "published":
            self.db.execute("UPDATE templates SET status = 'superseded' WHERE template_id = ? AND status = 'published'",
                            (template_id,))
            self.db.execute("UPDATE templates SET status = 'published', published_at = ? WHERE template_id = ?"
                            " AND version = ?", (now, template_id, version))
        else:
            self.db.execute("UPDATE templates SET status = ? WHERE template_id = ? AND version = ?",
                            (status, template_id, version))

    # ------------------------------------------------------------------ meta
    def get_meta(self, key: str) -> str | None:
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def set_meta(self, key: str, value: str | None) -> None:
        if value is None:
            self.db.execute("DELETE FROM meta WHERE key = ?", (key,))
        else:
            self.db.execute("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                            (key, value))

    # ------------------------------------------------------------------ statistics
    STAT_COLUMNS = ("case_ref", "deadline_ref", "event", "occurred_at", "registered_at", "client", "seq", "template",
                    "template_version", "kind", "category", "refs", "data", "config_version")

    def add_stat_events(self, rows: list[dict]) -> None:
        cols = self.STAT_COLUMNS
        self.db.executemany(
            f"INSERT INTO stat_events ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
            [tuple(json.dumps(r[c], ensure_ascii=False, sort_keys=True) if c in ("refs", "data") else r.get(c)
                   for c in cols) for r in rows])

    def stat_events(self, since: str | None = None, until: str | None = None, time: str = "occurred",
                    events=None, after_id: int = 0, limit: int | None = None, as_of: str | None = None) -> list[dict]:
        col = {"occurred": "occurred_at", "registered": "registered_at"}[time]
        sql, args = "SELECT * FROM stat_events WHERE id > ?", [after_id]
        if since:
            sql, args = sql + f" AND {col} >= ?", args + [since]
        if until:
            sql, args = sql + f" AND {col} < ?", args + [until]
        if as_of:
            sql, args = sql + " AND registered_at <= ?", args + [as_of]
        if events:
            sql += f" AND event IN ({', '.join('?' for _ in events)})"
            args += list(events)
        sql += " ORDER BY id"
        if limit:
            sql, args = sql + " LIMIT ?", args + [limit]
        rows = self.db.execute(sql, args).fetchall()
        return [{**dict(r), "refs": json.loads(r["refs"]), "data": json.loads(r["data"])} for r in rows]

    def clear_stat_events(self) -> None:
        self.db.execute("DELETE FROM stat_events")

    def replace_daily(self, day: str, rows: list[tuple[dict, int]], now: str) -> None:
        self.db.execute("DELETE FROM stat_daily WHERE day = ?", (day,))
        self.db.executemany("INSERT INTO stat_daily (day, dims, count, computed_at) VALUES (?, ?, ?, ?)",
                            [(day, json.dumps(d, ensure_ascii=False, sort_keys=True), n, now) for d, n in rows])

    def daily(self, since: str | None = None, until: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM stat_daily WHERE 1 = 1", []
        if since:
            sql, args = sql + " AND day >= ?", args + [since]
        if until:
            sql, args = sql + " AND day <= ?", args + [until]
        rows = self.db.execute(sql + " ORDER BY day, dims", args).fetchall()
        return [{**dict(r), "dims": json.loads(r["dims"])} for r in rows]
