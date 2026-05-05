import uuid
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Literal


class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str | None = None
    role: Literal["startup", "author"]
    oauth_provider: str | None = None
    oauth_token: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    tenant_id: str


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: str
    billing_plan: str
    region: str
    is_active: bool
