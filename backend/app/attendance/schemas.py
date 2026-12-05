from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

AttendanceStatus = Literal["present", "late", "absent", "leave"]


class AttendanceSummaryItem(BaseModel):
    enrollment_id: UUID
    course_offering_id: UUID
    course_code: str
    course_title: str
    total_classes: int
    present: int
    late: int
    absent: int
    leave: int
    percent: float | None
    at_risk: bool


class AttendanceSummaryPage(BaseModel):
    items: list[AttendanceSummaryItem]
    page: int
    page_size: int
    total: int
    minimum_percent: int


class AttendanceRecordItem(BaseModel):
    class_date: date
    status: AttendanceStatus
    remarks: str | None


class AttendanceRecordPage(BaseModel):
    items: list[AttendanceRecordItem]
    page: int
    page_size: int
    total: int
