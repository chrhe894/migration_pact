"""Data model: templates, actions, time limits, events, outcomes, notices and the audit log.

All codes are English. Display texts come from config/labels/*.yaml.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .duration import Duration


@dataclass(frozen=True)
class Category:
    """Consequence category, from config/consequence_categories.yaml."""
    code: str
    keeps_open: bool = False
    hard_limit: bool = False
    label: object = ""


class ActionType(str, Enum):
    EXTEND = "EXTEND"
    SHORTEN = "SHORTEN"
    FREEZE = "FREEZE"
    POSTPONE = "POSTPONE"
    PROCEDURE_CHANGE = "PROCEDURE_CHANGE"
    CONSEQUENCE_SUSPENDED = "CONSEQUENCE_SUSPENDED"
    NO_EFFECT = "NO_EFFECT"


class Mode(str, Enum):
    REPLACE = "REPLACE"
    ADD = "ADD"
    RESTART = "RESTART"            # the same length again from a new start
    UNTIL_EVENT = "UNTIL_EVENT"
    BY_AGREEMENT = "BY_AGREEMENT"
    NONE = "NONE"


class Trigger(str, Enum):
    DIRECT = "DIRECT"
    AUTHORITY = "AUTHORITY"
    COURT = "COURT"
    COUNCIL = "COUNCIL"
    OTHER_STATE = "OTHER_STATE"
    AGREEMENT = "AGREEMENT"


class Status(str, Enum):
    PENDING = "PENDING"                    # waiting for its start
    RUNNING = "RUNNING"
    FROZEN = "FROZEN"                      # a new time limit waits for its start
    SHADOWED = "SHADOWED"                  # a shortened time limit applies for now, then reverts
    SUPERSEDED = "SUPERSEDED"
    MET = "MET"
    MET_LATE = "MET_LATE"
    EXPIRED = "EXPIRED"
    OVERDUE = "OVERDUE"                    # passed, but the obligation remains
    CONSEQUENCE_PENDING = "CONSEQUENCE_PENDING"
    PROCEDURE_CHANGED = "PROCEDURE_CHANGED"
    CANCELLED = "CANCELLED"
    STOPPED = "STOPPED"


ACTIVE = {Status.PENDING, Status.RUNNING, Status.FROZEN, Status.SHADOWED}
OPEN = ACTIVE | {Status.OVERDUE, Status.CONSEQUENCE_PENDING}


class Level(str, Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    EXPIRED = "EXPIRED"


class Flag(str, Enum):
    EXTENDED = "EXTENDED"
    SHORTENED = "SHORTENED"          # also accelerated procedure
    FROZEN = "FROZEN"
    POSTPONED = "POSTPONED"
    OPEN_ENDED = "OPEN_ENDED"        # applies until an event


class Kind(str, Enum):
    ORDINARY = "ORDINARY"
    SUCCESSOR = "SUCCESSOR"          # replaces its predecessor (new start)
    BRANCH = "BRANCH"                # applies for now, the predecessor reverts afterwards
    REVIEW = "REVIEW"


@dataclass
class ActionSpec:
    attributes: frozenset[str]
    type: ActionType
    mode: Mode
    duration: Duration | None = None
    cap: bool = False
    new_start: str | None = None
    until: str | None = None
    trigger: Trigger = Trigger.DIRECT
    requirement: object = ""
    consequence_text: object = None
    consequence_category: str | None = None
    reverts: bool = False
    excludes: frozenset[str] = frozenset()
    source: str = ""
    unclear: object = ""
    input_required: bool = False
    review_every: Duration | None = None
    review_event: str | None = None
    target_template: str | None = None
    summary: object = ""

    def label(self) -> str:
        return " + ".join(sorted(self.attributes))


@dataclass
class Template:
    id: str
    name: object
    framework: str
    act: str
    source: str
    duration: Duration | None
    start_codes: list[str]
    rule: str
    category: str
    consequence: object = ""
    actions: list[ActionSpec] = field(default_factory=list)
    stop_events: list[str] = field(default_factory=list)
    restart_events: list[str] = field(default_factory=list)
    on_expiry: str | None = None
    on_warning: str | None = None
    target: Duration | None = None
    backward: bool = False
    warning: Duration | None = None
    references: dict = field(default_factory=dict)
    jurisdiction: str | None = None
    note: object = ""
    start_note: object = ""
    variants: object = ""
    description: object = ""        # longer descriptive text (the name is the short name)
    version: int | None = None      # set for templates created in the service (stored in the database)

    @property
    def key(self) -> str:
        """The engine looks templates up by key: the id, or id@version for stored templates."""
        return self.id if self.version is None else f"{self.id}@{self.version}"


@dataclass
class HistoryEntry:
    at: datetime | None
    code: str
    params: dict
    text: str
    actor: str = ""
    source: str = ""
    end_before: datetime | None = None
    end_after: datetime | None = None


@dataclass
class Deadline:
    id: str
    case_id: str
    template_id: str
    name: str
    source: str
    duration: Duration | None
    rule: str
    category: str
    consequence: object
    jurisdiction: str
    kind: Kind = Kind.ORDINARY
    status: Status = Status.PENDING
    awaiting: list[str] = field(default_factory=list)
    start_code: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    extra: list[Duration] = field(default_factory=list)
    attributes: set[str] = field(default_factory=set)
    branch_attrs: set[str] = field(default_factory=set)
    owned_by_branch: set[str] = field(default_factory=set)
    parent_id: str | None = None
    root_id: str | None = None
    successor_pending: str | None = None
    parent_runs: bool = True
    reverts_to: str | None = None
    blocked_until: str | None = None
    suspended_until: str | None = None
    open_until: str | None = None
    target: Duration | None = None
    target_end: datetime | None = None
    on_expiry: str | None = None
    stop_events: list[str] = field(default_factory=list)
    restart_events: list[str] = field(default_factory=list)
    backward: bool = False
    deferred: list[dict] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    history: list[HistoryEntry] = field(default_factory=list)
    processed: bool = False
    warning: Duration | None = None
    warn_at: datetime | None = None
    warned: bool = False
    flags: list = field(default_factory=list)
    used: dict = field(default_factory=dict)
    references: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)
    template_key: str | None = None
    template_version: int | None = None


@dataclass
class Event:
    code: str
    at: datetime
    case_id: str
    data: dict = field(default_factory=dict)
    actor: str = ""
    source: str = ""
    internal: bool = False
    registered_at: datetime | None = None


@dataclass
class Outcome:
    at: datetime
    case_id: str
    deadline_id: str
    name: str
    category: str
    text: object
    status: Status
    note: str = ""
    retracted: bool = False


@dataclass
class Notice:
    at: datetime
    case_id: str
    deadline_id: str
    name: str
    end_at: datetime
    threshold: Duration
    text: str


@dataclass
class AuditEntry:
    at: datetime | None
    case_id: str
    code: str
    params: dict
    text: str
    deadline_id: str | None = None
    actor: str = ""
    source: str = ""
