from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.security import CurrentContext
from app.fees.repository import LedgerRepository

router = APIRouter()
StudentContext = Annotated[CurrentContext, Depends(require_role("student"))]
Database = Annotated[Session, Depends(get_db)]


class FeeSummary(BaseModel):
    currency: str = "PKR"
    balance_minor: str
    latest_entry_date: date | None


class LedgerItem(BaseModel):
    id: UUID
    entry_date: date
    description: str
    debit_minor: str
    credit_minor: str
    balance_minor: str


class LedgerPage(BaseModel):
    currency: str = "PKR"
    items: list[LedgerItem]
    page: int
    page_size: int
    total: int


@router.get("/me/fees/summary")
def get_fee_summary(context: StudentContext, db: Database) -> FeeSummary:
    balance, latest = LedgerRepository(db, context.tenant_id).summary(context.student_id)
    return FeeSummary(balance_minor=str(balance), latest_entry_date=latest)


@router.get("/me/fees/ledger")
def get_fee_ledger(
    context: StudentContext,
    db: Database,
    start: date | None = None,
    end: date | None = None,
    page: int = Query(default=1, ge=1, le=1_000_000),
    page_size: int = Query(default=20, ge=1, le=100),
) -> LedgerPage:
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=422, detail="invalid_request")
    total, rows = LedgerRepository(db, context.tenant_id).list_entries(
        context.student_id, start, end, (page - 1) * page_size, page_size
    )
    return LedgerPage(
        items=[
            LedgerItem(
                id=row.id,
                entry_date=row.entry_date,
                description=row.description,
                debit_minor=str(row.debit_minor),
                credit_minor=str(row.credit_minor),
                balance_minor=str(row.balance_minor),
            )
            for row in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
