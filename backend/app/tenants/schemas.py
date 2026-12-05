from pydantic import BaseModel


class PublicTenantBranding(BaseModel):
    name: str
    logo_url: str | None
    primary_color: str
    login_background_url: str | None
