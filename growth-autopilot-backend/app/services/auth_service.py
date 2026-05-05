import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.tenant import Tenant
from ..schemas.auth import SignupRequest, LoginRequest, TokenResponse
from ..security.auth import hash_password, verify_password, create_access_token
from fastapi import HTTPException, status


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def signup(self, req: SignupRequest) -> TokenResponse:
        existing = await self.db.execute(select(Tenant).where(Tenant.email == req.email))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

        tenant = Tenant(
            id=uuid.uuid4(),
            name=req.name,
            email=req.email,
            role=req.role,
            hashed_password=hash_password(req.password) if req.password else None,
            oauth_provider=req.oauth_provider,
        )
        self.db.add(tenant)
        await self.db.flush()

        token = create_access_token({"sub": str(tenant.id), "role": tenant.role})
        return TokenResponse(access_token=token, role=tenant.role, tenant_id=str(tenant.id))

    async def login(self, req: LoginRequest) -> TokenResponse:
        result = await self.db.execute(select(Tenant).where(Tenant.email == req.email))
        tenant = result.scalar_one_or_none()
        if not tenant or not tenant.hashed_password:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not verify_password(req.password, tenant.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        token = create_access_token({"sub": str(tenant.id), "role": tenant.role})
        return TokenResponse(access_token=token, role=tenant.role, tenant_id=str(tenant.id))
