from sqlalchemy import select

from app.core.repository import BaseRepository
from app.faculty.models import FacultyProfile


class FacultyRepository(BaseRepository[FacultyProfile]):
    def __init__(self, session, tenant_id):
        super().__init__(session, tenant_id, FacultyProfile)

    def active_profile(self, user_id):
        return self.session.scalar(
            select(FacultyProfile).where(
                FacultyProfile.tenant_id == self.tenant_id,
                FacultyProfile.user_id == user_id,
                FacultyProfile.status != "left",
            )
        )
