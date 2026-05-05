from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..schemas.auth import SignupRequest, LoginRequest, TokenResponse, UserProfile
from ..services.auth_service import AuthService
from ..security.auth import get_current_tenant
from ..models.tenant import Tenant

router = APIRouter(tags=["auth"])


@router.post("/signup", response_model=TokenResponse)
async def signup(req: SignupRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).signup(req)


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).login(req)


@router.get("/me", response_model=UserProfile)
async def me(current_tenant: Tenant = Depends(get_current_tenant)):
    return current_tenant
