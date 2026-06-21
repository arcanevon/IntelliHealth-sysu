import json
import logging
import re
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import HEALTH_TASK_TYPES, PLAN_SYSTEM_PROMPT
from app.models.health_data import HealthData
from app.models.health_plan import HealthPlan, HealthTask
from app.models.user import User
from app.services.health_insight_service import HealthInsightService
from app.services.llm_service import LLMService, LLMUnavailableError

logger = logging.getLogger(__name__)


class HealthPlanService:
    def __init__(self) -> None:
        self.llm = LLMService()
        self.insights = HealthInsightService()

    @staticmethod
    def _json_list(data: dict, key: str) -> str:
        value = data.get(key, [])
        if not isinstance(value, list):
            value = []
        return json.dumps([str(item) for item in value], ensure_ascii=False)

    @staticmethod
    def _parse_due_date(value: object) -> date | None:
        if not value:
            return None
        text = str(value).strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None

    @staticmethod
    def _sentences(text: str) -> list[str]:
        parts = re.split(r"[\n。；;]+", text)
        return [part.strip(" -*\t\r") for part in parts if part.strip(" -*\t\r")]

    @staticmethod
    def _clean_fragment(text: str) -> str:
        cleaned = (
            str(text)
            .replace("\\n", "\n")
            .replace('\\"', '"')
            .strip(" \t\r\n\",{}[]")
        )
        cleaned = re.sub(
            r'^"(title|summary|plan_content|diet_advice|exercise_plan|sleep_plan|tasks)"\s*:\s*',
            "",
            cleaned,
        )
        cleaned = re.sub(
            r"^(title|summary|plan_content|diet_advice|exercise_plan|sleep_plan|tasks)\s*:\s*",
            "",
            cleaned,
        )
        return cleaned.strip()

    def _extract_string_field(self, raw: str, field: str) -> str | None:
        pattern = rf'"{field}"\s*:\s*"((?:\\.|[^"\\])*)"'
        match = re.search(pattern, raw, flags=re.S)
        if not match:
            return None
        return self._clean_fragment(match.group(1))

    def _extract_array_field(self, raw: str, field: str) -> list[str]:
        pattern = rf'"{field}"\s*:\s*\[(.*?)\]'
        match = re.search(pattern, raw, flags=re.S)
        if not match:
            return []
        items = re.findall(r'"((?:\\.|[^"\\])*)"', match.group(1))
        return [self._clean_fragment(item) for item in items if self._clean_fragment(item)]

    def _structured_fallback_from_raw(self, raw: str) -> dict:
        return {
            "title": self._extract_string_field(raw, "title"),
            "summary": self._extract_string_field(raw, "summary"),
            "plan_content": self._extract_string_field(raw, "plan_content"),
            "diet_advice": self._extract_array_field(raw, "diet_advice"),
            "exercise_plan": self._extract_array_field(raw, "exercise_plan"),
            "sleep_plan": self._extract_array_field(raw, "sleep_plan"),
            "tasks": [],
        }

    def _fallback_plan_data(self, raw: str) -> dict:
        structured = self._structured_fallback_from_raw(raw)
        cleaned_raw = self._clean_fragment(raw)
        sentences = self._sentences(cleaned_raw)
        diet = [s for s in sentences if any(k in s for k in ("饮食", "清淡", "盐", "蔬菜", "蛋白", "晚餐", "水果"))]
        exercise = [s for s in sentences if any(k in s for k in ("运动", "步行", "步数", "快走", "慢跑", "锻炼", "活动"))]
        sleep = [s for s in sentences if any(k in s for k in ("睡眠", "作息", "入睡", "起床", "休息"))]

        if structured["diet_advice"]:
            diet = structured["diet_advice"]
        if structured["exercise_plan"]:
            exercise = structured["exercise_plan"]
        if structured["sleep_plan"]:
            sleep = structured["sleep_plan"]

        if not diet:
            diet = ["保持清淡饮食，减少高盐高油食物摄入。", "三餐规律，适当增加蔬菜和优质蛋白。"]
        if not exercise:
            exercise = ["从低强度活动开始，如每天步行 30 分钟。", "久坐 1 小时后起身活动 5 分钟。"]
        if not sleep:
            sleep = ["固定入睡和起床时间，逐步稳定作息。", "睡前 1 小时减少电子屏幕使用。"]

        summary = structured["summary"] or (
            sentences[0] if sentences else "结合近期健康数据，建议优先调整作息、饮食和活动量。"
        )
        plan_content = structured["plan_content"] or cleaned_raw
        due_date = (datetime.now(timezone.utc).date() + timedelta(days=7)).isoformat()
        return {
            "title": structured["title"] or "个性化健康计划",
            "summary": summary,
            "plan_content": plan_content,
            "diet_advice": diet[:3],
            "exercise_plan": exercise[:3],
            "sleep_plan": sleep[:3],
            "tasks": [
                {
                    "task_name": "执行饮食调整",
                    "task_type": "diet",
                    "description": diet[0],
                    "due_date": due_date,
                },
                {
                    "task_name": "完成本周运动安排",
                    "task_type": "exercise",
                    "description": exercise[0],
                    "due_date": due_date,
                },
                {
                    "task_name": "改善睡眠作息",
                    "task_type": "sleep",
                    "description": sleep[0],
                    "due_date": due_date,
                },
            ],
        }

    def _normalize_plan_data(self, data: dict, raw: str) -> dict:
        if not isinstance(data, dict):
            data = {}
        fallback = self._fallback_plan_data(raw)
        merged = {
            "title": self._clean_fragment(data.get("title") or fallback["title"] or "个性化健康计划"),
            "summary": self._clean_fragment(
                data.get("summary") or fallback["summary"] or "结合近期健康数据生成的健康计划。"
            ),
            "plan_content": self._clean_fragment(data.get("plan_content") or fallback["plan_content"] or raw),
            "diet_advice": data.get("diet_advice") if isinstance(data.get("diet_advice"), list) else [],
            "exercise_plan": data.get("exercise_plan") if isinstance(data.get("exercise_plan"), list) else [],
            "sleep_plan": data.get("sleep_plan") if isinstance(data.get("sleep_plan"), list) else [],
            "tasks": data.get("tasks") if isinstance(data.get("tasks"), list) else [],
        }
        if not (merged["diet_advice"] and merged["exercise_plan"] and merged["sleep_plan"]):
            for key in ("diet_advice", "exercise_plan", "sleep_plan"):
                if not merged[key]:
                    merged[key] = fallback[key]
        if not merged["tasks"]:
            merged["tasks"] = fallback["tasks"]
        merged["diet_advice"] = [
            self._clean_fragment(item) for item in merged["diet_advice"] if self._clean_fragment(item)
        ]
        merged["exercise_plan"] = [
            self._clean_fragment(item) for item in merged["exercise_plan"] if self._clean_fragment(item)
        ]
        merged["sleep_plan"] = [
            self._clean_fragment(item) for item in merged["sleep_plan"] if self._clean_fragment(item)
        ]
        normalized_tasks = []
        for task in merged["tasks"]:
            if not isinstance(task, dict):
                continue
            task_type = self._clean_fragment(task.get("task_type") or "other")
            normalized_tasks.append(
                {
                    "task_name": self._clean_fragment(task.get("task_name") or "健康任务"),
                    "task_type": task_type if task_type in HEALTH_TASK_TYPES else "other",
                    "description": task.get("description"),
                    "due_date": task.get("due_date"),
                }
            )
        merged["tasks"] = normalized_tasks or fallback["tasks"]
        return merged

    def _recent_summary(self, db: Session, user_id: int, days: int = 7) -> str:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        records = list(
            db.scalars(
                select(HealthData)
                .where(HealthData.user_id == user_id, HealthData.record_time >= since)
                .order_by(HealthData.record_time.desc())
            ).all()
        )
        if not records:
            return "近7天暂无健康记录"
        return "\n".join(f"- {r.data_type}: {r.value}{r.unit} @ {r.record_time.isoformat()}" for r in records[:50])

    async def generate(self, db: Session, user: User) -> HealthPlan:
        count = db.scalar(select(func.count()).select_from(HealthData).where(HealthData.user_id == user.id)) or 0
        if count == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请先录入健康数据")

        profile = (
            f"姓名: {user.full_name or user.username}\n"
            f"性别: {user.gender or '未知'}\n"
            f"年龄: {user.age or '未知'}\n"
            f"身高: {user.height_cm or '未知'} cm\n"
            f"病史备注: {user.medical_notes or '无'}"
        )
        recent_summary = self._recent_summary(db, user.id)
        insight_context = self.insights.context_for_ai(db, user.id)
        prompt = (
            f"用户档案:\n{profile}\n\n"
            f"近一周健康数据:\n{recent_summary}\n\n"
            f"{insight_context}\n\n"
            "健康计划应与统一健康洞察保持一致；如原始数据与洞察冲突，以原始数据为准。"
        )
        generation_source = "mock" if self.llm.settings.llm_provider.lower() == "mock" else "glm"
        degraded_reason = None

        try:
            raw = await self.llm.chat_completion(
                [{"role": "system", "content": PLAN_SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                temperature=0.5,
                max_tokens=1400,
            )
            generation_source = (
                "mock"
                if self.llm.settings.llm_provider.lower() == "mock"
                else "glm"
            )
        except LLMUnavailableError as exc:
            generation_source = "fallback"
            degraded_reason = exc.reason
            logger.warning("Health plan LLM unavailable; generating a basic fallback plan: %s", exc.reason)
            raw = (
                "AI 服务当前繁忙，已根据现有健康数据生成基础健康计划。"
                "饮食保持清淡、规律和均衡；从低强度运动开始并逐步增加活动量；"
                "固定入睡和起床时间，持续记录健康指标。"
            )
        except HTTPException as exc:
            if exc.status_code != status.HTTP_503_SERVICE_UNAVAILABLE:
                raise
            generation_source = "fallback"
            degraded_reason = "provider_unavailable"
            logger.warning("Health plan LLM unavailable; generating a basic fallback plan")
            raw = (
                "AI 服务当前繁忙，已根据现有健康数据生成基础健康计划。"
                "饮食保持清淡、规律和均衡；从低强度运动开始并逐步增加活动量；"
                "固定入睡和起床时间，持续记录健康指标。"
            )
        except Exception:
            generation_source = "fallback"
            degraded_reason = "provider_unavailable"
            logger.exception("Health plan generation failed; using a basic fallback plan")
            raw = (
                "AI 服务当前繁忙，已根据现有健康数据生成基础健康计划。"
                "饮食保持清淡、规律和均衡；从低强度运动开始并逐步增加活动量；"
                "固定入睡和起床时间，持续记录健康指标。"
            )

        try:
            data = self.llm.extract_json(raw)
        except Exception:
            logger.warning("Health plan JSON parse failed, falling back to text normalization")
            data = self._fallback_plan_data(raw)

        data = self._normalize_plan_data(data, raw)

        plan = HealthPlan(
            user_id=user.id,
            title=data.get("title", "个性化健康计划"),
            plan_content=data.get("plan_content", raw),
            summary=data.get("summary"),
            diet_advice_json=self._json_list(data, "diet_advice"),
            exercise_plan_json=self._json_list(data, "exercise_plan"),
            sleep_plan_json=self._json_list(data, "sleep_plan"),
            generation_source=generation_source,
            model_name=self.llm.settings.zhipu_model if generation_source == "glm" else None,
            degraded_reason=degraded_reason,
        )
        db.add(plan)
        db.flush()

        for task_data in data.get("tasks", []):
            if not isinstance(task_data, dict):
                continue
            due_date = self._parse_due_date(task_data.get("due_date"))
            task_type = self._clean_fragment(task_data.get("task_type") or "other")
            db.add(
                HealthTask(
                    plan_id=plan.id,
                    task_name=self._clean_fragment(task_data.get("task_name") or "健康任务"),
                    task_type=task_type if task_type in HEALTH_TASK_TYPES else "other",
                    description=task_data.get("description"),
                    status="pending",
                    due_date=due_date,
                )
            )
        db.commit()
        return self.get_plan(db, plan.id, user.id)

    def get_plan(self, db: Session, plan_id: int, user_id: int) -> HealthPlan:
        plan = db.scalar(
            select(HealthPlan)
            .options(selectinload(HealthPlan.tasks))
            .where(HealthPlan.id == plan_id, HealthPlan.user_id == user_id)
        )
        if not plan:
            raise HTTPException(status_code=404, detail="健康计划不存在")
        return plan

    def list_plans(self, db: Session, user_id: int, skip: int, limit: int) -> tuple[list[HealthPlan], int]:
        total = db.scalar(select(func.count()).select_from(HealthPlan).where(HealthPlan.user_id == user_id)) or 0
        items = list(
            db.scalars(
                select(HealthPlan)
                .options(selectinload(HealthPlan.tasks))
                .where(HealthPlan.user_id == user_id)
                .order_by(HealthPlan.created_at.desc())
                .offset(skip)
                .limit(limit)
            ).all()
        )
        return items, total

    def update_task_status(self, db: Session, task: HealthTask, status_value: str) -> HealthTask:
        allowed = {"pending", "in_progress", "completed", "overdue"}
        if status_value not in allowed:
            raise HTTPException(status_code=400, detail=f"状态必须是: {', '.join(allowed)}")
        task.status = status_value
        if status_value == "completed":
            task.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task
