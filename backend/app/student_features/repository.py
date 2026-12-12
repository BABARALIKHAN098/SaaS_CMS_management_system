from datetime import date
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.academics.models import Student
from app.core.repository import BaseRepository
from app.student_features.models import AcademicCalendarEvent


class CalendarRepository(BaseRepository[AcademicCalendarEvent]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, AcademicCalendarEvent)

    def events(self, start: date | None, end: date | None, offset: int, limit: int):
        filters = [AcademicCalendarEvent.tenant_id == self.tenant_id]
        if start is not None:
            filters.append(AcademicCalendarEvent.ends_on >= start)
        if end is not None:
            filters.append(AcademicCalendarEvent.starts_on <= end)
        return list(
            self.session.scalars(
                select(AcademicCalendarEvent)
                .where(*filters)
                .order_by(AcademicCalendarEvent.starts_on, AcademicCalendarEvent.id)
                .offset(offset)
                .limit(limit)
            )
        )


class PreferenceRepository(BaseRepository[Student]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Student)

    def get_color_mode(self, student_id: UUID):
        return self.session.scalar(
            select(Student.color_mode).where(
                Student.tenant_id == self.tenant_id,
                Student.id == student_id,
            )
        )

    def update_color_mode(self, student_id: UUID, color_mode: str):
        return self.session.scalar(
            update(Student)
            .where(
                Student.tenant_id == self.tenant_id,
                Student.id == student_id,
            )
            .values(color_mode=color_mode)
            .returning(Student.color_mode)
        )
