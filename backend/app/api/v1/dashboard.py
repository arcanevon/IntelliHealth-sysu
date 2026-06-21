from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.health_data import DashboardOut, HealthInsightOut
from app.services.dashboard_service import DashboardService
from app.services.health_insight_service import HealthInsightService

router = APIRouter(prefix="/dashboard", tags=["健康数据看板"])
service = DashboardService()
insight_service = HealthInsightService()


@router.get("", response_model=DashboardOut, summary="获取看板图表数据")
def get_dashboard(
    days: int = Query(7, ge=1, le=90, description="统计近 N 天"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.build(db, current_user.id, days=days)


@router.post(
    "/insights",
    response_model=HealthInsightOut,
    summary="生成或复用健康数据 AI 洞察",
)
async def generate_dashboard_insight(
    days: int = Query(7, ge=1, le=30),
    force: bool = Query(False, description="忽略数据指纹缓存并重新生成"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await insight_service.generate(
        db,
        current_user,
        days=days,
        force=force,
    )
