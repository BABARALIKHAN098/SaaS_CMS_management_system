from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_serializer

EnrollmentStatus = Literal["enrolled", "completed", "dropped"]


class EnrollmentListItem(BaseModel):
    id: UUID
    status: EnrollmentStatus
    course_code: str
    course_title: str
    credit_hours: int
    section: str
    instructor_name: str
    room: str | None
    term_name: str


class EnrollmentDetail(EnrollmentListItem):
    enrolled_at: datetime
    description: str | None
    schedule_note: str | None

    @field_serializer("enrolled_at")
    def serialize_enrolled_at(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class EnrollmentPage(BaseModel):
    items: list[EnrollmentListItem]
    page: int
    page_size: int
    total: int


class PublicTheme(BaseModel):
    name: str
    logo_url: str | None
    primary_color: str
    login_background_url: str | None


class AtRiskCourse(BaseModel):
    enrollment_id: UUID
    course_code: str
    title: str
    percent: float


class Dashboard(BaseModel):
    full_name: str
    registration_number: str
    current_term_name: str | None
    enrolled_courses: int
    overall_attendance_percent: float | None
    at_risk_courses: list[AtRiskCourse]


class PaginatedQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
