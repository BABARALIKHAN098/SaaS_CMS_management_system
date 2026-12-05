from uuid import UUID

from sqlalchemy.orm import Session

from app.auth.models import User
from app.core.repository import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, User)
