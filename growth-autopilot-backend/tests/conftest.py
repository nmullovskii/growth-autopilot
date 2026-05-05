import uuid
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models.tenant import Tenant
from app.models.playbook import Playbook, Slot
from app.models.agent_spec import AgentSpec
from app.security.auth import hash_password

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def async_client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def startup_tenant(db_session: AsyncSession) -> Tenant:
    tenant = Tenant(
        id=uuid.uuid4(),
        name="Test Startup",
        email="startup@test.com",
        role="startup",
        hashed_password=hash_password("testpass123"),
    )
    db_session.add(tenant)
    await db_session.flush()
    return tenant


@pytest_asyncio.fixture
async def author_tenant(db_session: AsyncSession) -> Tenant:
    tenant = Tenant(
        id=uuid.uuid4(),
        name="Test Author",
        email="author@test.com",
        role="author",
        hashed_password=hash_password("testpass123"),
    )
    db_session.add(tenant)
    await db_session.flush()
    return tenant


@pytest_asyncio.fixture
async def sample_playbook(db_session: AsyncSession) -> Playbook:
    playbook = Playbook(
        id=uuid.uuid4(),
        name="Fast Launch (Reddit + Meta)",
        description="Balanced mix of organic and paid growth.",
        target_segment="EU B2C Ed Mobile",
        default_goal="new_users",
        default_budget_min=500.0,
        default_budget_max=5000.0,
    )
    db_session.add(playbook)
    await db_session.flush()

    for i, (slot_type, metric) in enumerate([("tofu_org", "CPA"), ("tofu_paid", "ROAS"), ("lifecycle", "CPC")]):
        slot = Slot(
            id=uuid.uuid4(),
            playbook_id=playbook.id,
            position=i,
            type=slot_type,
            input_schema={},
            output_schema={},
            metric=metric,
        )
        db_session.add(slot)
    await db_session.flush()
    return playbook


@pytest_asyncio.fixture
async def sample_agent_spec(db_session: AsyncSession, author_tenant: Tenant) -> AgentSpec:
    agent = AgentSpec(
        id=uuid.uuid4(),
        author_id=author_tenant.id,
        name="Reddit Seeder – EU EdTech",
        description="Test agent",
        role="channel_actor",
        compatible_slot_types=["tofu_org"],
        channels=["reddit"],
        input_schema={"type": "object", "properties": {"product_description": {"type": "string"}}},
        output_schema={"type": "object"},
        runtime_config_schema={},
        tools_required=["reddit_api"],
        policies=["reddit_policy"],
        status="approved",
    )
    db_session.add(agent)
    await db_session.flush()
    return agent
