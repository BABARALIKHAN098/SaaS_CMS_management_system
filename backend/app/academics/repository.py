from uuid import UUID

from sqlalchemy.orm import Session

from app.academics.models import Course, CourseOffering, Enrollment, Program, Student, Term
from app.core.repository import BaseRepository


class ProgramRepository(BaseRepository[Program]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Program)


class TermRepository(BaseRepository[Term]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Term)


class CourseRepository(BaseRepository[Course]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Course)


class CourseOfferingRepository(BaseRepository[CourseOffering]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, CourseOffering)


class EnrollmentRepository(BaseRepository[Enrollment]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Enrollment)


class StudentRepository(BaseRepository[Student]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, Student)
