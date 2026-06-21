"""测试公共配置与 fixtures。"""

from __future__ import annotations

import os
import sys
import uuid
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 在导入 app 之前强制设置测试环境变量，避免读取本机 .env 或真实服务配置
BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest"
os.environ["APP_DEBUG"] = "false"

from app.core.config import get_settings

get_settings.cache_clear()

from app.database import SessionLocal, init_db
from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"
API_PREFIX = "/api/v1"


@pytest.fixture(scope="session", autouse=True)
def _init_test_database() -> Generator[None, None, None]:
    init_db()
    yield


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db_session() -> Generator:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def register_and_login(client: TestClient, username: str | None = None, password: str = "Test1234!") -> dict[str, str]:
    """注册新用户并返回 Authorization 请求头。"""
    username = username or f"user_{uuid.uuid4().hex[:8]}"
    email = f"{username}@test.example.com"
    client.post(
        f"{API_PREFIX}/auth/register",
        json={"username": username, "email": email, "password": password, "full_name": "测试用户"},
    )
    login_resp = client.post(
        f"{API_PREFIX}/auth/login",
        data={"username": username, "password": password},
    )
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    return register_and_login(client)


@pytest.fixture
def week_health_data(client: TestClient, auth_headers: dict[str, str]) -> dict[str, str]:
    """录入一周健康数据，供看板与健康计划测试使用。"""
    now = datetime.now(timezone.utc)
    payloads = [
        ("weight", 60.0, "kg"),  # 120斤 ≈ 60kg
        ("blood_pressure_systolic", 120.0, "mmHg"),
        ("blood_pressure_diastolic", 80.0, "mmHg"),
        ("heart_rate", 72.0, "bpm"),
        ("sleep_hours", 7.5, "h"),
        ("steps", 8000.0, "步"),
    ]
    for day_offset in range(7):
        record_time = (now - timedelta(days=6 - day_offset)).replace(hour=8, minute=0, second=0, microsecond=0)
        for data_type, value, unit in payloads:
            client.post(
                f"{API_PREFIX}/health-data",
                headers=auth_headers,
                json={
                    "data_type": data_type,
                    "value": value + day_offset * 0.1,
                    "unit": unit,
                    "record_time": record_time.isoformat(),
                },
            )
    return auth_headers
