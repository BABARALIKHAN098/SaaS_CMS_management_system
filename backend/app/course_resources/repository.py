from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from app.academics.models import Enrollment
from app.core.repository import BaseRepository
from app.course_resources.models import CourseMaterial, CourseSyllabus, OnlineSession


class CourseResourcesRepository(BaseRepository[Enrollment]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Enrollment)

    def enrolled_offering(self, student_id: UUID, enrollment_id: UUID):
        return self.session.scalar(
            select(Enrollment.course_offering_id).where(
                Enrollment.tenant_id == self.tenant_id,
                Enrollment.student_id == student_id,
                Enrollment.id == enrollment_id,
                Enrollment.status == "enrolled",
            )
        )

    def syllabus(self, offering_id: UUID):
        return self.session.scalar(
            select(CourseSyllabus).where(
                CourseSyllabus.tenant_id == self.tenant_id,
                CourseSyllabus.course_offering_id == offering_id,
            )
        )

    def materials(self, offering_id: UUID):
        return list(
            self.session.scalars(
                select(CourseMaterial)
                .options(defer(CourseMaterial.file_content, raiseload=True))
                .where(
                    CourseMaterial.tenant_id == self.tenant_id,
                    CourseMaterial.course_offering_id == offering_id,
                )
                .order_by(CourseMaterial.title, CourseMaterial.id)
            )
        )

    def file(self, offering_id: UUID, item_id: UUID):
        return self.session.scalar(
            select(CourseMaterial).where(
                CourseMaterial.tenant_id == self.tenant_id,
                CourseMaterial.course_offering_id == offering_id,
                CourseMaterial.id == item_id,
                CourseMaterial.kind == "pdf",
            )
        )

    def sessions(self, offering_id: UUID):
        return list(
            self.session.scalars(
                select(OnlineSession)
                .where(
                    OnlineSession.tenant_id == self.tenant_id,
                    OnlineSession.course_offering_id == offering_id,
                )
                .order_by(OnlineSession.starts_at, OnlineSession.id)
            )
        )
