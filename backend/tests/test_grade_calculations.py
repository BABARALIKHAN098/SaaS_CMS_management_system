from decimal import Decimal

from app.grades.calculations import CourseGrade, calculate_gpa


def test_gpa_is_weighted_and_rounds_half_up():
    grades = [CourseGrade(Decimal("4"), 3), CourseGrade(Decimal("2.25"), 1)]
    assert calculate_gpa(grades) == Decimal("3.56")
    assert calculate_gpa([CourseGrade(Decimal("3.125"), 3)]) == Decimal("3.13")


def test_gpa_excludes_failed_credits_when_requested():
    grades = [CourseGrade(Decimal("4"), 3), CourseGrade(Decimal("0"), 1, failed=True)]
    assert calculate_gpa(grades) == Decimal("3.00")
    assert calculate_gpa(grades, include_failed=False) == Decimal("4.00")
    assert calculate_gpa(grades[1:], include_failed=False) is None
    assert calculate_gpa([]) is None
