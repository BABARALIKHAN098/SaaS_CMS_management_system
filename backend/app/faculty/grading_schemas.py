from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Mark = Annotated[Decimal, Field(ge=0, max_digits=9, decimal_places=2)]
Title = Annotated[str, Field(min_length=1, max_length=200)]
Kind = Literal["assignment", "quiz", "project"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Draft(Input):
    title: Title
    assignment_type: Kind
    description: str | None = None
    starts_at: AwareDatetime
    deadline_at: AwareDatetime
    total_marks: Mark = Field(gt=0)
    assessment_id: UUID | None = None


class Changes(Input):
    title: Title | None = None
    assignment_type: Kind | None = None
    description: str | None = None
    starts_at: AwareDatetime | None = None
    deadline_at: AwareDatetime | None = None
    total_marks: Mark | None = None
    assessment_id: UUID | None = None
    version: AwareDatetime | None = None


class Correction(Input):
    reason: str | None = Field(None, min_length=1, max_length=500)


class Grade(Correction):
    marks: Mark
    feedback: str | None = Field(None, max_length=2000)
    version: AwareDatetime | None = None


class GradeRow(Grade):
    submission_id: UUID


class Grades(Input):
    rows: list[GradeRow] = Field(min_length=1)


class Publication(Input):
    allow_partial: bool = False


class Exam(Input):
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    total_marks: Mark = Field(gt=0)
    weight: Mark = Field(le=100)


class ResultRow(Input):
    enrollment_id: UUID
    marks: Mark | None = None
    absent: bool = False
    version: AwareDatetime | None = None


class MarksInput(Correction):
    rows: list[ResultRow] = Field(min_length=1)


class WorkDetail(BaseModel):
    id: UUID
    offering_id: UUID
    title: str
    description: str | None
    assignment_type: Kind
    starts_at: AwareDatetime
    deadline_at: AwareDatetime
    total_marks: str
    status: Literal["draft", "published", "closed"]
    assessment_id: UUID | None
    version: AwareDatetime
    brief_available: bool


class WorkView(WorkDetail):
    read_only: bool


class WorkSummary(WorkDetail):
    course: str
    total_enrolled: int
    submitted: int
    graded: int
    not_submitted: int


class WorkPage(BaseModel):
    items: list[WorkSummary]
    total: int
    page: int
    read_only: bool


class ExamDetail(BaseModel):
    id: UUID
    offering_id: UUID
    name: str
    category: str
    total_marks: str
    weight: str
    published: bool


class ExamSummary(ExamDetail):
    entered: int


class FacultyAssessments(BaseModel):
    items: list[ExamSummary]
    read_only: bool


class RosterEntry(BaseModel):
    enrollment_id: UUID
    registration_number: str
    name: str


class Award(RosterEntry):
    marks: str | None
    published: bool
    version: AwareDatetime | None


class AssessmentEntry(Award):
    absent: bool
    can_mark_absent: bool


class WorkEntry(Award):
    submission_id: UUID | None
    status: Literal["not_submitted", "submitted", "graded"]
    submitted_at: AwareDatetime | None
    feedback: str | None


class SubmissionList(BaseModel):
    items: list[WorkEntry]
    assignment: WorkDetail
    read_only: bool
    review_open: bool


class MarksGrid(BaseModel):
    items: list[AssessmentEntry]
    assessment: ExamDetail
    assignment_id: UUID | None
    read_only: bool


class PreviewRow(RosterEntry):
    total: Decimal | None = None
    letter_grade: str | None = None
    grade_points: Decimal | None = None
    failed: bool | None = None


class CoursePreview(BaseModel):
    items: list[PreviewRow]


class PublicationState(BaseModel):
    published: bool


class Deleted(BaseModel):
    deleted: bool


class SaveCount(BaseModel):
    saved: int
