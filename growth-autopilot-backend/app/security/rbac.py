from enum import Enum
from fastapi import Depends, HTTPException, status
from ..models.tenant import Tenant
from .auth import get_current_tenant


class Role(str, Enum):
    STARTUP = "startup"
    AUTHOR = "author"
    ADMIN = "admin"


def require_role(*roles: Role):
    async def dependency(current_tenant: Tenant = Depends(get_current_tenant)) -> Tenant:
        if current_tenant.role not in [r.value for r in roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_tenant.role}' does not have access to this resource",
            )
        return current_tenant
    return Depends(dependency)
