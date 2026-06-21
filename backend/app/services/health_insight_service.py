from __future__ import annotations

import hashlib
import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    ALERT_RULES,
    DASHBOARD_CHARTS,
    HEALTH_INSIGHT_SYSTEM_PROMPT,
)
from app.models.health_data import HealthData
from app.models.health_insight import HealthInsight
from app.models.user import User
from app.services.llm_service import LLMService, LLMUnavailableError

logger = logging.getLogger(__name__)

ALLOWED_TRENDS = {"rising", "falling", "stable", "unknown"}
ALLOWED_STATUSES = {"stable", "attention", "insufficient"}


class HealthInsightService:
    def __init__(self) -> None:
        self.llm = LLMService()

    @staticmethod
    def _records(
        db: Session,
        user_id: int,
        days: int,
    ) -> list[HealthData]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        return list(
            db.scalars(
                select(HealthData)
                .where(
                    HealthData.user_id == user_id,
                    HealthData.record_time >= since,
                )
                .order_by(HealthData.record_time.asc(), HealthData.id.asc())
            ).all()
        )

    @staticmethod
    def _fingerprint(records: list[HealthData]) -> str:
        payload = [
            (
                record.id,
                record.data_type,
                round(record.value, 6),
                record.unit,
                record.record_time.isoformat(),
                record.note,
            )
            for record in records
        ]
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @staticmethod
    def _trend(values: list[float]) -> str:
        if len(values) < 2:
            return "unknown"
        first, last = values[0], values[-1]
        scale = max(abs(first), 1.0)
        change_ratio = (last - first) / scale
        if change_ratio >= 0.03:
            return "rising"
        if change_ratio <= -0.03:
            return "falling"
        return "stable"

    @staticmethod
    def _trend_text(trend: str) -> str:
        return {
            "rising": "呈上升趋势",
            "falling": "呈下降趋势",
            "stable": "整体较平稳",
            "unknown": "记录较少，暂时无法判断趋势",
        }[trend]

    def _fallback_metrics(self, records: list[HealthData]) -> list[dict]:
        grouped: dict[str, list[HealthData]] = defaultdict(list)
        for record in records:
            grouped[record.data_type].append(record)

        metrics = []
        for data_type, items in grouped.items():
            cfg = DASHBOARD_CHARTS.get(
                data_type,
                {"label": data_type, "unit": items[-1].unit},
            )
            values = [item.value for item in items]
            latest = items[-1]
            trend = self._trend(values)
            rule = ALERT_RULES.get(data_type)
            status_value = (
                "attention"
                if rule and rule(latest.value)
                else ("insufficient" if len(values) < 2 else "stable")
            )
            analysis = (
                f"近 {len(values)} 条{cfg['label']}记录{self._trend_text(trend)}，"
                f"最新值为 {latest.value:g}{cfg['unit']}。"
            )
            if status_value == "attention":
                analysis += "该值达到系统关注阈值，建议复测并持续观察；如持续异常或伴有不适，请咨询专业医生。"
            elif status_value == "insufficient":
                analysis += "建议继续规律记录，以形成更可靠的趋势。"
            else:
                analysis += "建议保持当前健康习惯并继续记录。"
            metrics.append(
                {
                    "data_type": data_type,
                    "label": cfg["label"],
                    "latest_value": latest.value,
                    "unit": cfg["unit"],
                    "trend": trend,
                    "status": status_value,
                    "analysis": analysis,
                }
            )
        return metrics

    @staticmethod
    def _fallback_summary(metrics: list[dict]) -> str:
        attention = [metric["label"] for metric in metrics if metric["status"] == "attention"]
        insufficient = [
            metric["label"] for metric in metrics if metric["status"] == "insufficient"
        ]
        if attention:
            return (
                f"近 7 天数据中，{'、'.join(attention)}需要优先关注。"
                "建议复测、持续记录，并结合身体感受判断是否咨询专业医生。"
            )
        if insufficient and len(insufficient) == len(metrics):
            return "近期健康记录仍较少，暂不足以形成稳定趋势；建议继续规律记录各项指标。"
        return "近 7 天已记录指标整体较平稳，建议保持规律作息、适量运动并持续观察趋势。"

    def _prompt(
        self,
        user: User,
        records: list[HealthData],
        fallback_metrics: list[dict],
    ) -> str:
        profile = (
            f"性别: {user.gender or '未知'}；年龄: {user.age or '未知'}；"
            f"身高: {user.height_cm or '未知'}cm；病史备注: {user.medical_notes or '无'}"
        )
        lines = [
            (
                f"- {metric['data_type']}（{metric['label']}）: "
                f"最新 {metric['latest_value']:g}{metric['unit']}，"
                f"基础趋势 {metric['trend']}"
            )
            for metric in fallback_metrics
        ]
        cutoff = max(record.record_time for record in records).isoformat()
        return (
            f"用户档案: {profile}\n"
            f"数据截止时间: {cutoff}\n"
            "近 7 天指标摘要:\n"
            + "\n".join(lines)
        )

    def _normalize(
        self,
        raw_data: dict,
        fallback_metrics: list[dict],
    ) -> tuple[str, list[dict]]:
        fallback_by_type = {
            metric["data_type"]: metric for metric in fallback_metrics
        }
        raw_metrics = raw_data.get("metrics")
        raw_by_type = {
            str(metric.get("data_type")): metric
            for metric in raw_metrics
            if isinstance(metric, dict) and metric.get("data_type")
        } if isinstance(raw_metrics, list) else {}

        metrics = []
        for data_type, fallback in fallback_by_type.items():
            generated = raw_by_type.get(data_type, {})
            trend = generated.get("trend", fallback["trend"])
            status_value = generated.get("status", fallback["status"])
            if fallback["status"] == "attention":
                status_value = "attention"
            metrics.append(
                {
                    **fallback,
                    "trend": trend if trend in ALLOWED_TRENDS else fallback["trend"],
                    "status": (
                        status_value
                        if status_value in ALLOWED_STATUSES
                        else fallback["status"]
                    ),
                    "analysis": str(
                        generated.get("analysis") or fallback["analysis"]
                    ).strip(),
                }
            )
        summary = str(raw_data.get("summary") or self._fallback_summary(metrics)).strip()
        return summary, metrics

    async def generate(
        self,
        db: Session,
        user: User,
        *,
        days: int = 7,
        force: bool = False,
    ) -> HealthInsight:
        records = self._records(db, user.id, days)
        if not records:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请先录入健康数据",
            )

        fingerprint = self._fingerprint(records)
        if not force:
            cached = db.scalar(
                select(HealthInsight)
                .where(
                    HealthInsight.user_id == user.id,
                    HealthInsight.period_days == days,
                    HealthInsight.data_fingerprint == fingerprint,
                )
                .order_by(HealthInsight.created_at.desc())
            )
            if cached:
                return cached

        fallback_metrics = self._fallback_metrics(records)
        summary = self._fallback_summary(fallback_metrics)
        metrics = fallback_metrics
        source = "mock" if self.llm.settings.llm_provider.lower() == "mock" else "glm"
        degraded_reason = None

        try:
            raw = await self.llm.chat_completion(
                [
                    {"role": "system", "content": HEALTH_INSIGHT_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": self._prompt(user, records, fallback_metrics),
                    },
                ],
                temperature=0.3,
                max_tokens=1200,
            )
            parsed = self.llm.extract_json(raw)
            summary, metrics = self._normalize(parsed, fallback_metrics)
        except LLMUnavailableError as exc:
            source = "fallback"
            degraded_reason = exc.reason
            logger.warning("Health insight LLM unavailable; using rules: %s", exc.reason)
        except Exception:
            source = "fallback"
            degraded_reason = "invalid_response"
            logger.exception("Health insight generation failed; using rules")

        insight = HealthInsight(
            user_id=user.id,
            period_days=days,
            data_fingerprint=fingerprint,
            summary=summary,
            metrics_json=json.dumps(metrics, ensure_ascii=False),
            generation_source=source,
            model_name=self.llm.settings.zhipu_model if source == "glm" else None,
            degraded_reason=degraded_reason,
            data_cutoff_at=max(record.record_time for record in records),
        )
        db.add(insight)
        db.commit()
        db.refresh(insight)
        return insight

    def latest_current(
        self,
        db: Session,
        user_id: int,
        *,
        days: int = 7,
    ) -> HealthInsight | None:
        records = self._records(db, user_id, days)
        if not records:
            return None
        fingerprint = self._fingerprint(records)
        return db.scalar(
            select(HealthInsight)
            .where(
                HealthInsight.user_id == user_id,
                HealthInsight.period_days == days,
                HealthInsight.data_fingerprint == fingerprint,
            )
            .order_by(HealthInsight.created_at.desc())
        )

    def context_for_ai(self, db: Session, user_id: int, *, days: int = 7) -> str:
        insight = self.latest_current(db, user_id, days=days)
        if not insight:
            return "暂无与当前数据匹配的健康洞察快照"
        metric_lines = [
            f"- {metric['label']}: {metric['analysis']}"
            for metric in insight.metrics
        ]
        return (
            f"统一健康洞察（数据截止 {insight.data_cutoff_at.isoformat()}）:\n"
            f"总体总结: {insight.summary}\n"
            + "\n".join(metric_lines)
        )
