from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.attendance.schemas import AttendanceStatus


class ClassItem(BaseModel):
    session_key: str
    offering_id: UUID
    class_date: date
    code: str
    title: str
    section: str
    start_time: time
    end_time: time
    room: str | None
    kind: Literal["regular", "makeup"]
    status: Literal[
        "not_started", "open", "submitted", "locked", "auto_absent", "cancelled", "holiday"
    ]
    can_edit: bool
    deadline: datetime | None


class Classes(BaseModel):
    day: date
    timezone: str
    items: list[ClassItem]


class RollStudent(BaseModel):
    enrollment_id: UUID
    registration_number: str
    full_name: str
    status: AttendanceStatus | None
    remark: str | None


class RollCall(BaseModel):
    meeting: ClassItem
    version: int
    server_time: datetime
    remaining_seconds: int
    students: list[RollStudent]


class Mark(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enrollment_id: UUID
    status: AttendanceStatus
    remark: str | None = Field(default=None, max_length=500)


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(default=0, ge=0)
    records: list[Mark]


class StudentTotals(BaseModel):
    registration_number: str
    full_name: str
    present: int
    absent: int
    late: int
    leave: int
    percent: float | None
    at_risk: bool


class CourseAttendance(BaseModel):
    sessions_held: int
    average: float | None
    at_risk_count: int
    minimum_percent: int
    items: list[StudentTotals]
    total: int
    page: int
    page_size: int
