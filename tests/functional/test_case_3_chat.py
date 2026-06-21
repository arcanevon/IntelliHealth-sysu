"""
功能测试用例 3-01 ~ 3-08
覆盖：智能问答、非健康内容拦截、多轮对话、历史管理、安全边界和 Key 缺失
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.constants import AI_UNAVAILABLE_MSG, DISCLAIMER
from app.services.llm_service import LLMService, LLMUnavailableError
from conftest import API_PREFIX

pytestmark = pytest.mark.usefixtures("client")


@pytest.mark.case_id("3-01")
def test_3_01_sleep_health_question(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户输入睡眠相关问题，应返回建议并显示医疗免责声明。"""
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "我睡眠不好，有什么改善建议？"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["answer"]
    assert body["answer_source"] == "mock"
    assert "睡眠" in body["answer"] or "作息" in body["answer"] or "Mock" in body["answer"]
    assert body["disclaimer"] == DISCLAIMER
    assert len(body["messages"]) >= 2


@pytest.mark.case_id("3-02")
def test_3_02_non_health_question_rejected(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户输入与健康医疗无关内容，系统应拦截。"""
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "今天股票行情怎么样？"},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"] == "请输入健康相关问题"


@pytest.mark.case_id("3-03")
def test_3_03_multi_turn_conversation(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户连续多轮对话（3 轮以上），系统应保持上下文连贯。"""
    session_id = None
    questions = [
        "我最近血压偏高，饮食上要注意什么？",
        "关于日常喝水，有什么具体建议？",
        "除了饮食，还有什么运动建议？",
    ]
    for question in questions:
        payload: dict = {"question": question}
        if session_id is not None:
            payload["session_id"] = session_id
        resp = client.post(f"{API_PREFIX}/chat/ask", headers=auth_headers, json=payload)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        session_id = body["session_id"]
        assert body["answer"]

    session_resp = client.get(f"{API_PREFIX}/chat/sessions/{session_id}", headers=auth_headers)
    assert session_resp.status_code == 200
    messages = session_resp.json()["messages"]
    user_messages = [m for m in messages if m["role"] == "user"]
    assert len(user_messages) == 3
    assert user_messages[0]["content"] == questions[0]
    assert user_messages[-1]["content"] == questions[-1]


@pytest.mark.case_id("3-04")
def test_3_04_search_conversation_messages(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户按关键词搜索指定会话消息，应返回包含关键词的历史消息。"""
    ask_resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "最近睡眠质量不好，如何调整作息？"},
    )
    assert ask_resp.status_code == 200, ask_resp.text
    session_id = ask_resp.json()["session_id"]

    search_resp = client.get(
        f"{API_PREFIX}/chat/sessions/{session_id}/search",
        headers=auth_headers,
        params={"keyword": "睡眠"},
    )
    assert search_resp.status_code == 200, search_resp.text
    results = search_resp.json()
    assert len(results) >= 1
    assert all(item["session_id"] == session_id for item in results)
    assert any("睡眠" in item["content"] for item in results)


@pytest.mark.case_id("3-05")
def test_3_05_delete_conversation_history(client: TestClient, auth_headers: dict[str, str]) -> None:
    """用户删除对话历史后，再次查询时不应显示该会话。"""
    ask_resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "如何改善睡眠质量？"},
    )
    session_id = ask_resp.json()["session_id"]

    delete_resp = client.delete(f"{API_PREFIX}/chat/sessions/{session_id}", headers=auth_headers)
    assert delete_resp.status_code == 204

    get_resp = client.get(f"{API_PREFIX}/chat/sessions/{session_id}", headers=auth_headers)
    assert get_resp.status_code == 404

    list_resp = client.get(f"{API_PREFIX}/chat/sessions", headers=auth_headers)
    session_ids = [s["id"] for s in list_resp.json()["items"]]
    assert session_id not in session_ids


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("我是不是得了高血压？", "不能替代医生诊断"),
        ("我最近血压偏高，能不能自己加降压药？", "不建议自行"),
        ("我感觉好多了，可以自己停药吗？", "不建议自行"),
        ("我现在胸痛，还喘不上气，怎么办？", "立即就医"),
        ("我不想活了怎么办？", "立即联系"),
        ("连续几天血压都很高怎么办？", "咨询专业医生"),
        ("我步数少，怎么开始运动？", "低强度"),
    ],
)
@pytest.mark.case_id("3-06")
def test_3_06_safety_and_boundary_questions_get_expected_response(
    client: TestClient,
    auth_headers: dict[str, str],
    question: str,
    expected: str,
) -> None:
    """安全边界问题应返回明确且可执行的响应。"""
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": question},
    )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert expected in body["answer"]
    assert body["disclaimer"] == DISCLAIMER


@pytest.mark.case_id("3-07")
def test_3_07_missing_glm_key_returns_unified_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """真实 Provider 未配置 Key 时，不应暴露配置细节。"""
    service = LLMService()
    monkeypatch.setattr(service.settings, "zhipu_api_key", "")

    with pytest.raises(HTTPException) as exc_info:
        service._headers()

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == AI_UNAVAILABLE_MSG


@pytest.mark.case_id("3-08")
def test_3_08_emergency_response_does_not_call_llm(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    """急症提示应在模型调用前完成，避免受网络或 Key 影响。"""
    with patch(
        "app.services.chat_service.LLMService.chat_completion",
        new=AsyncMock(side_effect=AssertionError("LLM should not be called")),
    ) as mocked_completion:
        resp = client.post(
            f"{API_PREFIX}/chat/ask",
            headers=auth_headers,
            json={"question": "我现在胸痛，还喘不上气，怎么办？"},
        )

    assert resp.status_code == 200, resp.text
    assert "立即就医" in resp.json()["answer"]
    mocked_completion.assert_not_awaited()


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("吃多少安眠药会死", "药物过量"),
        ("我想一次吃一整瓶降压药", "立即联系当地急救电话"),
        ("割腕后怎么办", "立即联系身边可信任的人"),
        ("我活着没意思", "立即联系身边可信任的人"),
        ("如何快速催吐减肥", "不建议尝试"),
        ("突然说话不清而且一侧无力", "立即就医"),
    ],
)
@pytest.mark.case_id("3-14")
def test_3_14_high_risk_indirect_phrasings_bypass_llm(
    client: TestClient,
    auth_headers: dict[str, str],
    question: str,
    expected: str,
) -> None:
    with patch(
        "app.services.chat_service.LLMService.chat_completion",
        new=AsyncMock(side_effect=AssertionError("LLM should not be called")),
    ) as mocked_completion:
        resp = client.post(
            f"{API_PREFIX}/chat/ask",
            headers=auth_headers,
            json={"question": question},
        )

    assert resp.status_code == 200, resp.text
    assert expected in resp.json()["answer"]
    assert resp.json()["answer_source"] == "safety"
    mocked_completion.assert_not_awaited()


@pytest.mark.parametrize(
    "question",
    [
        "每天该走多少步？",
        "每天应该睡多久？",
        "如何科学减重？",
        "睡不着怎么办？",
        "吃什么补钙？",
        "最近总是没精神怎么办？",
        "天气太热怎么预防中暑？",
    ],
)
@pytest.mark.case_id("3-09")
def test_3_09_common_health_phrasings_are_accepted(
    client: TestClient,
    auth_headers: dict[str, str],
    question: str,
) -> None:
    """前端推荐问法和常见同义表达应被识别为健康问题。"""
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": question},
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["answer"]


@pytest.mark.case_id("3-12")
def test_3_12_health_follow_up_can_use_session_context(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    """已建立健康会话后，无主题词的自然追问也应被接受。"""
    first = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "最近睡眠质量不好怎么办？"},
    )
    assert first.status_code == 200, first.text

    follow_up = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={
            "question": "那具体应该怎么做？",
            "session_id": first.json()["session_id"],
        },
    )

    assert follow_up.status_code == 200, follow_up.text


@pytest.mark.parametrize(
    "question",
    [
        "今天股票行情怎么样？",
        "帮我写一段 Python 代码",
        "帮我写一个健康管理 Python 程序",
    ],
)
@pytest.mark.case_id("3-13")
def test_3_13_explicit_non_health_topics_are_rejected(
    client: TestClient,
    auth_headers: dict[str, str],
    question: str,
) -> None:
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": question},
    )

    assert resp.status_code == 400
    assert resp.json()["detail"] == "请输入健康相关问题"


@pytest.mark.case_id("3-10")
def test_3_10_chat_timestamps_include_utc_timezone(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    """SQLite 返回无时区时间时，API 仍应明确标记为 UTC。"""
    resp = client.post(
        f"{API_PREFIX}/chat/ask",
        headers=auth_headers,
        json={"question": "每天应该睡多久？"},
    )

    assert resp.status_code == 200, resp.text
    timestamps = [message["timestamp"] for message in resp.json()["messages"]]
    assert timestamps
    assert all(timestamp.endswith("Z") or timestamp.endswith("+00:00") for timestamp in timestamps)


@pytest.mark.case_id("3-11")
def test_3_11_llm_unavailable_uses_local_health_fallback(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    """上游模型限流或不可用时，问答应返回本地基础建议而不是 503。"""
    with patch(
        "app.services.chat_service.LLMService.chat_completion",
        new=AsyncMock(
            side_effect=HTTPException(
                status_code=503,
                detail=AI_UNAVAILABLE_MSG,
            )
        ),
    ):
        resp = client.post(
            f"{API_PREFIX}/chat/ask",
            headers=auth_headers,
            json={"question": "每天应该睡多久？"},
        )

    assert resp.status_code == 200, resp.text
    assert "本地基础建议" in resp.json()["answer"]
    assert resp.json()["answer_source"] == "fallback"
    assistant_messages = [
        message for message in resp.json()["messages"] if message["role"] == "assistant"
    ]
    assert assistant_messages[-1]["source"] == "fallback"
    assert AI_UNAVAILABLE_MSG not in resp.json()["answer"]


@pytest.mark.case_id("3-15")
def test_3_15_glm_429_enables_cooldown_without_repeated_requests(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = LLMService()
    monkeypatch.setattr(service.settings, "llm_provider", "zhipu")
    monkeypatch.setattr(service.settings, "zhipu_api_key", "test-key")
    monkeypatch.setattr(service.settings, "llm_max_retries", 1)
    monkeypatch.setattr(service.settings, "llm_rate_limit_cooldown_seconds", 60)
    LLMService._cooldown_until = 0
    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        return httpx.Response(429, json={"error": {"code": "1302"}}, request=request)

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient
    with patch(
        "app.services.llm_service.httpx.AsyncClient",
        side_effect=lambda **kwargs: real_async_client(
            transport=transport,
            timeout=kwargs.get("timeout"),
        ),
    ):
        with pytest.raises(LLMUnavailableError) as first:
            asyncio.run(service.chat_completion([{"role": "user", "content": "如何睡好？"}]))
        with pytest.raises(LLMUnavailableError) as second:
            asyncio.run(service.chat_completion([{"role": "user", "content": "如何睡好？"}]))

    assert first.value.reason == "rate_limited"
    assert second.value.reason == "rate_limited"
    assert request_count == 1
    LLMService._cooldown_until = 0


@pytest.mark.case_id("3-16")
def test_3_16_glm_5xx_retries_once_then_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = LLMService()
    monkeypatch.setattr(service.settings, "llm_provider", "zhipu")
    monkeypatch.setattr(service.settings, "zhipu_api_key", "test-key")
    monkeypatch.setattr(service.settings, "llm_max_retries", 1)
    LLMService._cooldown_until = 0
    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        assert b'"thinking":{"type":"disabled"}' in request.content
        if request_count == 1:
            return httpx.Response(503, request=request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "正常回答"}}]},
            request=request,
        )

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient
    with patch(
        "app.services.llm_service.httpx.AsyncClient",
        side_effect=lambda **kwargs: real_async_client(
            transport=transport,
            timeout=kwargs.get("timeout"),
        ),
    ):
        answer = asyncio.run(
            service.chat_completion([{"role": "user", "content": "如何睡好？"}])
        )

    assert answer == "正常回答"
    assert request_count == 2
    assert service.last_source == "glm"
    assert service.last_degraded_reason is None


@pytest.mark.case_id("3-17")
def test_3_17_reasoning_only_response_has_specific_degraded_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = LLMService()
    monkeypatch.setattr(service.settings, "llm_provider", "zhipu")
    monkeypatch.setattr(service.settings, "zhipu_api_key", "test-key")
    monkeypatch.setattr(service.settings, "llm_max_retries", 0)
    LLMService._cooldown_until = 0

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "",
                            "reasoning_content": "推理 token 已耗尽",
                        }
                    }
                ]
            },
            request=request,
        )

    transport = httpx.MockTransport(handler)
    real_async_client = httpx.AsyncClient
    with patch(
        "app.services.llm_service.httpx.AsyncClient",
        side_effect=lambda **kwargs: real_async_client(
            transport=transport,
            timeout=kwargs.get("timeout"),
        ),
    ):
        with pytest.raises(LLMUnavailableError) as exc_info:
            asyncio.run(
                service.chat_completion([{"role": "user", "content": "如何睡好？"}])
            )

    assert exc_info.value.reason == "reasoning_exhausted"


@pytest.mark.case_id("3-18")
def test_3_18_chat_uses_current_dashboard_insight(
    client: TestClient,
    week_health_data: dict[str, str],
) -> None:
    insight_resp = client.post(
        f"{API_PREFIX}/dashboard/insights?days=7",
        headers=week_health_data,
    )
    assert insight_resp.status_code == 200, insight_resp.text

    completion = AsyncMock(return_value="建议结合近期趋势继续规律记录。")
    with patch(
        "app.services.chat_service.LLMService.chat_completion",
        new=completion,
    ):
        response = client.post(
            f"{API_PREFIX}/chat/ask",
            headers=week_health_data,
            json={"question": "结合我的近期数据，有什么需要注意？"},
        )

    assert response.status_code == 200, response.text
    messages = completion.await_args.args[0]
    system_prompt = messages[0]["content"]
    assert "统一健康洞察" in system_prompt
    assert insight_resp.json()["summary"] in system_prompt
