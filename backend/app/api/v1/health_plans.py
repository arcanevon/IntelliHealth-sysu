from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.health_plan import HealthPlan, HealthTask
from app.models.user import User
from app.schemas.health_plan import HealthPlanListResponse, HealthPlanOut, HealthTaskOut, TaskStatusUpdate
from app.services.health_plan_service import HealthPlanService

router = APIRouter(prefix="/health-plans", tags=["智能健康计划生成"])
service = HealthPlanService()


@router.post("/generate", response_model=HealthPlanOut, status_code=status.HTTP_201_CREATED, summary="生成个性化健康计划")
async def generate_plan(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await service.generate(db, current_user)


@router.get("", response_model=HealthPlanListResponse, summary="查看历史健康计划")
def list_plans(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = service.list_plans(db, current_user.id, skip, limit)
    return HealthPlanListResponse(total=total, items=items)


@router.get("/{plan_id}", response_model=HealthPlanOut)
def get_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_plan(db, plan_id, current_user.id)


@router.patch("/tasks/{task_id}", response_model=HealthTaskOut, summary="标记任务完成状态")
def update_task(
    task_id: int,
    payload: TaskStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = db.scalar(
        select(HealthTask)
        .join(HealthPlan, HealthTask.plan_id == HealthPlan.id)
        .where(HealthTask.id == task_id, HealthPlan.user_id == current_user.id)
    )
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return service.update_task_status(db, task, payload.status)
