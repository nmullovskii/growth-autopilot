import uuid
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.product import Product
from ..models.tenant import Tenant
from ..schemas.product import ProductCreate, ProductUpdate, GrowthPlanUpdate, ProductResponse
from ..security.auth import get_current_tenant
from fastapi import HTTPException, status

router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductResponse])
async def list_products(
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product)
        .where(Product.tenant_id == current_tenant.id)
        .order_by(Product.created_at.desc())
    )
    return result.scalars().all()


@router.post("/products", response_model=ProductResponse)
async def create_product(
    req: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    product = Product(
        id=uuid.uuid4(),
        tenant_id=current_tenant.id,
        type=req.type,
        category=req.category,
        platforms=req.platforms,
        primary_goal=req.primary_goal,
        product_url=req.product_url,
        product_description=req.product_description,
        onboarding_context=req.onboarding_context,
    )
    db.add(product)
    await db.flush()
    return product


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.tenant_id == current_tenant.id)
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return p


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: uuid.UUID,
    req: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.tenant_id == current_tenant.id)
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    for field, value in req.model_dump(exclude_none=True).items():
        setattr(p, field, value)
    await db.flush()
    return p


@router.put("/products/{product_id}/growth-plan", response_model=ProductResponse)
async def set_growth_plan(
    product_id: uuid.UUID,
    req: GrowthPlanUpdate,
    db: AsyncSession = Depends(get_db),
    current_tenant: Tenant = Depends(get_current_tenant),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.tenant_id == current_tenant.id)
    )
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    p.growth_goal = req.growth_goal
    p.monthly_budget = req.monthly_budget
    await db.flush()
    return p
