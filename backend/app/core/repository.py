from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import Base


class BaseRepository[ModelT: Base]:
    def __init__(self, session: Session, tenant_id: UUID, model: type[ModelT]) -> None:
        self.session = session
        self.tenant_id = tenant_id
        self.model = model

    def get_by_id(self, row_id: UUID) -> ModelT | None:
        statement = select(self.model).where(
            self.model.tenant_id == self.tenant_id, self.model.id == row_id
        )
        return self.session.scalar(statement)

    def list(self) -> list[ModelT]:
        statement = select(self.model).where(self.model.tenant_id == self.tenant_id)
        return list(self.session.scalars(statement))

    def add(self, instance: ModelT) -> ModelT:
        instance.tenant_id = self.tenant_id
        self.session.add(instance)
        return instance
