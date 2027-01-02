from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class AssignmentItem(BaseModel):
    id: UUID
    course_code: str
    course_title: str
    title: str
    description: str | None
    assignment_type: Literal["assignment", "quiz", "project"]
    total_marks: int | Decimal
    marks_obtained: Decimal | None = None
    feedback: str | None = None
    starts_at: datetime
    deadline_at: datetime
    timezone: str
    days_left: int | None
    availability: str
    brief_available: bool
    status: Literal["pending", "submitted", "graded", "expired"]
    submission_file_name: str | None
    submission_open: bool
    can_delete_submission: bool


class AssignmentList(BaseModel):
    items: list[AssignmentItem]
    page: int
    page_size: int
    total: int


class SubmissionReceipt(BaseModel):
    status: str
    file_name: str
    file_size: int
    submitted_at: datetime
