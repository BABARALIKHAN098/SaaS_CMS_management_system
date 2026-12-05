from datetime import date, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

MakeupStatus = Literal["scheduled", "held", "cancelled"]
ExamType = Literal["mid_term", "final_term"]


class WeekTimetableItem(BaseModel):
    course_code: str
    course_title: str
    instructor_name: str
    weekday: int
    start_time: time
    end_time: time
    room: str | None
    course_offering_id: UUID


class TimetableWeek(BaseModel):
    timezone: str
    items: list[WeekTimetableItem]


class TimetableDayItem(WeekTimetableItem):
    type: Literal["regular", "makeup"]
    status: MakeupStatus | None = None


class TimetableDay(BaseModel):
    timezone: str
    date: date
    items: list[TimetableDayItem]


class MakeupClassItem(BaseModel):
    course_code: str
    course_title: str
    instructor_name: str
    class_date: date
    start_time: time
    end_time: time
    room: str | None
    reason: str | None


class MakeupClassPage(BaseModel):
    timezone: str
    items: list[MakeupClassItem]
    page: int
    page_size: int
    total: int


class ExamItem(BaseModel):
    course_code: str
    course_title: str
    exam_type: ExamType
    exam_date: date
    start_time: time
    end_time: time
    room: str | None


class ExamList(BaseModel):
    timezone: str
    items: list[ExamItem]
