from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import ALERT_RULES, DASHBOARD_CHARTS
from app.models.health_data import HealthData
from app.schemas.health_data import DashboardChart, DashboardOut, DashboardSeriesPoint


class DashboardService:
    def build(self, db: Session, user_id: int, days: int = 7) -> DashboardOut:
        latest_record_time = db.scalar(
            select(HealthData.record_time)
            .where(HealthData.user_id == user_id)
            .order_by(HealthData.record_time.desc())
            .limit(1)
        )
        records: list[HealthData] = []
        if latest_record_time is not None:
            since = latest_record_time - timedelta(days=days)
            records = list(
                db.scalars(
                    select(HealthData)
                    .where(
                        HealthData.user_id == user_id,
                        HealthData.record_time >= since,
                        HealthData.record_time <= latest_record_time,
                    )
                    .order_by(HealthData.record_time.asc())
                ).all()
            )

        grouped: dict[str, list[HealthData]] = defaultdict(list)
        for record in records:
            grouped[record.data_type].append(record)

        charts: list[DashboardChart] = []
        latest_summary: dict[str, float | None] = {}
        alerts: list[str] = []

        for data_type, cfg in DASHBOARD_CHARTS.items():
            items = grouped.get(data_type, [])
            if not items:
                latest_summary[data_type] = None
                continue

            latest = items[-1]
            latest_summary[data_type] = latest.value
            rule = ALERT_RULES.get(data_type)
            if rule and rule(latest.value):
                alerts.append(f"{cfg['label']} 近期异常: {latest.value}{cfg['unit']}")

            daily: dict[str, list[float]] = defaultdict(list)
            for item in items:
                daily[item.record_time.date().isoformat()].append(item.value)
            series = [
                DashboardSeriesPoint(date=day, value=round(sum(vals) / len(vals), 2))
                for day, vals in sorted(daily.items())
            ]
            charts.append(
                DashboardChart(
                    data_type=data_type,
                    label=cfg["label"],
                    unit=cfg["unit"],
                    chart_type=cfg["chart_type"],
                    series=series,
                )
            )

        return DashboardOut(charts=charts, alerts=alerts, latest_summary=latest_summary)
