from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.repository import BaseRepository
from app.fees.models import LedgerEntry


class LedgerRepository(BaseRepository[LedgerEntry]):
    def __init__(self, session: Session, tenant_id: UUID) -> None:
        super().__init__(session, tenant_id, LedgerEntry)

    def _scope(self, student_id: UUID):
        return (LedgerEntry.tenant_id == self.tenant_id, LedgerEntry.student_id == student_id)

    def summary(self, student_id: UUID):
        delta = LedgerEntry.debit_minor - LedgerEntry.credit_minor
        return self.session.execute(
            select(func.coalesce(func.sum(delta), 0), func.max(LedgerEntry.entry_date)).where(
                *self._scope(student_id)
            )
        ).one()

    def list_entries(
        self,
        student_id: UUID,
        start: date | None,
        end: date | None,
        offset: int,
        limit: int,
    ):
        balance = func.sum(LedgerEntry.debit_minor - LedgerEntry.credit_minor).over(
            order_by=(LedgerEntry.entry_date, LedgerEntry.id), rows=(None, 0)
        )
        balanced = (
            select(
                LedgerEntry.id,
                LedgerEntry.entry_date,
                LedgerEntry.description,
                LedgerEntry.debit_minor,
                LedgerEntry.credit_minor,
                balance.label("balance_minor"),
            )
            .where(*self._scope(student_id))
            .subquery()
        )
        dates = []
        if start is not None:
            dates.append(balanced.c.entry_date >= start)
        if end is not None:
            dates.append(balanced.c.entry_date <= end)
        total = self.session.scalar(select(func.count()).select_from(balanced).where(*dates))
        rows = self.session.execute(
            select(balanced)
            .where(*dates)
            .order_by(balanced.c.entry_date.desc(), balanced.c.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return total, rows
