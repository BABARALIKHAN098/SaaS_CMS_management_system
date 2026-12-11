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
