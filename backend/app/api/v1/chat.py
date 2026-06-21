from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.database import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatMessageOut,
    ChatSessionListResponse,
    ChatSessionOut,
)
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["智能问答"])
service = ChatService()


@router.post("/ask", response_model=ChatAskResponse, summary="提问健康问题")
async def ask(
    payload: ChatAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session, answer, answer_source = await service.ask(
        db,
        current_user,
        payload.question,
        payload.session_id,
    )
    session = service.get_session(db, current_user.id, session.id)
    return ChatAskResponse(
        session_id=session.id,
        answer=answer,
        answer_source=answer_source,
        disclaimer=service.disclaimer(),
        messages=[ChatMessageOut.model_validate(m) for m in session.messages],
    )


@router.get("/sessions", response_model=ChatSessionListResponse, summary="查看对话历史")
def list_sessions(
    keyword: str | None = Query(None, description="标题关键词"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = service.list_sessions(db, current_user.id, keyword, skip, limit)
    return ChatSessionListResponse(total=total, items=[ChatSessionOut.model_validate(s) for s in items])


@router.get("/sessions/{session_id}", response_model=ChatSessionOut)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_session(db, current_user.id, session_id)


@router.get("/sessions/{session_id}/search", response_model=list[ChatMessageOut], summary="关键词搜索消息")
def search_messages(
    session_id: int,
    keyword: str = Query(..., min_length=1, description="搜索关键词"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """在指定会话中按关键词搜索消息内容。"""
    session = service.get_session(db, current_user.id, session_id)
    messages = list(
        db.scalars(
            select(ChatMessage)
            .where(
                ChatMessage.session_id == session.id,
                ChatMessage.content.ilike(f"%{keyword}%"),
            )
            .order_by(ChatMessage.timestamp.asc())
        ).all()
    )
    return [ChatMessageOut.model_validate(m) for m in messages]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除对话会话")
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = service.get_session(db, current_user.id, session_id)
    service.delete_session(db, session)


@router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除单条消息")
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    message = db.scalar(
        select(ChatMessage)
        .join(ChatSession, ChatMessage.session_id == ChatSession.id)
        .where(ChatMessage.id == message_id, ChatSession.user_id == current_user.id)
    )
    if not message:
        raise HTTPException(status_code=404, detail="消息不存在")
    service.delete_message(db, message)
