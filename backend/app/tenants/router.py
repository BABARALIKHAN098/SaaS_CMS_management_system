from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.tenants.models import Tenant
from app.tenants.schemas import PublicTenantBranding

router = APIRouter()

_branding_windows: dict[tuple[str, str], list[datetime]] = {}


def _public_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


def _branding_rate_limited(ip: str, slug: str) -> bool:
    key = (ip, slug.lower())
    now = datetime.now(UTC)
    cutoff = now - timedelta(seconds=settings.rate_limit_window_seconds)
    attempts = [attempt for attempt in _branding_windows.get(key, []) if attempt > cutoff]
    attempts.append(now)
    _branding_windows[key] = attempts
    return len(attempts) > settings.rate_limit_attempts


@router.get(
    "/public/tenants/{slug}/branding",
    response_model=PublicTenantBranding,
    summary="Get public tenant branding",
)
def get_public_tenant_branding(
    slug: str,
    request: Request,
    db: Session = Depends(get_db),
) -> PublicTenantBranding:
    if _branding_rate_limited(_public_ip(request), slug):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="rate_limited")

    tenant = db.scalar(
        select(Tenant).where(Tenant.slug == slug, Tenant.status == "active")
    )
    if tenant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not_found")
    return PublicTenantBranding(
        name=tenant.name,
        logo_url=tenant.logo_url,
        primary_color=tenant.primary_color,
        login_background_url=tenant.login_background_url,
    )
