"""The demo: the service with SQLite, a controllable clock, and the connected systems.

The clock is stored in the database. Moving it forward carries out the steps of the plan that
fall in the period, day by day. At the end of every day the service's daily rollup runs (which
moves every case's clock with tick), and the outbox is delivered to a simulated task list.
"""
from __future__ import annotations

import json
from datetime import datetime, time, timedelta
from pathlib import Path

from time_limits import Service, SqliteStore, load_config
from time_limits.commands import parse_time

from . import journeys

HERE = Path(__file__).resolve().parent
DEFAULT_DB = HERE / "prototype.db"
SETTINGS = HERE / "config" / "settings.yaml"
UI = "handlaggare"

DEMO_SCHEMA = """
CREATE TABLE IF NOT EXISTS demo_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    individual TEXT,
    system TEXT NOT NULL,
    text TEXT NOT NULL,
    ok INTEGER NOT NULL,
    detail TEXT
);
CREATE TABLE IF NOT EXISTS demo_inbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    individual TEXT,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    deadline TEXT
);
"""


class Demo:
    def __init__(self, db: str | Path = DEFAULT_DB, reset: bool = False):
        db = Path(db)
        if reset:
            for suffix in ("", "-wal", "-shm"):
                p = Path(str(db) + suffix)
                if p.exists():
                    p.unlink()
        self.cfg = load_config(SETTINGS)
        self.store = SqliteStore(db)
        self.store.db.executescript(DEMO_SCHEMA)
        self.now = None
        self.svc = Service(self.store, self.cfg, clock=lambda: self.now, language="sv")
        self.plan, self.people = journeys.plan()
        saved = self.store.get_meta("demo_now")
        if saved:
            self.now = datetime.fromisoformat(saved)
        else:
            self._seed()

    # ------------------------------------------------------------------ setup
    def _seed(self) -> None:
        self.now = self.plan[0].at - timedelta(minutes=1)
        self.svc.subscribe("arendehantering", "https://uppgifter.intern/api/notiser", kinds=("warning", "outcome", "retraction"))
        self._save_now()
        self.advance(journeys.START_NOW)

    def _save_now(self) -> None:
        with self.store.transaction():
            self.store.set_meta("demo_now", self.now.isoformat(sep=" "))

    # ------------------------------------------------------------------ the clock
    def advance(self, to: datetime) -> dict:
        """Moves the simulated clock to `to`, carrying out the plan day by day."""
        if to <= self.now:
            return {"steps": 0}
        start = self.now
        todo = [s for s in self.plan if start < s.at <= to]
        done = 0
        day = start.date()
        while True:
            end_of_day = datetime.combine(day, time(23, 59))
            boundary = min(end_of_day, to)
            while todo and todo[0].at <= boundary:
                self._run(todo.pop(0))
                done += 1
            self.now = boundary
            if boundary == end_of_day:
                self.svc.daily_rollup(boundary)
            else:
                self.svc.tick(boundary)
            self._deliver()
            if boundary >= to:
                break
            day += timedelta(days=1)
        self._save_now()
        return {"steps": done, "from": start, "to": to}

    def _run(self, step: journeys.Step) -> None:
        self.now = step.at
        try:
            self.svc.execute(step.client, step.individual, dict(step.command, at=step.at))
            self._log(step.at, step.individual, step.client, step.text, True)
        except Exception as exc:      # noqa: BLE001 - a simulated system logs its errors and goes on
            self._log(step.at, step.individual, step.client, step.text, False, f"{type(exc).__name__}: {exc}")

    def _deliver(self) -> None:
        """The simulated task list receives the outbox."""
        def sender(sub, msg):
            p = msg["payload"]
            self.store.db.execute("INSERT INTO demo_inbox (at, individual, kind, text, deadline) VALUES (?, ?, ?, ?, ?)",
                                  (p.get("at") or msg["created_at"], msg["case_id"], msg["kind"],
                                   f"{p.get('name') or ''}: {p.get('text') or ''}".strip(": "), p.get("deadline")))
        self.svc.dispatch(sender, limit=1000)

    def _log(self, at, individual, system, text, ok, detail=None) -> None:
        with self.store.transaction():
            self.store.db.execute("INSERT INTO demo_log (at, individual, system, text, ok, detail) VALUES (?, ?, ?, ?, ?, ?)",
                                  (at.isoformat(sep=" ") if isinstance(at, datetime) else at, individual, system,
                                   text, 1 if ok else 0, detail))

    # ------------------------------------------------------------------ the user interface
    def ui(self, individual: str, command: dict, text: str, actor: str = "Handläggare") -> dict:
        """A command from the user interface, at the simulated time."""
        cmd = dict(command, at=self.now, actor=actor)
        try:
            result = self.svc.execute(UI, individual, cmd)
            self._log(self.now, individual, UI, text, True)
            self._deliver()
            return result
        except Exception as exc:      # noqa: BLE001
            self._log(self.now, individual, UI, text, False, f"{type(exc).__name__}: {exc}")
            raise

    def preview(self, individual: str, command: dict, actor: str = "Handläggare"):
        """Runs a command on a rebuilt copy of the case. Nothing is saved.

        Returns the result and the snapshots before and after. This is how a real service could
        offer a preview (requirements UI-27 and UI-32): the engine is the same, only the save is left out.
        """
        from time_limits import commands
        cmd = commands.normalize(dict(command, at=self.now, actor=actor))
        self.svc.authorize(UI, individual, cmd)
        if cmd["type"] == "create":
            self.svc._pin_version(cmd)
        engine = self.svc.engine_for(individual)
        before = engine.snapshot("sv", individual)
        result = commands.apply(engine, individual, cmd)
        return result, before, engine.snapshot("sv", individual)

    def log(self, individual: str | None = None, limit: int = 50) -> list[dict]:
        sql, args = "SELECT * FROM demo_log", []
        if individual:
            sql, args = sql + " WHERE individual = ?", [individual]
        rows = self.store.db.execute(sql + " ORDER BY id DESC LIMIT ?", args + [limit]).fetchall()
        return [dict(r) for r in rows]

    def inbox(self, limit: int = 30) -> list[dict]:
        rows = self.store.db.execute("SELECT * FROM demo_inbox ORDER BY at DESC, id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def upcoming(self, limit: int = 40) -> list[journeys.Step]:
        return [s for s in self.plan if s.at > self.now][:limit]

    def individuals(self) -> list[dict]:
        ids = set(self.people) | set(self.store.case_ids())
        out = []
        for i in sorted(ids):
            p = dict(self.people.get(i) or {"id": i, "journey": "UI", "journey_name": "Skapad i gränssnittet",
                                             "variant": "", "description": ""})
            row = self.store.get_case(i)
            state = json.loads(row["state"]) if row else {"deadlines": []}
            ds = state.get("deadlines", [])
            p["deadlines"] = ds
            p["open"] = [d for d in ds if d["status"] in ("PENDING", "RUNNING", "FROZEN", "SHADOWED", "OVERDUE",
                                                          "CONSEQUENCE_PENDING")]
            p["started"] = self.people.get(i, {}).get("start", self.now) <= self.now
            out.append(p)
        return out

    def parse(self, value) -> datetime:
        return parse_time(value)
