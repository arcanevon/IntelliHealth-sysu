from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.alert import AlertListResponse, AlertOut, AlertStatsOut
from app.services.alert_service import AlertService

router = APIRouter(prefix="/alerts", tags=["报警管理"])
service = AlertService()


@router.get("", response_model=AlertListResponse, summary="查询报警列表")
def list_alerts(
    is_read: bool | None = None,
    alert_level: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = service.list_alerts(
        db, current_user.id, is_read=is_read, alert_level=alert_level, skip=skip, limit=limit
    )
    return AlertListResponse(total=total, items=items)


@router.get("/stats", response_model=AlertStatsOut, summary="报警统计")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_stats(db, current_user.id)


@router.put("/read-all", summary="全部标记为已读")
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    count = service.mark_all_as_read(db, current_user.id)
    return {"marked_count": count}


@router.put("/{alert_id}/read", response_model=AlertOut, summary="标记报警为已读")
def mark_as_read(
    alert_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.mark_as_read(db, current_user.id, alert_id)
