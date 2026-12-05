from uuid import UUID

from sqlalchemy.orm import Session

from app.attendance.models import AttendanceRecord
from app.core.repository import BaseRepository


class AttendanceRepository(BaseRepository[AttendanceRecord]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, AttendanceRecord)
