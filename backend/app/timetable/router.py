from datetime import UTC, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.schemas import ErrorResponse
from app.core.security import CurrentContext
from app.timetable.repository import TimetableRepository
from app.timetable.schemas import (
    ExamItem,
    ExamList,
    MakeupClassItem,
    MakeupClassPage,
    TimetableDay,
    TimetableDayItem,
    TimetableWeek,
    WeekTimetableItem,
)

router = APIRouter()
STUDENT_CONTEXT = Annotated[CurrentContext, Depends(require_role("student"))]
ERROR_RESPONSES = {
    401: {"model": ErrorResponse, "description": "Authentication required"},
    403: {"model": ErrorResponse, "description": "Student role required"},
    422: {"model": ErrorResponse, "description": "Invalid request"},
}


def tenant_today(timezone_name: str):
    return datetime.now(UTC).astimezone(ZoneInfo(timezone_name)).date()


@router.get(
    "/me/timetable/week",
    response_model=TimetableWeek,
    summary="Get the signed-in student's weekly timetable",
    responses=ERROR_RESPONSES,
)
def get_week(context: STUDENT_CONTEXT, db: Session = Depends(get_db)) -> TimetableWeek:
    repository = TimetableRepository(db, context.tenant_id)
    timezone_name = repository.tenant_timezone()
    term = repository.current_term()
    if term is None:
        return TimetableWeek(timezone=timezone_name, items=[])
    rows = repository.weekly_sessions(context.student_id, term.id)
    return TimetableWeek(
        timezone=timezone_name,
        items=[
            WeekTimetableItem(
                course_code=course.code,
                course_title=course.title,
                instructor_name=offering.instructor_name,
                weekday=session.weekday,
                start_time=session.start_time,
                end_time=session.end_time,
                room=session.room,
                course_offering_id=offering.id,
            )
            for session, course, offering in rows
        ],
    )


@router.get(
    "/me/timetable/day",
    response_model=TimetableDay,
    summary="Get the signed-in student's day timetable",
    responses=ERROR_RESPONSES,
)
def get_day(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    date: str | None = Query(default=None),
) -> TimetableDay:
    repository = TimetableRepository(db, context.tenant_id)
    timezone_name = repository.tenant_timezone()
    selected_date = tenant_today(timezone_name)
    if date is not None:
        from datetime import date as date_type

        try:
            selected_date = date_type.fromisoformat(date)
        except ValueError:
            from fastapi import HTTPException

            raise HTTPException(status_code=422, detail="invalid_request")
    term = repository.current_term()
    if term is None:
        return TimetableDay(timezone=timezone_name, date=selected_date, items=[])
    regular, makeup = repository.regular_and_makeup(
        context.student_id, term.id, selected_date.weekday(), selected_date
    )
    items = [
        TimetableDayItem(
            course_code=course.code,
            course_title=course.title,
            instructor_name=offering.instructor_name,
            weekday=session.weekday,
            start_time=session.start_time,
            end_time=session.end_time,
            room=session.room,
            course_offering_id=offering.id,
            type="regular",
            status=None,
        )
        for session, course, offering in regular
    ]
    items.extend(
        TimetableDayItem(
            course_code=course.code,
            course_title=course.title,
            instructor_name=offering.instructor_name,
            weekday=selected_date.weekday(),
            start_time=makeup_class.start_time,
            end_time=makeup_class.end_time,
            room=makeup_class.room,
            course_offering_id=offering.id,
            type="makeup",
            status=makeup_class.status,
        )
        for makeup_class, course, offering in makeup
    )
    items.sort(key=lambda item: item.start_time)
    return TimetableDay(timezone=timezone_name, date=selected_date, items=items)


@router.get(
    "/me/timetable/makeup",
    response_model=MakeupClassPage,
    summary="List upcoming makeup classes",
    responses=ERROR_RESPONSES,
)
def list_makeup(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> MakeupClassPage:
    repository = TimetableRepository(db, context.tenant_id)
    timezone_name = repository.tenant_timezone()
    term = repository.current_term()
    today = tenant_today(timezone_name)
    if term is None:
        return MakeupClassPage(
            timezone=timezone_name, items=[], page=page, page_size=page_size, total=0
        )
    total = repository.count_makeup(context.student_id, term.id, today)
    rows = repository.makeup(context.student_id, term.id, today, (page - 1) * page_size, page_size)
    return MakeupClassPage(
        timezone=timezone_name,
        page=page,
        page_size=page_size,
        total=total,
        items=[
            MakeupClassItem(
                course_code=course.code,
                course_title=course.title,
                instructor_name=offering.instructor_name,
                class_date=makeup_class.class_date,
                start_time=makeup_class.start_time,
                end_time=makeup_class.end_time,
                room=makeup_class.room,
                reason=makeup_class.reason,
            )
            for makeup_class, course, offering in rows
        ],
    )


@router.get(
    "/me/exams",
    response_model=ExamList,
    summary="List the signed-in student's exam datesheet",
    responses=ERROR_RESPONSES,
)
def list_exams(
    context: STUDENT_CONTEXT,
    db: Session = Depends(get_db),
    exam_type: Literal["mid_term", "final_term"] | None = None,
) -> ExamList:
    repository = TimetableRepository(db, context.tenant_id)
    timezone_name = repository.tenant_timezone()
    term = repository.current_term()
    if term is None:
        return ExamList(timezone=timezone_name, items=[])
    rows = repository.exams(context.student_id, term.id, exam_type)
    return ExamList(
        timezone=timezone_name,
        items=[
            ExamItem(
                course_code=course.code,
                course_title=course.title,
                exam_type=exam.exam_type,
                exam_date=exam.exam_date,
                start_time=exam.start_time,
                end_time=exam.end_time,
                room=exam.room,
            )
            for exam, course in rows
        ],
    )
