from collections.abc import Callable
from uuid import UUID

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.academics.models import Student
from app.auth.models import User
from app.core.config import settings
from app.core.database import get_db
from app.core.security import CurrentContext, verify_access_token
from app.faculty.repository import FacultyRepository
from app.tenants.models import Tenant


def get_current_context(
    request: Request,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> CurrentContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    token = authorization.split(None, 1)[1].strip()
    try:
        claims = verify_access_token(token, settings.secret_key)
        user_id = UUID(claims["sub"])
        tenant_id = UUID(claims["tenant_id"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        ) from None

    tenant = db.get(Tenant, tenant_id)
    if tenant is None or tenant.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    user = db.scalar(
        select(User).where(User.id == user_id, User.tenant_id == tenant_id)
    )
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    claimed_role = claims.get("role")
    if claimed_role != user.role:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    faculty = None
    if user.role == "faculty":
        faculty = FacultyRepository(db, tenant_id).active_profile(user.id)
        if faculty is None:
            raise HTTPException(status_code=401, detail="Unauthorized")
    student = None if faculty else db.scalar(
        select(Student).where(Student.user_id == user.id, Student.tenant_id == tenant_id)
    )
    request.state.tenant_id = tenant_id
    request.state.user_id = user.id
    return CurrentContext(
        user_id=user.id,
        tenant_id=tenant_id,
        role=user.role,
        faculty_id=faculty.id if faculty else None,
        student_id=student.id if student is not None else None,
    )


def require_role(*allowed_roles: str) -> Callable:
    def dependency(context: CurrentContext = Depends(get_current_context)) -> CurrentContext:
        if context.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return context

    return dependency
