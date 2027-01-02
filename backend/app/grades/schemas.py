from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class GradeItem(BaseModel):
    enrollment_id: UUID
    course_code: str
    course_title: str
    total: Decimal | None
    letter_grade: str | None
    grade_points: Decimal | None


class GradeList(BaseModel):
    items: list[GradeItem]


class AssessmentGrade(BaseModel):
    name: str
    category: str
    marks_obtained: Decimal | None
    total_marks: Decimal
    weight: Decimal


class GradeDetail(GradeItem):
    assessments: list[AssessmentGrade]


class TermGpa(BaseModel):
    term_id: UUID
    name: str
    gpa: Decimal | None


class SemesterGpa(BaseModel):
    semester_number: int
    gpa: Decimal | None


class ClassmateComparison(BaseModel):
    highest_cgpa: Decimal
    student_cgpa: Decimal
    ahead: int
    behind: int


class Results(BaseModel):
    terms: list[TermGpa]
    semesters: list[SemesterGpa]
    cgpa_including_failed: Decimal | None
    cgpa_excluding_failed: Decimal | None
    comparison: ClassmateComparison | None
