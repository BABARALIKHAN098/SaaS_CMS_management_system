from datetime import time
from uuid import UUID

from pydantic import BaseModel

from app.faculty.roll_schemas import ClassItem


class FacultyProfileResponse(BaseModel):
    full_name: str
    employee_number: str
    email: str
    department_name: str
    designation: str


class Offering(BaseModel):
    offering_id: UUID
    code: str
    title: str
    section: str
    credit_hours: int
    room: str | None
    term_name: str
    enrolled_count: int


class Slot(BaseModel):
    offering_id: UUID
    start_time: time
    end_time: time
    room: str | None


class Weekly(Slot):
    weekday: int


class Today(Slot):
    code: str
    section: str
    title: str


class Detail(Offering):
    timetable: list[Weekly]


class FacultyDashboard(BaseModel):
    term_name: str | None = None
    offering_count: int = 0
    enrolled_count: int = 0
    classes: list[Today] = []
    awaiting: list[ClassItem] = []


class StudentRow(BaseModel):
    registration_number: str
    full_name: str
    program_name: str
    enrollment_status: str


class Roster(BaseModel):
    items: list[StudentRow]
    page: int
    page_size: int
    total: int
