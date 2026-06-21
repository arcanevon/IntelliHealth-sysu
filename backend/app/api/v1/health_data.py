import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.health_data import HealthData
from app.models.user import User
from app.schemas.health_data import (
    HealthDataCreate,
    HealthDataBatchCreate,
    HealthDataBatchOut,
    HealthDataListResponse,
    HealthDataOut,
    HealthDataUpdate,
    ImportResult,
)
from app.services.health_data_service import HealthDataService

router = APIRouter(prefix="/health-data", tags=["健康数据管理"])
service = HealthDataService()


@router.post("", response_model=HealthDataOut, status_code=status.HTTP_201_CREATED, summary="手动录入健康数据")
def create_record(
    payload: HealthDataCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.create(db, current_user.id, payload)


@router.post(
    "/batch",
    response_model=HealthDataBatchOut,
    status_code=status.HTTP_201_CREATED,
    summary="原子批量录入健康数据",
)
def create_records_batch(
    payload: HealthDataBatchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = service.create_batch(db, current_user.id, payload.records)
    return HealthDataBatchOut(total=len(items), items=items)


@router.get("", response_model=HealthDataListResponse, summary="查询历史健康数据")
def list_records(
    data_type: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = service.list_records(
        db, current_user.id, data_type=data_type, start_time=start_time, end_time=end_time, skip=skip, limit=limit
    )
    return HealthDataListResponse(total=total, items=items)


@router.post("/import", response_model=ImportResult, summary="批量导入 CSV/Excel")
async def import_records(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.import_file(db, current_user.id, file)


@router.get("/export/csv", summary="导出健康数据为CSV")
def export_csv(
    data_type: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """将当前用户的健康数据导出为CSV文件。"""
    items, _ = service.list_records(
        db, current_user.id,
        data_type=data_type, start_time=start_time, end_time=end_time,
        skip=0, limit=10000,
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "data_type", "value", "unit", "record_time", "source", "note", "created_at"])
    for item in items:
        writer.writerow([
            item.id, item.data_type, item.value, item.unit,
            item.record_time.isoformat(), item.source, item.note or "",
            item.created_at.isoformat(),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=health_data_export.csv"},
    )


@router.get("/{record_id}", response_model=HealthDataOut)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.scalar(
        select(HealthData).where(HealthData.id == record_id, HealthData.user_id == current_user.id)
    )
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return record


@router.put("/{record_id}", response_model=HealthDataOut, summary="编辑健康数据")
def update_record(
    record_id: int,
    payload: HealthDataUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.scalar(
        select(HealthData).where(HealthData.id == record_id, HealthData.user_id == current_user.id)
    )
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return service.update(db, record, payload)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除健康数据")
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.scalar(
        select(HealthData).where(HealthData.id == record_id, HealthData.user_id == current_user.id)
    )
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    service.delete(db, record)
