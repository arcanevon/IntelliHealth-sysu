from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import ALERT_RULES, DASHBOARD_CHARTS
from app.models.alert import AlertRecord
from app.schemas.alert import AlertCreate, AlertStatsOut


class AlertService:
    @staticmethod
    def create_alert(db: Session, user_id: int, payload: AlertCreate) -> AlertRecord:
        alert = AlertRecord(
            user_id=user_id,
            alert_type=payload.alert_type,
            alert_level=payload.alert_level,
            message=payload.message,
            data_type=payload.data_type,
            data_value=payload.data_value,
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    @staticmethod
    def sync_health_data_alert(
        db: Session,
        *,
        health_data_id: int,
        user_id: int,
        data_type: str,
        value: float,
    ) -> AlertRecord | None:
        """在调用方事务内创建、更新或移除健康数据对应的自动告警。"""
        existing = db.scalar(
            select(AlertRecord).where(
                AlertRecord.health_data_id == health_data_id,
                AlertRecord.user_id == user_id,
            )
        )
        rule = ALERT_RULES.get(data_type)
        if not rule or not rule(value):
            if existing:
                db.delete(existing)
            return None

        cfg = DASHBOARD_CHARTS.get(data_type, {})
        label = cfg.get("label", data_type)
        unit = cfg.get("unit", "")

        is_critical = data_type in ("blood_pressure_systolic", "blood_pressure_diastolic") and value >= (
            180 if data_type == "blood_pressure_systolic" else 110
        )
        alert_level = "critical" if is_critical else "warning"

        message = f"{label}异常: 当前值 {value}{unit}，请关注健康状况"
        if is_critical:
            message += "，建议尽快就医"

        alert = existing or AlertRecord(user_id=user_id, health_data_id=health_data_id)
        alert.alert_type = data_type
        alert.alert_level = alert_level
        alert.message = message
        alert.data_type = data_type
        alert.data_value = value
        if existing:
            alert.is_read = False
        else:
            db.add(alert)
        return alert

    @staticmethod
    def list_alerts(
        db: Session,
        user_id: int,
        is_read: bool | None = None,
        alert_level: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[AlertRecord], int]:
        query = select(AlertRecord).where(AlertRecord.user_id == user_id)
        count_query = select(func.count()).select_from(AlertRecord).where(AlertRecord.user_id == user_id)

        if is_read is not None:
            query = query.where(AlertRecord.is_read == is_read)
            count_query = count_query.where(AlertRecord.is_read == is_read)
        if alert_level:
            query = query.where(AlertRecord.alert_level == alert_level)
            count_query = count_query.where(AlertRecord.alert_level == alert_level)

        total = db.scalar(count_query) or 0
        items = list(
            db.scalars(query.order_by(AlertRecord.created_at.desc()).offset(skip).limit(limit)).all()
        )
        return items, total

    @staticmethod
    def mark_as_read(db: Session, user_id: int, alert_id: int) -> AlertRecord:
        alert = db.scalar(
            select(AlertRecord).where(AlertRecord.id == alert_id, AlertRecord.user_id == user_id)
        )
        if not alert:
            raise HTTPException(status_code=404, detail="报警记录不存在")
        alert.is_read = True
        db.commit()
        db.refresh(alert)
        return alert

    @staticmethod
    def mark_all_as_read(db: Session, user_id: int) -> int:
        result = db.execute(
            select(AlertRecord).where(AlertRecord.user_id == user_id, AlertRecord.is_read == False)
        )
        count = 0
        for alert in result.scalars().all():
            alert.is_read = True
            count += 1
        db.commit()
        return count

    @staticmethod
    def get_stats(db: Session, user_id: int) -> AlertStatsOut:
        total = db.scalar(select(func.count()).select_from(AlertRecord).where(AlertRecord.user_id == user_id)) or 0
        unread = db.scalar(
            select(func.count()).select_from(AlertRecord).where(AlertRecord.user_id == user_id, AlertRecord.is_read == False)
        ) or 0
        warning_count = db.scalar(
            select(func.count()).select_from(AlertRecord).where(AlertRecord.user_id == user_id, AlertRecord.alert_level == "warning")
        ) or 0
        critical_count = db.scalar(
            select(func.count()).select_from(AlertRecord).where(AlertRecord.user_id == user_id, AlertRecord.alert_level == "critical")
        ) or 0
        return AlertStatsOut(total=total, unread=unread, warning_count=warning_count, critical_count=critical_count)
