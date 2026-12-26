from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.academics.models import Student
from app.academics.repository import StudentRepository
from app.auth.models import AuditLog, RefreshToken, User
from app.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    MeProfile,
    RefreshRequest,
    TokenPair,
)
from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.schemas import ErrorResponse
from app.core.security import (
    CurrentContext,
    create_access_token,
    create_refresh_token,
    dummy_password_hash,
    hash_refresh_token,
    verify_password,
)
from app.faculty.repository import FacultyRepository
from app.tenants.models import Tenant

router = APIRouter()

_rate_windows: dict[tuple[str, str], list[datetime]] = {}


def _generic_login_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="invalid_credentials",
    )


def _ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _rate_limited(ip: str, username: str) -> bool:
    key = (ip, username.lower())
    now = datetime.now(UTC)
    cutoff = now - timedelta(seconds=settings.rate_limit_window_seconds)
    attempts = [attempt for attempt in _rate_windows.get(key, []) if attempt > cutoff]
    attempts.append(now)
    _rate_windows[key] = attempts
    return len(attempts) > settings.rate_limit_attempts


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _audit(
    db: Session,
    tenant_id,
    user_id,
    action: str,
    request: Request,
) -> None:
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource="auth",
            ip_address=_ip(request),
        )
    )


def _profile(db: Session, user: User):
    if user.role == "faculty":
        return FacultyRepository(db, user.tenant_id).active_profile(user.id)
    return db.scalar(
        select(Student).where(Student.user_id == user.id, Student.tenant_id == user.tenant_id)
    )


def _issue_tokens(db: Session, user: User, tenant: Tenant) -> tuple[str, str]:
    student = None if user.role == "faculty" else db.scalar(
        select(Student).where(Student.user_id == user.id, Student.tenant_id == tenant.id)
    )
    access_token = create_access_token(
        user_id=user.id,
        tenant_id=tenant.id,
        role=user.role,
        student_id=student.id if student else None,
        secret=settings.secret_key,
        expires_delta=timedelta(minutes=settings.access_token_minutes),
    )
    refresh_token, token_hash = create_refresh_token()
    db.add(
        RefreshToken(
            tenant_id=tenant.id,
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
        )
    )
    return access_token, refresh_token


def _load_active_refresh(
    db: Session,
    refresh_token: str,
) -> RefreshToken | None:
    token_hash = hash_refresh_token(refresh_token)
    return db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))


@router.post("/auth/login", response_model=TokenPair)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenPair:
    ip = _ip(request)
    if _rate_limited(ip, payload.username):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="rate_limited",
        )

    tenant = db.scalar(select(Tenant).where(Tenant.slug == payload.tenant_slug))
    if tenant is None or tenant.status != "active":
        raise _generic_login_error()

    user = db.scalar(
        select(User).where(
            User.tenant_id == tenant.id,
            User.username == payload.username,
        )
    )
    if user is not None:
        locked_until = _as_utc(user.locked_until) if user.locked_until is not None else None
        if locked_until is not None and locked_until > datetime.now(UTC):
            raise _generic_login_error()
        password_ok = verify_password(payload.password, user.password_hash)
    else:
        password_ok = verify_password(payload.password, dummy_password_hash)

    if (
        user is None
        or not user.is_active
        or not password_ok
    ):
        if user is not None:
            user.failed_login_count += 1
            if user.failed_login_count >= settings.lockout_failures:
                user.locked_until = datetime.now(UTC) + timedelta(minutes=settings.lockout_minutes)
            _audit(db, tenant.id, user.id, "login_failure", request)
        else:
            _audit(db, tenant.id, None, "login_failure", request)
        db.commit()
        raise _generic_login_error()

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = datetime.now(UTC)

    profile = _profile(db, user)
    if profile is None:
        db.rollback()
        raise _generic_login_error()

    access_token, refresh_token = _issue_tokens(db, user, tenant)
    _audit(db, tenant.id, user.id, "login_success", request)
    db.commit()

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role, tenant_slug=tenant.slug,
        profile={
            "role": user.role,
            "full_name": profile.full_name,
            "registration_number": getattr(profile, "registration_number", None),
            "tenant_name": tenant.name,
        },
    )


@router.post("/auth/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)) -> TokenPair:
    stored = _load_active_refresh(db, payload.refresh_token)
    if stored is None:
        raise _generic_login_error()

    if stored.revoked_at is not None:
        db.query(RefreshToken).filter(
            RefreshToken.user_id == stored.user_id,
            RefreshToken.revoked_at.is_(None),
        ).update({RefreshToken.revoked_at: datetime.now(UTC)})
        db.commit()
        raise _generic_login_error()

    if _as_utc(stored.expires_at) <= datetime.now(UTC):
        raise _generic_login_error()

    user = db.scalar(
        select(User).where(User.id == stored.user_id, User.tenant_id == stored.tenant_id)
    )
    tenant = db.scalar(
        select(Tenant).where(Tenant.id == stored.tenant_id)
    )
    if user is None or tenant is None or not user.is_active or tenant.status != "active":
        raise _generic_login_error()

    if _profile(db, user) is None:
        raise _generic_login_error()
    stored.revoked_at = datetime.now(UTC)
    access_token, refresh_token = _issue_tokens(db, user, tenant)
    _audit(db, tenant.id, user.id, "refresh_success", request)
    db.commit()
    return TokenPair(access_token=access_token, refresh_token=refresh_token,
                     role=user.role, tenant_slug=tenant.slug)


@router.post("/auth/logout")
def logout(payload: LogoutRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    stored = _load_active_refresh(db, payload.refresh_token)
    if stored is None:
        raise _generic_login_error()
    stored.revoked_at = datetime.now(UTC)
    _audit(db, stored.tenant_id, stored.user_id, "logout_success", request)
    db.commit()
    return {"status": "ok"}


@router.get(
    "/me",
    response_model=MeProfile,
    summary="Get the signed-in student's profile",
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        403: {"model": ErrorResponse, "description": "Student role required"},
        404: {"model": ErrorResponse, "description": "Student not found"},
        422: {"model": ErrorResponse, "description": "Invalid request"},
    },
)
def me(
    context: CurrentContext = Depends(require_role("student")),
    db: Session = Depends(get_db),
) -> MeProfile:
    if context.student_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not_found")

    profile = StudentRepository(db, context.tenant_id).get_profile(context.student_id)
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not_found")
    student, program, term, timezone = profile

    return MeProfile(
        full_name=student.full_name,
        registration_number=student.registration_number,
        email=student.email,
        phone=student.phone,
        program_name=program.name,
        department_name=program.department_name,
        current_term_name=term.name,
        status=student.status,
        timezone=timezone,
    )
