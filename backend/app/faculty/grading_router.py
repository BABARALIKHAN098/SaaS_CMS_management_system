from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, UploadFile
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.assignments.models import Assignment, Submission
from app.assignments.pdf import InvalidPDF, validate_pdf
from app.core.files import pdf_attachment
from app.core.schemas import ErrorResponse
from app.faculty.grading_repository import GradingRepository, require, utc
from app.grades.models import Assessment, AssessmentResult

router = APIRouter(
    prefix="/faculty",
    tags=["Faculty grading"],
    responses={n: {"model": ErrorResponse} for n in (401, 403, 404, 409, 413, 422)},
)


def grading_transaction(repo: Annotated[GradingRepository, Depends()]):
    try:
        yield repo
    except Exception:
        if repo.write:
            repo.session.rollback()
        raise


Repo = Annotated[GradingRepository, Depends(grading_transaction)]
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


def check_version(obj, version):
    require(not version or utc(obj.updated_at) == version, "stale_version", 409)


def detail(a, brief=None):
    return dict(
        id=a.id,
        offering_id=a.course_offering_id,
        title=a.title,
        description=a.description,
        assignment_type=a.assignment_type,
        starts_at=utc(a.starts_at),
        deadline_at=utc(a.deadline_at),
        total_marks=str(a.total_marks),
        status=a.status,
        assessment_id=a.assessment_id,
        version=utc(a.updated_at),
        brief_available=brief if brief is not None else bool(a.brief_content),
    )


@router.get("/assignments")
def list_assignments(
    repo: Repo,
    offering_id: UUID | None = None,
    status: Literal["draft", "published", "closed"] | None = None,
    search: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    total, rows = repo.listing(offering_id, status, search, page, page_size)
    return dict(
        items=[
            dict(
                **detail(a, brief),
                course=code,
                total_enrolled=n,
                submitted=s,
                graded=g,
                not_submitted=n - s,
            )
            for a, code, n, s, g, brief in rows
        ],
        total=total,
        page=page,
        read_only=repo.readonly,
    )


def validate_assignment(repo, a):
    require(utc(a.deadline_at) > utc(a.starts_at) and a.total_marks > 0, "invalid_range", 422)
    if a.assessment_id:
        exam = repo.target(Assessment, a.assessment_id)
        require(exam.course_offering_id == a.course_offering_id)
        linked = repo.linked(exam)
        require(
            (not linked or linked.id == a.id)
            and exam.total_marks == a.total_marks
            and not repo.results(exam),
            "assessment_incompatible",
            409,
        )


def save_assignment(repo, a, action):
    repo.session.flush()
    repo.audit(action, a)
    response = detail(a)
    repo.session.commit()
    return response


@router.post("/courses/{offering_id}/assignments", status_code=201)
def create_assignment(offering_id: UUID, data: Draft, repo: Repo):
    repo.course(offering_id)
    a = Assignment(
        **data.model_dump(),
        tenant_id=repo.tenant_id,
        created_by_faculty_id=repo.actor,
        course_offering_id=offering_id,
        availability="Available to enrolled students",
        status="draft",
    )
    validate_assignment(repo, a)
    repo.session.add(a)
    return save_assignment(repo, a, "assignment_created")


@router.get("/assignments/{id}")
def read_assignment(id: UUID, repo: Repo):
    return dict(**detail(repo.target(Assignment, id)), read_only=repo.readonly)


@router.patch("/assignments/{id}")
def edit_assignment(id: UUID, data: Changes, repo: Repo):
    a = repo.target(Assignment, id)
    check_version(a, data.version)
    changes = data.model_dump(exclude_unset=True, exclude={"version"})
    require(
        a.status == "draft"
        or (a.status == "published" and changes.keys() <= {"deadline_at", "description"}),
        "assignment_locked",
        409,
    )
    if a.status == "published" and "deadline_at" in changes:
        require(
            data.deadline_at
            and data.deadline_at > utc(a.deadline_at)
            and data.deadline_at > repo.clock()
            and not any(s.status == "graded" for s in repo.submissions(a).values()),
            "deadline_locked",
            409,
        )
    for key, value in changes.items():
        require(value is not None or key in ("description", "assessment_id"), "invalid_value", 422)
        setattr(a, key, value)
    if a.status == "draft":
        validate_assignment(repo, a)
    a.updated_at = repo.clock()
    return save_assignment(repo, a, "assignment_updated")


@router.post("/assignments/{id}/publish")
def publish_assignment(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    require(a.status == "draft", "assignment_locked", 409)
    validate_assignment(repo, a)
    a.status = "published"
    a.published_at = repo.clock()
    return save_assignment(repo, a, "assignment_published")


@router.post("/assignments/{id}/close")
def close_assignment(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    require(
        a.status == "published" and repo.clock() >= utc(a.deadline_at), "assignment_locked", 409
    )
    a.status = "closed"
    return save_assignment(repo, a, "assignment_closed")


@router.delete("/assignments/{id}")
def delete_assignment(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    require(a.status == "draft" and not repo.submissions(a), "assignment_locked", 409)
    repo.audit("assignment_deleted", a)
    repo.session.delete(a)
    repo.session.commit()
    return {"deleted": True}


@router.get("/assignments/{id}/brief")
def download_brief(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    require(a.brief_content)
    return pdf_attachment(a.brief_content, "brief.pdf")


@router.put("/assignments/{id}/brief")
def upload_brief(id: UUID, file: UploadFile, repo: Repo):
    a = repo.target(Assignment, id)
    require(a.status == "draft", "assignment_locked", 409)
    limit = repo.limit()
    content = file.file.read(limit + 1)
    require(len(content) <= limit, "file_too_large", 413)
    try:
        validate_pdf(content)
    except InvalidPDF:
        require(False, "invalid_pdf", 422)
    a.brief_content = content
    a.brief_file_name = "brief.pdf"
    return save_assignment(repo, a, "brief_uploaded")


@router.delete("/assignments/{id}/brief")
def delete_brief(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    require(a.status == "draft", "assignment_locked", 409)
    a.brief_content = a.brief_file_name = None
    return save_assignment(repo, a, "brief_removed")


@router.get("/assignments/{id}/submissions")
def submissions(id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    roster = repo.roster(a.course_offering_id)
    by_student = {s.enrollment_id: s for s in repo.submissions(a).values()}
    items = []
    for eid, student in roster.items():
        s = by_student.get(eid)
        items.append(
            dict(
                **student,
                submission_id=s.id if s else None,
                status=s.status if s else "not_submitted",
                submitted_at=utc(s.created_at) if s else None,
                marks=str(s.marks_obtained) if s and s.marks_obtained is not None else None,
                feedback=s.feedback if s else None,
                published=bool(s and s.grade_published),
                version=utc(s.updated_at) if s else None,
            )
        )
    return dict(
        items=items,
        assignment=detail(a),
        read_only=repo.readonly,
        review_open=repo.clock() >= utc(a.deadline_at),
    )


@router.get("/assignments/{id}/submissions/{submission_id}/file")
def download_submission(id: UUID, submission_id: UUID, repo: Repo):
    a = repo.target(Assignment, id)
    s = repo.session.scalar(
        repo.scoped(Submission).where(
            Submission.assignment_id == id, Submission.id == submission_id
        )
    )
    require(s and s.enrollment_id in repo.roster(a.course_offering_id))
    require(repo.clock() >= utc(a.deadline_at), "review_locked", 409)
    return pdf_attachment(s.file_content, "submission.pdf")


def save_grades(repo, a, rows):
    now = repo.clock()
    submissions = repo.submissions(a)
    roster = repo.roster(a.course_offering_id)
    require(len({r.submission_id for r in rows}) == len(rows), "duplicate_submission", 422)
    for row in rows:
        s = submissions.get(row.submission_id)
        require(s and s.enrollment_id in roster)
        check_version(s, row.version)
        require(a.status != "draft" and now >= utc(a.deadline_at), "grading_locked", 409)
        require(row.marks <= a.total_marks, "marks_out_of_range", 422)
        require(not s.grade_published or row.reason, "reason_required", 422)
    batch = (
        len(rows) > 1
        and not a.assessment_id
        and repo.session.get_bind().dialect.name == "postgresql"
    )
    for row in rows:
        s = submissions[row.submission_id]
        repo.audit(
            "grade_changed" if s.status == "graded" else "submission_graded",
            s,
            s.marks_obtained,
            row.marks,
            row.reason,
        )
        if batch:
            continue
        s.status = "graded"
        s.marks_obtained = row.marks
        s.feedback = row.feedback
        s.graded_at = s.updated_at = now
        s.graded_by_faculty_id = repo.actor
    if batch:
        repo.write_submission_batch(a, rows, now)
        for row in rows:
            repo.session.expire(submissions[row.submission_id])
    if a.assessment_id:
        sync_assignment(repo, a, submissions, roster)
    repo.session.commit()
    return {"saved": len(rows)}


@router.put("/assignments/{id}/submissions/{submission_id}/grade")
def grade_submission(id: UUID, submission_id: UUID, data: Grade, repo: Repo):
    return save_grades(
        repo,
        repo.target(Assignment, id),
        [GradeRow(**data.model_dump(), submission_id=submission_id)],
    )


@router.put("/assignments/{id}/grades")
def grade_submissions(id: UUID, data: Grades, repo: Repo):
    return save_grades(repo, repo.target(Assignment, id), data.rows)


def sync_assignment(repo, a, submissions, roster, publish=None):
    """Only this path copies linked grades. Non-submitters need an explicit absence."""
    exam = repo.target(Assessment, a.assessment_id)
    results = repo.results(exam)
    for s in submissions.values():
        if s.enrollment_id not in roster or s.marks_obtained is None:
            continue
        r = results.get(s.enrollment_id)
        if not r or r.marks_obtained != s.marks_obtained:
            results[s.enrollment_id] = record(
                repo, exam, r, s.enrollment_id, s.marks_obtained, None
            )
    if publish is not None:
        set_publication(repo, exam, results, roster, publish)
    elif exam.published:
        repo.preview(a.course_offering_id, save=True)


def release(repo, a, publish, partial=False):
    subs = repo.submissions(a)
    roster = repo.roster(a.course_offering_id)
    require(a.status != "draft" and repo.clock() >= utc(a.deadline_at), "grading_locked", 409)
    for s in subs.values():
        if s.enrollment_id not in roster:
            continue
        require(not publish or partial or s.status == "graded", "ungraded_submissions", 409)
        s.grade_published = publish and s.status == "graded"
    if a.assessment_id:
        sync_assignment(repo, a, subs, roster, publish)
    repo.audit("grades_published" if publish else "grades_unpublished", a)
    repo.session.commit()
    return {"published": publish}


@router.post("/assignments/{id}/grades/publish")
def publish_grades(id: UUID, repo: Repo, data: Publication | None = None):
    return release(repo, repo.target(Assignment, id), True, bool(data and data.allow_partial))


@router.post("/assignments/{id}/grades/unpublish")
def unpublish_grades(id: UUID, repo: Repo):
    return release(repo, repo.target(Assignment, id), False)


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


def assessment_info(exam):
    return dict(
        id=exam.id,
        name=exam.name,
        category=exam.category,
        total_marks=str(exam.total_marks),
        weight=str(exam.weight),
        published=exam.published,
        offering_id=exam.course_offering_id,
    )


@router.get("/courses/{offering_id}/assessments")
def list_assessments(offering_id: UUID, repo: Repo):
    from sqlalchemy import func

    from app.academics.models import Enrollment

    repo.course(offering_id)
    counts = dict(
        repo.session.execute(
            repo.scoped(AssessmentResult)
            .join(Enrollment, Enrollment.id == AssessmentResult.enrollment_id)
            .where(
                AssessmentResult.course_offering_id == offering_id,
                Enrollment.status == "enrolled",
                Enrollment.tenant_id == repo.tenant_id,
            )
            .with_only_columns(
                AssessmentResult.assessment_id, func.count(AssessmentResult.marks_obtained)
            )
            .group_by(AssessmentResult.assessment_id)
        ).all()
    )
    return dict(
        items=[
            dict(**assessment_info(e), entered=counts.get(e.id, 0)) for e in repo.exams(offering_id)
        ],
        read_only=repo.readonly,
    )


@router.post("/courses/{offering_id}/assessments", status_code=201)
def create_assessment(offering_id: UUID, data: Exam, repo: Repo):
    repo.course(offering_id)
    require(
        sum(e.weight for e in repo.exams(offering_id)) + data.weight <= 100, "weight_exceeded", 422
    )
    e = Assessment(**data.model_dump(), tenant_id=repo.tenant_id, course_offering_id=offering_id)
    repo.session.add(e)
    repo.session.flush()
    repo.audit("assessment_created", e)
    response = assessment_info(e)
    repo.session.commit()
    return response


@router.delete("/assessments/{id}")
def delete_assessment(id: UUID, repo: Repo):
    e = repo.target(Assessment, id)
    require(not repo.results(e) and not repo.linked(e), "assessment_in_use", 409)
    repo.audit("assessment_deleted", e)
    repo.session.delete(e)
    repo.session.commit()
    return {"deleted": True}


@router.get("/assessments/{id}/marks")
def marks_grid(id: UUID, repo: Repo):
    e = repo.target(Assessment, id)
    roster = repo.roster(e.course_offering_id)
    results = repo.results(e)
    linked = repo.linked(e)
    items = []
    for eid, student in roster.items():
        r = results.get(eid)
        items.append(
            dict(
                **student,
                marks=str(r.marks_obtained) if r and not r.absent else None,
                absent=bool(r and r.absent),
                published=bool(r and r.published),
                version=utc(r.updated_at) if r else None,
            )
        )
    return dict(
        items=items,
        assessment=assessment_info(e),
        assignment_id=linked.id if linked else None,
        read_only=repo.readonly,
    )


def record(repo, exam, r, eid, marks, reason):
    if not r:
        r = AssessmentResult(
            tenant_id=repo.tenant_id,
            enrollment_id=eid,
            assessment_id=exam.id,
            course_offering_id=exam.course_offering_id,
            published=exam.published,
        )
        repo.session.add(r)
    old = r.marks_obtained
    r.marks_obtained = marks
    r.absent = marks is None
    r.updated_at = repo.clock()
    from uuid import uuid4

    if not r.id:
        r.id = uuid4()
    repo.audit("marks_entered", r, old, marks, reason)
    return r


@router.put("/assessments/{id}/marks")
def enter_marks(id: UUID, data: MarksInput, repo: Repo):
    e = repo.target(Assessment, id)
    roster = repo.roster(e.course_offering_id)
    results = repo.results(e)
    linked = repo.linked(e)
    submitted = {s.enrollment_id for s in repo.submissions(linked).values()} if linked else set()
    require(
        len({r.enrollment_id for r in data.rows}) == len(data.rows), "duplicate_enrollment", 422
    )
    for row in data.rows:
        eid = row.enrollment_id
        require(eid in roster)
        r = results.get(eid)
        if r:
            check_version(r, row.version)
        require(not (e.published or (r and r.published)) or data.reason, "reason_required", 422)
        require(
            not linked
            or (row.absent and eid not in submitted and repo.clock() >= utc(linked.deadline_at)),
            "grade_through_assignment",
            409,
        )
        require(
            row.absent == (row.marks is None) and (row.absent or row.marks <= e.total_marks),
            "invalid_marks",
            422,
        )
    if len(data.rows) > 1 and repo.session.get_bind().dialect.name == "postgresql":
        repo.write_result_batch(e, data.rows, results, data.reason)
    else:
        for row in data.rows:
            record(
                repo, e, results.get(row.enrollment_id), row.enrollment_id, row.marks, data.reason
            )
    if e.published:
        repo.preview(e.course_offering_id, save=True)
    repo.session.commit()
    return {"saved": len(data.rows)}


@router.get("/assessments/{id}/preview")
def result_preview(id: UUID, repo: Repo):
    return {"items": repo.preview(repo.target(Assessment, id).course_offering_id)}


def set_publication(repo, e, results, roster, publish):
    require(not publish or (roster and roster.keys() <= results.keys()), "missing_marks", 409)
    e.published = publish
    for eid, r in results.items():
        r.published = publish and eid in roster
    repo.audit("grades_published" if publish else "grades_unpublished", e)
    repo.preview(e.course_offering_id, save=True)


def release_exam(repo, id, publish):
    e = repo.target(Assessment, id)
    linked = repo.linked(e)
    if linked:
        return release(repo, linked, publish)
    set_publication(repo, e, repo.results(e), repo.roster(e.course_offering_id), publish)
    repo.session.commit()
    return {"published": publish}


@router.post("/assessments/{id}/publish")
def publish_assessment(id: UUID, repo: Repo):
    return release_exam(repo, id, True)


@router.post("/assessments/{id}/unpublish")
def unpublish_assessment(id: UUID, repo: Repo):
    return release_exam(repo, id, False)
