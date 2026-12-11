from decimal import Decimal

from test_student_endpoints import build_student_portal, headers

from app.grades.models import Assessment, AssessmentResult, CourseResult


def test_only_published_results_appear_in_grade_detail(db_session):
    fixture = build_student_portal(db_session)
    enrollment = fixture["enrollments"]["a1-enrolled"]
    assessment = Assessment(
        tenant_id=enrollment.tenant_id,
        course_offering_id=enrollment.course_offering_id,
        name="Exam",
        category="Midterm",
        total_marks=Decimal(50),
        weight=Decimal(40),
    )
    db_session.add(assessment)
    db_session.flush()
    mark = AssessmentResult(
        tenant_id=enrollment.tenant_id,
        enrollment_id=enrollment.id,
        course_offering_id=enrollment.course_offering_id,
        assessment_id=assessment.id,
        marks_obtained=Decimal(43),
        published=False,
    )
    result = CourseResult(
        tenant_id=enrollment.tenant_id,
        enrollment_id=enrollment.id,
        total=Decimal(86),
        letter_grade="A",
        grade_points=Decimal(4),
        semester_number=1,
        failed=False,
        published=False,
    )
    db_session.add_all([mark, result])
    db_session.commit()

    path = f"/api/v1/me/grades/{enrollment.id}"
    auth = headers(fixture["token_a"])
    response = fixture["client"].get(path, headers=auth)
    assert response.status_code == 200
    assert response.json()["total"] is None
    assert response.json()["assessments"] == []

    mark.published = True
    result.published = True
    db_session.commit()
    response = fixture["client"].get(path, headers=auth)
    assert response.status_code == 200
    assert Decimal(response.json()["total"]) == Decimal(86)
    assert Decimal(response.json()["assessments"][0]["marks_obtained"]) == Decimal(43)
