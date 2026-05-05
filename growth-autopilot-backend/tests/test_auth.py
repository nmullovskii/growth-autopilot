import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_signup_startup(async_client: AsyncClient):
    res = await async_client.post("/api/auth/signup", json={
        "name": "Acme Inc",
        "email": "acme@test.com",
        "password": "password123",
        "role": "startup",
    })
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "startup"
    assert "access_token" in data


@pytest.mark.asyncio
async def test_signup_author(async_client: AsyncClient):
    res = await async_client.post("/api/auth/signup", json={
        "name": "Agent Builder",
        "email": "builder@test.com",
        "password": "password123",
        "role": "author",
    })
    assert res.status_code == 200
    assert res.json()["role"] == "author"


@pytest.mark.asyncio
async def test_duplicate_email_rejected(async_client: AsyncClient):
    body = {"name": "X", "email": "dup@test.com", "password": "pass123", "role": "startup"}
    await async_client.post("/api/auth/signup", json=body)
    res = await async_client.post("/api/auth/signup", json=body)
    assert res.status_code == 409


@pytest.mark.asyncio
async def test_login(async_client: AsyncClient):
    await async_client.post("/api/auth/signup", json={
        "name": "User", "email": "login@test.com", "password": "mypass123", "role": "startup",
    })
    res = await async_client.post("/api/auth/login", json={
        "email": "login@test.com", "password": "mypass123",
    })
    assert res.status_code == 200
    assert "access_token" in res.json()


@pytest.mark.asyncio
async def test_wrong_password_rejected(async_client: AsyncClient):
    await async_client.post("/api/auth/signup", json={
        "name": "User", "email": "wrong@test.com", "password": "correct", "role": "startup",
    })
    res = await async_client.post("/api/auth/login", json={
        "email": "wrong@test.com", "password": "incorrect",
    })
    assert res.status_code == 401
