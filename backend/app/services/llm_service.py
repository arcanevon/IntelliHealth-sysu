import asyncio
import json
import logging
import re
import time
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.constants import AI_UNAVAILABLE_MSG

logger = logging.getLogger(__name__)


class LLMUnavailableError(HTTPException):
    def __init__(self, reason: str, *, retry_after: float | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=AI_UNAVAILABLE_MSG,
        )
        self.reason = reason
        self.retry_after = retry_after


class LLMService:
    _cooldown_until = 0.0

    def __init__(self) -> None:
        self.settings = get_settings()
        self.last_source = "mock" if self._use_mock() else "glm"
        self.last_degraded_reason: str | None = None

    def _use_mock(self) -> bool:
        return self.settings.llm_provider.lower() == "mock"

    def _headers(self) -> dict[str, str]:
        if not self.settings.zhipu_api_key:
            raise LLMUnavailableError("config_missing")
        return {
            "Authorization": f"Bearer {self.settings.zhipu_api_key}",
            "Content-Type": "application/json",
        }

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        if self._use_mock():
            self.last_source = "mock"
            self.last_degraded_reason = None
            return self._mock_completion(messages)

        now = time.monotonic()
        if now < type(self)._cooldown_until:
            self.last_degraded_reason = "rate_limited"
            raise LLMUnavailableError(
                "rate_limited",
                retry_after=type(self)._cooldown_until - now,
            )

        url = f"{self.settings.zhipu_base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.zhipu_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "thinking": {
                "type": "enabled" if self.settings.llm_thinking_enabled else "disabled"
            },
        }
        max_retries = max(0, self.settings.llm_max_retries)
        try:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                for attempt in range(max_retries + 1):
                    try:
                        response = await client.post(url, headers=self._headers(), json=payload)
                    except httpx.TimeoutException:
                        self.last_degraded_reason = "timeout"
                        raise LLMUnavailableError("timeout") from None
                    except httpx.HTTPError:
                        self.last_degraded_reason = "network_error"
                        raise LLMUnavailableError("network_error") from None

                    if response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
                        retry_after = self._retry_after_seconds(response)
                        if (
                            attempt < max_retries
                            and retry_after is not None
                            and retry_after <= 3
                        ):
                            await asyncio.sleep(max(0, retry_after))
                            continue
                        cooldown = max(
                            float(self.settings.llm_rate_limit_cooldown_seconds),
                            retry_after or 0,
                        )
                        type(self)._cooldown_until = time.monotonic() + cooldown
                        self.last_degraded_reason = "rate_limited"
                        logger.warning("LLM provider rate limited; cooldown enabled")
                        raise LLMUnavailableError("rate_limited", retry_after=cooldown)

                    if response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN):
                        self.last_degraded_reason = "auth_failed"
                        logger.error("LLM provider authentication failed")
                        raise LLMUnavailableError("auth_failed")

                    if response.status_code >= 500:
                        if attempt < max_retries:
                            await asyncio.sleep(0.25 * (2**attempt))
                            continue
                        self.last_degraded_reason = "provider_unavailable"
                        raise LLMUnavailableError("provider_unavailable")

                    if response.status_code >= 400:
                        self.last_degraded_reason = "provider_rejected"
                        raise LLMUnavailableError("provider_rejected")

                    try:
                        message = response.json()["choices"][0]["message"]
                        content = message["content"]
                    except (KeyError, IndexError, TypeError, ValueError):
                        self.last_degraded_reason = "invalid_response"
                        raise LLMUnavailableError("invalid_response") from None
                    if not isinstance(content, str) or not content.strip():
                        reasoning = message.get("reasoning_content")
                        reason = (
                            "reasoning_exhausted"
                            if isinstance(reasoning, str) and reasoning.strip()
                            else "invalid_response"
                        )
                        self.last_degraded_reason = reason
                        raise LLMUnavailableError(reason)
                    self.last_source = "glm"
                    self.last_degraded_reason = None
                    return content.strip()
        except HTTPException:
            raise
        except Exception:
            logger.exception("LLM API call failed")
            self.last_degraded_reason = "provider_unavailable"
            raise LLMUnavailableError("provider_unavailable") from None

    @staticmethod
    def _retry_after_seconds(response: httpx.Response) -> float | None:
        raw = response.headers.get("Retry-After")
        if not raw:
            return None
        try:
            return max(0.0, float(raw))
        except ValueError:
            return None

    @staticmethod
    def _mock_completion(messages: list[dict[str, str]]) -> str:
        system_text = "\n".join(msg["content"] for msg in messages if msg.get("role") == "system")
        if "HEALTH_INSIGHT_JSON" in system_text:
            user_text = "\n".join(
                msg["content"] for msg in messages if msg.get("role") == "user"
            )
            metrics = []
            for data_type in (
                "weight",
                "blood_pressure_systolic",
                "blood_pressure_diastolic",
                "heart_rate",
                "sleep_hours",
                "steps",
            ):
                if data_type in user_text:
                    metrics.append(
                        {
                            "data_type": data_type,
                            "trend": "stable",
                            "status": "stable",
                            "analysis": "近期记录整体较平稳，建议保持当前习惯并继续规律记录。",
                        }
                    )
            return json.dumps(
                {
                    "summary": "近期已记录指标整体较平稳，建议保持规律作息、适量运动并持续观察。",
                    "metrics": metrics,
                },
                ensure_ascii=False,
            )
        if "必须严格返回 JSON" in system_text:
            return json.dumps(
                {
                    "title": "Mock 个性化健康计划",
                    "summary": "基于近期健康数据，建议保持规律作息、适量运动和持续记录。",
                    "plan_content": (
                        "这是 Mock 演示模式生成的健康计划。请每天记录核心健康指标，"
                        "保持低盐饮食，每周进行 3 次中等强度运动，并关注睡眠质量变化。"
                    ),
                    "diet_advice": [
                        "每天保证三餐规律，优先选择清淡、低盐、高纤维食物。",
                        "减少油炸食品和含糖饮料摄入，晚餐避免过饱。",
                    ],
                    "exercise_plan": [
                        "每周完成 3 次 30 分钟轻中强度运动，如快走、慢跑或骑行。",
                        "久坐超过 1 小时后起身活动 5 分钟。",
                    ],
                    "sleep_plan": [
                        "固定入睡和起床时间，睡前 1 小时减少电子屏幕使用。",
                        "如果连续多日睡眠不足 6 小时，优先调整晚间作息。",
                    ],
                    "tasks": [
                        {
                            "task_name": "记录每日健康指标",
                            "task_type": "other",
                            "description": "每天记录体重、血压、心率、睡眠和步数。",
                            "due_date": "2026-06-01",
                        },
                        {
                            "task_name": "完成三次轻中强度运动",
                            "task_type": "exercise",
                            "description": "每次 30 分钟，优先选择快走、慢跑或骑行。",
                            "due_date": "2026-06-03",
                        },
                    ],
                },
                ensure_ascii=False,
            )

        question = next((msg["content"] for msg in reversed(messages) if msg.get("role") == "user"), "")
        q = question[:80]
        if any(
            k in question
            for k in (
                "睡眠",
                "睡觉",
                "睡多久",
                "睡不着",
                "睡不好",
                "入睡",
                "失眠",
                "作息",
                "休息",
                "没精神",
                "乏力",
            )
        ):
            return (
                f"【Mock 演示】关于“{q}”：建议固定入睡和起床时间，睡前 1 小时减少电子屏幕使用，"
                "白天保持适度活动。可结合近期睡眠记录观察变化；若长期睡眠不足或伴随明显不适，请及时就医。"
            )
        if any(k in question for k in ("血压", "心率", "血糖")):
            return (
                f"【Mock 演示】关于“{q}”：建议低盐饮食、规律作息，并持续记录相关指标观察趋势。"
                "单次偏高不必过度紧张，但若持续异常或伴有头晕胸闷等症状，请及时咨询专业医生。"
            )
        if any(k in question for k in ("补钙", "缺钙", "维生素", "蛋白质", "膳食纤维", "叶酸")):
            return (
                f"【Mock 演示】关于“{q}”：建议优先通过均衡饮食补充营养。"
                "例如钙可从奶制品、豆制品和深绿色蔬菜中获取，并配合适量日照和运动。"
                "如怀疑明显缺乏或考虑长期服用补充剂，建议先咨询医生并结合检查结果。"
            )
        if any(
            k in question
            for k in (
                "运动",
                "锻炼",
                "步数",
                "走路",
                "步行",
                "走多少步",
                "减肥",
                "减重",
                "瘦身",
                "健身",
                "有氧",
                "体脂",
            )
        ):
            return (
                f"【Mock 演示】关于“{q}”：建议从低强度活动开始，如每天步行 30 分钟，"
                "逐步增加运动量，配合均衡饮食。运动前如有基础疾病，请先咨询医生。"
            )
        return (
            f"【Mock 演示】关于“{q}”：建议先结合近期健康数据观察趋势，"
            "保持规律作息、均衡饮食和适量运动；如出现明显不适或指标持续异常，请及时咨询专业医生。"
        )

    @classmethod
    def local_fallback_completion(cls, messages: list[dict[str, str]]) -> str:
        answer = cls._mock_completion(messages).replace("【Mock 演示】", "", 1)
        return f"【本地基础建议】AI 服务当前繁忙，以下内容为通用健康参考。\n\n{answer}"

    @staticmethod
    def extract_json(text: str) -> dict[str, Any]:
        text = text.strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if fence:
            text = fence.group(1)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start, end = text.find("{"), text.rfind("}")
            if start >= 0 and end > start:
                return json.loads(text[start : end + 1])
            raise
