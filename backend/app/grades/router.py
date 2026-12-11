from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import CurrentContext
from app.grades.calculations import CourseGrade, calculate_gpa
from app.grades.repository import GradeRepository
from app.grades.schemas import (
    AssessmentGrade,
    ClassmateComparison,
    GradeDetail,
    GradeItem,
    GradeList,
    Results,
    SemesterGpa,
    TermGpa,
)
from app.timetable.repository import TimetableRepository
from app.timetable.router import tenant_today

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]


def grade_item(enrollment, course, result) -> GradeItem:
    return GradeItem(
        enrollment_id=enrollment.id,
        course_code=course.code,
        course_title=course.title,
        total=result.total if result else None,
        letter_grade=result.letter_grade if result else None,
        grade_points=result.grade_points if result else None,
    )


@router.get("/me/grades")
def list_grades(context: StudentContext, db: Database) -> GradeList:
    repository = GradeRepository(db, context.tenant_id)
    return GradeList(
        items=[
            grade_item(enrollment, course, result)
            for enrollment, course, _, result in repository.current_courses(context.student_id)
        ]
    )


@router.get("/me/grades/{enrollment_id}")
def get_grade(enrollment_id: UUID, context: StudentContext, db: Database) -> GradeDetail:
    repository = GradeRepository(db, context.tenant_id)
    row = repository.detail(context.student_id, enrollment_id)
    if row is None:
        raise HTTPException(status_code=404, detail="not_found")
    enrollment, course, _, result = row
    return GradeDetail(
        **grade_item(enrollment, course, result).model_dump(),
        assessments=[
            AssessmentGrade(
                name=assessment.name,
                category=assessment.category,
                marks_obtained=mark.marks_obtained,
                total_marks=assessment.total_marks,
                weight=assessment.weight,
            )
            for assessment, mark in repository.assessments(enrollment)
        ],
    )


@router.get("/me/results")
def get_results(context: StudentContext, db: Database) -> Results:
    repository = GradeRepository(db, context.tenant_id)
    timezone = TimetableRepository(db, context.tenant_id).tenant_timezone()
    today = tenant_today(timezone)
    rows = repository.historical_courses(context.student_id, today)

    term_grades: dict[UUID, list[CourseGrade]] = defaultdict(list)
    semester_grades: dict[int, list[CourseGrade]] = defaultdict(list)
    term_names: dict[UUID, str] = {}
    grades: list[CourseGrade] = []
    for _, course, term, result in rows:
        term_names[term.id] = term.name
        if result is None:
            continue
        grade = CourseGrade(result.grade_points, course.credit_hours, result.failed)
        grades.append(grade)
        term_grades[term.id].append(grade)
        semester_grades[result.semester_number].append(grade)

    comparison = None
    if term_names:
        aggregates = repository.compare_classmates(
            context.student_id, next(iter(term_names)), today
        )
        if aggregates is not None:
            highest, student, ahead, behind = aggregates
            comparison = ClassmateComparison(
                highest_cgpa=Decimal(highest).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                student_cgpa=Decimal(student).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                ahead=ahead,
                behind=behind,
            )
    return Results(
        terms=[
            TermGpa(term_id=term_id, name=name, gpa=calculate_gpa(term_grades[term_id]))
            for term_id, name in term_names.items()
        ],
        semesters=[
            SemesterGpa(semester_number=number, gpa=calculate_gpa(items))
            for number, items in sorted(semester_grades.items())
        ],
        cgpa_including_failed=calculate_gpa(grades),
        cgpa_excluding_failed=calculate_gpa(grades, include_failed=False),
        comparison=comparison,
    )
