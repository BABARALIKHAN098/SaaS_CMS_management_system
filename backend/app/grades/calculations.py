from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class CourseGrade:
    points: Decimal
    credits: int
    failed: bool = False


def calculate_gpa(grades: Iterable[CourseGrade], *, include_failed: bool = True) -> Decimal | None:
    """Return a credit-weighted GPA rounded for display."""
    points = Decimal(0)
    credits = 0
    for grade in grades:
        if not include_failed and grade.failed:
            continue
        points += grade.points * grade.credits
        credits += grade.credits

    if not credits:
        return None
    return (points / credits).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_course(exams, marks, scale):
    """An explicit absence keeps its weight and contributes zero."""
    if sum(e.weight for e in exams) != 100 or any(marks.get(e.id) is None for e in exams):
        return None
    total = sum(
        (marks[e.id].marks_obtained or Decimal(0)) * e.weight / e.total_marks for e in exams
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    band = next((b for b in scale if total >= b.minimum_percentage), None)
    if not band:
        return None
    return dict(
        total=total,
        letter_grade=band.letter_grade,
        grade_points=band.grade_points,
        failed=band.failed,
    )
