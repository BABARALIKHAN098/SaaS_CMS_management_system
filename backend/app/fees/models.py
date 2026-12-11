from datetime import date
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKeyConstraint, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, Timestamped, UUIDPrimaryKey


class LedgerEntry(UUIDPrimaryKey, Timestamped, Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "student_id"], ["students.tenant_id", "students.id"]),
        CheckConstraint(
            "(debit_minor > 0 AND credit_minor = 0) OR (credit_minor > 0 AND debit_minor = 0)",
            name="ck_ledger_entries_one_amount",
        ),
        Index("ix_ledger_entries_student_order", "tenant_id", "student_id", "entry_date", "id"),
    )

    tenant_id: Mapped[UUID]
    student_id: Mapped[UUID]
    entry_date: Mapped[date]
    description: Mapped[str] = mapped_column(String(240))
    debit_minor: Mapped[int] = mapped_column(BigInteger, server_default="0")
    credit_minor: Mapped[int] = mapped_column(BigInteger, server_default="0")
