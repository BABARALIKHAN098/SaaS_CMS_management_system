from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.academics.models import Enrollment, Student
from app.core.repository import BaseRepository
from app.events.models import Announcement, CampusEvent, Notification


class EventRepository(BaseRepository[CampusEvent]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, CampusEvent)

    def published_events(self, now: datetime, past: bool, offset: int, limit: int):
        window = CampusEvent.ends_at <= now if past else CampusEvent.ends_at > now
        order = CampusEvent.starts_at.desc() if past else CampusEvent.starts_at.asc()
        return list(
            self.session.scalars(
                select(CampusEvent)
                .where(
                    CampusEvent.tenant_id == self.tenant_id,
                    CampusEvent.status == "published",
                    window,
                )
                .order_by(order, CampusEvent.id)
                .offset(offset)
                .limit(limit)
            )
        )

    def published_event(self, event_id: UUID):
        item = self.get_by_id(event_id)
        return item if item and item.status == "published" else None


class NoticeRepository(BaseRepository[Announcement]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Announcement)

    def announcements(self, student_id: UUID, now: datetime, offset: int, limit: int):
        program = (
            select(Student.program_id)
            .where(
                Student.tenant_id == self.tenant_id,
                Student.id == student_id,
            )
            .scalar_subquery()
        )
        enrolled = (
            select(Enrollment.id)
            .where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.course_offering_id == Announcement.course_offering_id,
                Enrollment.status == "enrolled",
            )
            .exists()
        )
        return list(
            self.session.scalars(
                select(Announcement)
                .where(
                    Announcement.tenant_id == self.tenant_id,
                    Announcement.published_at <= now,
                    or_(Announcement.expires_at.is_(None), Announcement.expires_at > now),
                    or_(
                        Announcement.program_id.is_(None)
                        & Announcement.course_offering_id.is_(None),
                        Announcement.program_id == program,
                        enrolled,
                    ),
                )
                .order_by(
                    Announcement.pinned.desc(), Announcement.published_at.desc(), Announcement.id
                )
                .offset(offset)
                .limit(limit)
            )
        )


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Notification)

    def _scope(self, student_id: UUID):
        return (Notification.tenant_id == self.tenant_id, Notification.student_id == student_id)

    def inbox(self, student_id: UUID, offset: int, limit: int):
        items = list(
            self.session.scalars(
                select(Notification)
                .where(*self._scope(student_id))
                .order_by(Notification.created_at.desc(), Notification.id)
                .offset(offset)
                .limit(limit)
            )
        )
        unread = self.session.scalar(
            select(func.count())
            .select_from(Notification)
            .where(*self._scope(student_id), Notification.read_at.is_(None))
        )
        return items, unread

    def mark_read(self, student_id: UUID, notification_id: UUID, now: datetime):
        return self.session.scalar(
            update(Notification)
            .where(*self._scope(student_id), Notification.id == notification_id)
            .values(read_at=func.coalesce(Notification.read_at, now))
            .returning(Notification)
        )
