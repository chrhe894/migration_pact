"""General time limit engine, driven by configuration.

Example:
    from datetime import datetime
    from time_limits import Engine, load_config
    e = Engine(load_config())
    d = e.create("F-AMMR-46", "A-1", start_at=datetime(2027, 3, 1, 9), start_code="S-GODT")
    e.apply_attribute("F-AMMR-46", "AVVIK", at=datetime(2027, 5, 10), case_id="A-1")
    e.record_event("S-UNDERR", datetime(2027, 5, 15, 10), "A-1")

Through the service (SQLite):
    from time_limits import Service, SqliteStore
    svc = Service(SqliteStore("time_limits.db"))
    svc.execute("mv-case-system", "A-1", {"type": "create", "at": "2027-03-01 09:00",
                                          "template": "F-AMMR-46", "start_code": "S-GODT"})
"""
from .accumulator import Counter
from .calendar import Calendar
from .config import Config, ConfigError, load_config
from .duration import Duration, Unit
from .engine import ActionRejected, ApplyResult, Engine, InvalidRequest
from .model import ActionSpec, ActionType, Deadline, Flag, Kind, Level, Mode, Status, Template, Trigger
from .process import Process
from .rules import CalcRule, compute_end
from .service import Conflict, NotAllowed, Service
from .store import SqliteStore

__all__ = [
    "ActionRejected", "ActionSpec", "ActionType", "ApplyResult", "CalcRule", "Calendar", "Config", "ConfigError",
    "Conflict", "Counter", "Deadline", "Duration", "Engine", "Flag", "InvalidRequest", "Kind", "Level", "Mode",
    "NotAllowed", "Process", "Service", "SqliteStore", "Status", "Template", "Trigger", "Unit", "compute_end",
    "load_config",
]
