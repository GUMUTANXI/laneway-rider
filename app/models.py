"""Public applicant contracts. Staff tokens and the identity vault are upstream."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool

VERSION = "2026.12-demo.1"
Action = Literal["show_stations", "booking_confirmed", "handoff", "end_minor"]
Code = Literal[
    "name_token", "birth_ym", "area_text", "job_type", "has_ebike", "start_text", "experience_text"
]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Error(Body):
    code: str
    message: str


class Consent(Body):
    accepted: StrictBool
    consent_version: str = Field(max_length=30)
    consent_at: AwareDatetime
    source_channel: str = Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,23}$")


class Session(Body):
    session_id: UUID


class Message(Body):
    text: str = Field(min_length=1, max_length=88)


class Progress(Body):
    done: int = Field(ge=0, le=7)
    total: Literal[7] = 7
    fields: list[Code]


class Reply(Body):
    reply: str
    quick_replies: list[str]
    progress: Progress
    actions: list[Action]


class Correction(Body):
    field: Code
    value: str = Field(min_length=1, max_length=24)


class Candidate(Body):
    id: UUID
    name_token: str | None = None
    phone_token: None = None
    birth_ym: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    area_text: str | None = None
    job_type: Literal["fulltime", "parttime", "undecided"] | None = None
    has_ebike: bool | None = None
    start_text: str | None = None
    experience_text: str | None = None
    health_cert: Literal["none", "holding", "processing", "unknown"] = "unknown"
    source_channel: str
    station_id: UUID | None = None
    status: Literal[
        "new", "collecting", "complete", "booked", "interviewed", "hired", "rejected", "handoff"
    ]
    consent_version: str
    consent_at: AwareDatetime
    retention_until: AwareDatetime
    created_at: AwareDatetime
    updated_at: AwareDatetime


class Slot(Body):
    station_id: UUID
    slot_start: AwareDatetime


class Booking(Slot):
    id: UUID
    candidate_id: UUID
    status: Literal["booked", "cancelled", "done", "no_show"]


class Station(Body):
    id: UUID
    name: str
    lat: float
    lng: float
    open_quota: int
    distance_km: float
    address: str
    virtual_line: str
    slots: list[AwareDatetime]
    directions: list[str]


class Citation(Body):
    title: str
    version: str
    article: str
    answer: str
    disclaimer: str


class Bubble(Body):
    side: Literal["rider", "agent"]
    text: str
    policy: Citation | None = None


class View(Session):
    version: int
    candidate: Candidate
    progress: Progress
    display: dict[Code, str]
    history: list[Bubble]
    booking: Booking | None
    mode: Literal["collect", "ready", "booked", "handoff", "minor"]
    question: str
    quick_replies: list[str]
    actions: list[Action]
    choices: dict[Code, list[str]]


class Copy(Body):
    candidate: Candidate
    display: dict[Code, str]
    booking: Booking | None
    consent_purpose: str
    completed_fields: list[Code]
    exported_at: AwareDatetime


class Fault(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.code = code
        self.message = message
        super().__init__(code)
