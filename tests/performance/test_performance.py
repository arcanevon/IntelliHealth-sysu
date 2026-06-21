"""
性能测试用例（4.2.2）
实际压测时可调整 PERF_* 阈值常量。

| 测试项     | 预期指标                              |
|-----------|---------------------------------------|
| 页面/API  | 平均响应时间 ≤ 5 秒                    |
| 数据录入   | 单条 ≤ 1s，批量 10 条 ≤ 10 秒          |
| AI 响应    | 含 API 调用 ≤ 10 秒，前端展示 ≤ 2 秒   |
| 看板渲染   | 100 条记录渲染 ≤ 3 秒                  |
"""

from __future__ import annotations

import io
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from conftest import API_PREFIX, register_and_login

# 实际测试时可按环境调整
PERF_PAGE_LOAD_SEC = 5.0
PERF_SINGLE_ENTRY_SEC = 1.0
PERF_BATCH_10_SEC = 10.0
PERF_AI_RESPONSE_SEC = 10.0
PERF_DASHBOARD_100_SEC = 3.0

pytestmark = [pytest.mark.performance, pytest.mark.usefixtures("client")]


def _elapsed(start: float) -> float:
    return time.perf_counter() - start


@pytest.mark.case_id("P-01")
def test_perf_page_load_endpoints(client: TestClient) -> None:
    """首页/看板/对话相关 API 加载时间（代理页面加载性能）。"""
    headers = register_and_login(client)
    endpoints = [
        ("GET", "/health", None),
        ("GET", f"{API_PREFIX}/dashboard?days=7", headers),
        ("GET", f"{API_PREFIX}/chat/sessions", headers),
    ]
    durations: list[float] = []
    for method, url, hdrs in endpoints:
        start = time.perf_counter()
        if method == "GET":
            resp = client.get(url, headers=hdrs)
        else:
            resp = client.post(url, headers=hdrs)
        durations.append(_elapsed(start))
        assert resp.status_code in (200, 201), f"{url} -> {resp.status_code}"

    avg = sum(durations) / len(durations)
    assert avg <= PERF_PAGE_LOAD_SEC, f"平均响应 {avg:.3f}s 超过 {PERF_PAGE_LOAD_SEC}s"


@pytest.mark.case_id("P-02")
def test_perf_single_and_batch_data_entry(client: TestClient) -> None:
    """单条与批量（10 条）数据录入响应时间。"""
    headers = register_and_login(client)
    now = datetime.now(timezone.utc)

    start = time.perf_counter()
    single_resp = client.post(
        f"{API_PREFIX}/health-data",
        headers=headers,
        json={
            "data_type": "heart_rate",
            "value": 72,
            "unit": "bpm",
            "record_time": now.isoformat(),
        },
    )
    single_elapsed = _elapsed(start)
    assert single_resp.status_code == 201
    assert single_elapsed <= PERF_SINGLE_ENTRY_SEC, f"单条录入 {single_elapsed:.3f}s"

    csv_lines = ["data_type,value,unit,record_time,note"]
    for i in range(10):
        t = (now - timedelta(hours=i)).isoformat()
        csv_lines.append(f"steps,{7000 + i},步,{t},perf-batch")
    csv_bytes = "\n".join(csv_lines).encode("utf-8")

    start = time.perf_counter()
    batch_resp = client.post(
        f"{API_PREFIX}/health-data/import",
        headers=headers,
        files={"file": ("batch_10.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    batch_elapsed = _elapsed(start)
    assert batch_resp.status_code == 200
    assert batch_resp.json()["success_count"] == 10
    assert batch_elapsed <= PERF_BATCH_10_SEC, f"批量 10 条 {batch_elapsed:.3f}s"


@pytest.mark.case_id("P-03")
def test_perf_ai_response_time(client: TestClient) -> None:
    """智能问答与健康计划生成（含 Mock LLM）响应时间。"""
    headers = register_and_login(client)
    now = datetime.now(timezone.utc).isoformat()
    client.post(
        f"{API_PREFIX}/health-data",
        headers=headers,
        json={"data_type": "weight", "value": 60, "unit": "kg", "record_time": now},
    )

    start = time.perf_counter()
    chat_resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=headers,
        json={"question": "我睡眠不好，有什么改善建议？"},
    )
    chat_elapsed = _elapsed(start)
    assert chat_resp.status_code == 200

    start = time.perf_counter()
    plan_resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=headers)
    plan_elapsed = _elapsed(start)
    assert plan_resp.status_code == 201

    max_elapsed = max(chat_elapsed, plan_elapsed)
    assert max_elapsed <= PERF_AI_RESPONSE_SEC, f"AI 响应 {max_elapsed:.3f}s 超过 {PERF_AI_RESPONSE_SEC}s"


@pytest.mark.case_id("P-04")
def test_perf_dashboard_render_100_records(client: TestClient) -> None:
    """加载 100 条健康记录时看板聚合渲染时间。"""
    headers = register_and_login(client)
    now = datetime.now(timezone.utc)
    data_types = ["weight", "heart_rate", "steps", "sleep_hours"]

    for i in range(100):
        client.post(
            f"{API_PREFIX}/health-data",
            headers=headers,
            json={
                "data_type": data_types[i % len(data_types)],
                "value": 60 + (i % 10),
                "record_time": (now - timedelta(hours=i)).isoformat(),
            },
        )

    start = time.perf_counter()
    resp = client.get(f"{API_PREFIX}/dashboard?days=90", headers=headers)
    elapsed = _elapsed(start)
    assert resp.status_code == 200
    assert len(resp.json()["charts"]) >= 1
    assert elapsed <= PERF_DASHBOARD_100_SEC, f"看板渲染 {elapsed:.3f}s 超过 {PERF_DASHBOARD_100_SEC}s"
