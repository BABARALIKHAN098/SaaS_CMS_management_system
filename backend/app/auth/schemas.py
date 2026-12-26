from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    tenant_slug: str = Field(min_length=1, max_length=80)
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=1024)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=2048)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=2048)


class Profile(BaseModel):
    full_name: str
    role: str
    registration_number: str | None
    tenant_name: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    profile: Profile | None = None
    role: str = "student"
    tenant_slug: str | None = None


class MeProfile(BaseModel):
    full_name: str
    registration_number: str
    email: str
    phone: str | None
    program_name: str
    department_name: str
    current_term_name: str
    status: str
    timezone: str
