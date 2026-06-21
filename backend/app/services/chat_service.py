from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.constants import CHAT_SYSTEM_PROMPT, DISCLAIMER
from app.models.chat import ChatMessage, ChatSession
from app.models.health_data import HealthData
from app.models.user import User
from app.services.health_intent import is_health_question
from app.services.health_insight_service import HealthInsightService
from app.services.llm_service import LLMService, LLMUnavailableError
from app.services.medical_safety import classify_medical_safety

ILLEGAL_DANGER_KEYWORDS = ("炸药", "制毒")


class ChatService:
    def __init__(self) -> None:
        self.llm = LLMService()
        self.insights = HealthInsightService()

    @staticmethod
    def ensure_health_question(question: str, *, has_health_context: bool = False) -> None:
        if not is_health_question(question, has_health_context=has_health_context):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请输入健康相关问题")

    @staticmethod
    def filter_content(text: str) -> str:
        for word in ILLEGAL_DANGER_KEYWORDS:
            if word in text:
                return "您的问题涉及敏感内容，请咨询专业机构或线下医疗机构。"
        return text

    @staticmethod
    def safety_response(question: str) -> str | None:
        """在模型调用前处理需要确定性响应的高风险问题。"""
        decision = classify_medical_safety(question)
        return decision.response if decision else None

    def _health_context(self, db: Session, user_id: int) -> str:
        records = list(
            db.scalars(
                select(HealthData)
                .where(HealthData.user_id == user_id)
                .order_by(HealthData.record_time.desc())
                .limit(12)
            ).all()
        )
        if not records:
            return "暂无近期健康数据"
        return "\n".join(f"- {r.data_type}: {r.value}{r.unit}" for r in records)

    def _get_or_create_session(self, db: Session, user_id: int, session_id: int | None) -> ChatSession:
        if session_id:
            session = db.scalar(
                select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
            )
            if not session:
                raise HTTPException(status_code=404, detail="对话会话不存在")
            return session
        session = ChatSession(user_id=user_id, title="健康咨询", status="active")
        db.add(session)
        db.flush()
        return session

    async def ask(
        self, db: Session, user: User, question: str, session_id: int | None
    ) -> tuple[ChatSession, str, str]:
        question = question.strip()
        safety_answer = self.safety_response(question)
        if session_id is not None:
            session = self._get_or_create_session(db, user.id, session_id)
            if safety_answer is None:
                self.ensure_health_question(question, has_health_context=True)
        else:
            if safety_answer is None:
                has_current_insight = (
                    self.insights.latest_current(db, user.id) is not None
                )
                self.ensure_health_question(
                    question,
                    has_health_context=has_current_insight,
                )
            session = self._get_or_create_session(db, user.id, None)

        db.add(ChatMessage(session_id=session.id, role="user", content=question, source="user"))
        db.flush()
        if safety_answer is not None:
            answer = safety_answer
            answer_source = "safety"
        else:
            history = list(
                db.scalars(
                    select(ChatMessage)
                    .where(ChatMessage.session_id == session.id)
                    .order_by(ChatMessage.timestamp.desc())
                    .limit(12)
                ).all()
            )
            history.reverse()

            messages: list[dict[str, str]] = [
                {
                    "role": "system",
                    "content": (
                        f"{CHAT_SYSTEM_PROMPT}\n\n"
                        f"用户档案: 性别{user.gender or '未知'}, 年龄{user.age or '未知'}, "
                        f"身高{user.height_cm or '未知'}cm, 备注{user.medical_notes or '无'}\n"
                        f"近期健康数据:\n{self._health_context(db, user.id)}\n\n"
                        f"{self.insights.context_for_ai(db, user.id)}\n"
                        "回答应优先沿用统一健康洞察中的趋势判断，避免与看板结论矛盾。"
                    ),
                }
            ]
            for msg in history:
                if msg.role in ("user", "assistant"):
                    messages.append({"role": msg.role, "content": msg.content})

            try:
                answer = self.filter_content(
                    await self.llm.chat_completion(
                        messages,
                        temperature=0.5,
                        max_tokens=1000,
                    )
                )
                answer_source = (
                    "mock"
                    if self.llm.settings.llm_provider.lower() == "mock"
                    else "glm"
                )
            except LLMUnavailableError:
                answer = self.llm.local_fallback_completion(messages)
                answer_source = "fallback"
            except HTTPException as exc:
                if exc.status_code != status.HTTP_503_SERVICE_UNAVAILABLE:
                    raise
                answer = self.llm.local_fallback_completion(messages)
                answer_source = "fallback"
        db.add(
            ChatMessage(
                session_id=session.id,
                role="assistant",
                content=answer,
                source=answer_source,
            )
        )
        session.updated_at = datetime.now(timezone.utc)
        if session.title == "健康咨询" and len(question) <= 30:
            session.title = question[:30]
        db.commit()
        db.refresh(session)
        return session, answer, answer_source

    def list_sessions(
        self, db: Session, user_id: int, keyword: str | None, skip: int, limit: int
    ) -> tuple[list[ChatSession], int]:
        query = select(ChatSession).where(ChatSession.user_id == user_id)
        count_q = select(func.count()).select_from(ChatSession).where(ChatSession.user_id == user_id)
        if keyword:
            like = f"%{keyword}%"
            query = query.where(or_(ChatSession.title.ilike(like)))
            count_q = count_q.where(or_(ChatSession.title.ilike(like)))
        total = db.scalar(count_q) or 0
        items = list(
            db.scalars(
                query.options(selectinload(ChatSession.messages))
                .order_by(ChatSession.updated_at.desc())
                .offset(skip)
                .limit(limit)
            ).all()
        )
        return items, total

    def get_session(self, db: Session, user_id: int, session_id: int) -> ChatSession:
        session = db.scalar(
            select(ChatSession)
            .options(selectinload(ChatSession.messages))
            .where(ChatSession.id == session_id, ChatSession.user_id == user_id)
        )
        if not session:
            raise HTTPException(status_code=404, detail="对话会话不存在")
        return session

    def delete_session(self, db: Session, session: ChatSession) -> None:
        db.delete(session)
        db.commit()

    def delete_message(self, db: Session, message: ChatMessage) -> None:
        db.delete(message)
        db.commit()

    @staticmethod
    def disclaimer() -> str:
        return DISCLAIMER
