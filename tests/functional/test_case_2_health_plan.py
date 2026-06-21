"""
功能测试用例 2-01 ~ 2-07
覆盖：健康计划生成、任务状态更新、LLM 超时、结构 fallback 与任务类型归一化
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient

from app.core.constants import AI_UNAVAILABLE_MSG
from conftest import API_PREFIX, register_and_login

pytestmark = pytest.mark.usefixtures("client")


@pytest.mark.case_id("2-01")
def test_2_01_generate_health_plan_with_data(client: TestClient, week_health_data: dict[str, str]) -> None:
    """用户已录入一周数据，点击生成健康计划，应包含饮食、运动、睡眠建议及任务单。"""
    resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)
    assert resp.status_code == 201, resp.text
    plan = resp.json()
    assert plan["title"]
    assert plan["plan_content"]
    assert len(plan["diet_advice"]) >= 1
    assert len(plan["exercise_plan"]) >= 1
    assert len(plan["sleep_plan"]) >= 1
    assert len(plan["tasks"]) >= 1
    assert plan["generation_source"] == "mock"
    assert plan["degraded_reason"] is None
    assert plan["created_at"].endswith("Z") or plan["created_at"].endswith("+00:00")
    task_types = {t["task_type"] for t in plan["tasks"]}
    assert task_types & {"diet", "exercise", "sleep", "other"}


@pytest.mark.case_id("2-02")
def test_2_02_generate_plan_without_data(client: TestClient) -> None:
    """用户未录入任何数据时生成计划，应提示先录入健康数据。"""
    headers = register_and_login(client)
    resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=headers)
    assert resp.status_code == 400
    assert resp.json()["detail"] == "请先录入健康数据"


@pytest.mark.case_id("2-03")
def test_2_03_llm_api_timeout_uses_basic_plan(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """LLM API 不可用时，系统应根据已有数据降级生成基础计划。"""
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=AsyncMock(
            side_effect=HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=AI_UNAVAILABLE_MSG,
            )
        ),
    ):
        resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)
    assert resp.status_code == 201, resp.text
    plan = resp.json()
    assert plan["plan_content"]
    assert plan["diet_advice"]
    assert plan["exercise_plan"]
    assert plan["sleep_plan"]
    assert plan["tasks"]
    assert plan["generation_source"] == "fallback"
    assert plan["degraded_reason"] == "provider_unavailable"


@pytest.mark.case_id("2-04")
def test_2_04_mark_task_completed(client: TestClient, week_health_data: dict[str, str]) -> None:
    """用户完成健康计划中的某个任务并标记，任务状态应变更且进度可查询。"""
    plan_resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)
    assert plan_resp.status_code == 201
    plan = plan_resp.json()
    task = plan["tasks"][0]
    assert task["status"] == "pending"

    patch_resp = client.patch(
        f"{API_PREFIX}/health-plans/tasks/{task['id']}",
        headers=week_health_data,
        json={"status": "completed"},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["status"] == "completed"
    assert updated["completed_at"] is not None

    detail_resp = client.get(f"{API_PREFIX}/health-plans/{plan['id']}", headers=week_health_data)
    tasks = detail_resp.json()["tasks"]
    completed_count = sum(1 for t in tasks if t["status"] == "completed")
    assert completed_count >= 1


@pytest.mark.case_id("2-05")
def test_2_05_glm_json_without_tasks_gets_fallback_tasks(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """GLM 返回三类建议但遗漏 tasks 时，仍应生成可执行任务。"""
    raw = """{
      "title": "个性化计划",
      "summary": "保持规律生活",
      "plan_content": "请逐步调整生活方式。",
      "diet_advice": ["保持清淡饮食"],
      "exercise_plan": ["每天步行 30 分钟"],
      "sleep_plan": ["固定入睡时间"]
    }"""
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=AsyncMock(return_value=raw),
    ):
        resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)

    assert resp.status_code == 201, resp.text
    plan = resp.json()
    assert plan["diet_advice"] == ["保持清淡饮食"]
    assert plan["exercise_plan"] == ["每天步行 30 分钟"]
    assert plan["sleep_plan"] == ["固定入睡时间"]
    assert len(plan["tasks"]) >= 1


@pytest.mark.case_id("2-06")
def test_2_06_malformed_glm_text_is_normalized(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """GLM 未返回合法 JSON 时，系统应规范化文本而不是返回 503。"""
    raw = "饮食保持清淡；每天步行 30 分钟；固定睡眠作息。"
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=AsyncMock(return_value=raw),
    ):
        resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)

    assert resp.status_code == 201, resp.text
    plan = resp.json()
    assert plan["plan_content"]
    assert plan["diet_advice"]
    assert plan["exercise_plan"]
    assert plan["sleep_plan"]
    assert plan["tasks"]


@pytest.mark.case_id("2-07")
def test_2_07_invalid_glm_task_type_is_normalized(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """GLM 返回未约定的任务类型时，系统应归一化为 other。"""
    raw = """{
      "title": "个性化计划",
      "summary": "保持规律生活",
      "plan_content": "请逐步调整生活方式。",
      "diet_advice": ["保持清淡饮食"],
      "exercise_plan": ["每天步行 30 分钟"],
      "sleep_plan": ["固定入睡时间"],
      "tasks": [
        {
          "task_name": "记录身体状态",
          "task_type": "medical",
          "description": "每天记录一次",
          "due_date": "2026-06-15"
        }
      ]
    }"""
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=AsyncMock(return_value=raw),
    ):
        resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)

    assert resp.status_code == 201, resp.text
    plan = resp.json()
    assert plan["tasks"]
    assert plan["tasks"][0]["task_type"] == "other"


@pytest.mark.case_id("2-08")
def test_2_08_updated_profile_is_used_for_plan_prompt(
    client: TestClient, week_health_data: dict[str, str]
) -> None:
    """修改个人资料后，下一次健康计划应使用最新年龄和性别。"""
    profile_resp = client.put(
        f"{API_PREFIX}/users/me",
        headers=week_health_data,
        json={"gender": "女", "age": 42, "height_cm": 168},
    )
    assert profile_resp.status_code == 200, profile_resp.text

    raw = """{
      "title": "更新后的个性化计划",
      "summary": "已使用最新个人资料",
      "plan_content": "根据最新档案生成。",
      "diet_advice": ["保持均衡饮食"],
      "exercise_plan": ["每周规律运动"],
      "sleep_plan": ["保持稳定作息"],
      "tasks": []
    }"""
    completion = AsyncMock(return_value=raw)
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=completion,
    ):
        resp = client.post(f"{API_PREFIX}/health-plans/generate", headers=week_health_data)

    assert resp.status_code == 201, resp.text
    messages = completion.await_args.args[0]
    user_prompt = next(message["content"] for message in messages if message["role"] == "user")
    assert "性别: 女" in user_prompt
    assert "年龄: 42" in user_prompt
    assert "身高: 168" in user_prompt


@pytest.mark.case_id("2-09")
def test_2_09_plan_uses_current_dashboard_insight(
    client: TestClient,
    week_health_data: dict[str, str],
) -> None:
    insight_resp = client.post(
        f"{API_PREFIX}/dashboard/insights?days=7",
        headers=week_health_data,
    )
    assert insight_resp.status_code == 200, insight_resp.text

    raw = """{
      "title": "联动计划",
      "summary": "沿用统一洞察",
      "plan_content": "根据看板洞察制定。",
      "diet_advice": ["保持均衡饮食"],
      "exercise_plan": ["保持规律运动"],
      "sleep_plan": ["保持规律作息"],
      "tasks": []
    }"""
    completion = AsyncMock(return_value=raw)
    with patch(
        "app.services.health_plan_service.LLMService.chat_completion",
        new=completion,
    ):
        response = client.post(
            f"{API_PREFIX}/health-plans/generate",
            headers=week_health_data,
        )

    assert response.status_code == 201, response.text
    user_prompt = completion.await_args.args[0][1]["content"]
    assert "统一健康洞察" in user_prompt
    assert insight_resp.json()["summary"] in user_prompt
