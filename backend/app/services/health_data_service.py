import csv
import io
from datetime import datetime, timezone

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import ALLOWED_IMPORT_SUFFIXES, CSV_COLUMN_ALIASES, HEALTH_DATA_TYPES
from app.models.health_data import HealthData
from app.schemas.health_data import HealthDataCreate, HealthDataUpdate, ImportResult
from app.services.alert_service import AlertService


class HealthDataService:
    @staticmethod
    def validate_value(data_type: str, value: float) -> None:
        meta = HEALTH_DATA_TYPES.get(data_type)
        if not meta:
            raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data_type}")
        if value < 0:
            if data_type == "heart_rate":
                raise HTTPException(status_code=400, detail="心率不能为负数")
            raise HTTPException(status_code=400, detail=f"{meta['label']}不能为负数")
        if value < meta["min"] or value > meta["max"]:
            raise HTTPException(
                status_code=400,
                detail=f"{meta['label']}数值应在 {meta['min']} ~ {meta['max']} 之间",
            )

    @staticmethod
    def default_unit(data_type: str) -> str:
        meta = HEALTH_DATA_TYPES.get(data_type)
        if not meta:
            raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data_type}")
        return meta["unit"]

    def create(self, db: Session, user_id: int, payload: HealthDataCreate) -> HealthData:
        try:
            record = self._add_record(db, user_id, payload, source="manual")
            db.commit()
            db.refresh(record)
        except Exception:
            db.rollback()
            raise
        return record

    def create_batch(
        self,
        db: Session,
        user_id: int,
        payloads: list[HealthDataCreate],
    ) -> list[HealthData]:
        for payload in payloads:
            self.validate_value(payload.data_type, payload.value)
        try:
            records = [
                self._add_record(db, user_id, payload, source="manual")
                for payload in payloads
            ]
            db.commit()
            for record in records:
                db.refresh(record)
            return records
        except Exception:
            db.rollback()
            raise

    def _add_record(
        self,
        db: Session,
        user_id: int,
        payload: HealthDataCreate,
        *,
        source: str,
    ) -> HealthData:
        self.validate_value(payload.data_type, payload.value)
        record = HealthData(
            user_id=user_id,
            data_type=payload.data_type,
            value=payload.value,
            unit=payload.unit or self.default_unit(payload.data_type),
            record_time=payload.record_time,
            source=source,
            note=payload.note,
        )
        db.add(record)
        db.flush()
        AlertService.sync_health_data_alert(
            db,
            health_data_id=record.id,
            user_id=user_id,
            data_type=record.data_type,
            value=record.value,
        )
        return record

    def update(self, db: Session, record: HealthData, payload: HealthDataUpdate) -> HealthData:
        try:
            if payload.value is not None:
                self.validate_value(record.data_type, payload.value)
                record.value = payload.value
            if payload.unit is not None:
                record.unit = payload.unit
            if payload.record_time is not None:
                record.record_time = payload.record_time
            if payload.note is not None:
                record.note = payload.note
            AlertService.sync_health_data_alert(
                db,
                health_data_id=record.id,
                user_id=record.user_id,
                data_type=record.data_type,
                value=record.value,
            )
            db.commit()
            db.refresh(record)
            return record
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def delete(db: Session, record: HealthData) -> None:
        try:
            db.delete(record)
            db.commit()
        except Exception:
            db.rollback()
            raise

    def list_records(
        self,
        db: Session,
        user_id: int,
        *,
        data_type: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[HealthData], int]:
        query = select(HealthData).where(HealthData.user_id == user_id)
        count_q = select(func.count()).select_from(HealthData).where(HealthData.user_id == user_id)
        if data_type:
            query = query.where(HealthData.data_type == data_type)
            count_q = count_q.where(HealthData.data_type == data_type)
        if start_time:
            query = query.where(HealthData.record_time >= start_time)
            count_q = count_q.where(HealthData.record_time >= start_time)
        if end_time:
            query = query.where(HealthData.record_time <= end_time)
            count_q = count_q.where(HealthData.record_time <= end_time)
        total = db.scalar(count_q) or 0
        items = list(
            db.scalars(query.order_by(HealthData.record_time.desc()).offset(skip).limit(limit)).all()
        )
        return items, total

    async def import_file(self, db: Session, user_id: int, file: UploadFile) -> ImportResult:
        if not file.filename:
            raise HTTPException(status_code=400, detail="请上传CSV或Excel格式文件")
        suffix = "." + file.filename.rsplit(".", 1)[-1].lower()
        if suffix not in ALLOWED_IMPORT_SUFFIXES:
            raise HTTPException(status_code=400, detail="请上传CSV或Excel格式文件")

        raw = await file.read()
        if len(raw) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="文件大小不能超过 5MB")

        rows = self._parse_rows(suffix, raw)
        if not rows:
            raise HTTPException(status_code=400, detail="文件为空或格式错误")

        col_map = self._resolve_columns(list(rows[0].keys()))
        prepared: list[HealthDataCreate] = []
        errors = []
        for idx, row in enumerate(rows, start=2):
            try:
                data_type = str(row.get(col_map["data_type"], "")).strip()
                value = float(str(row.get(col_map["value"], "")).strip())
                time_raw = str(row.get(col_map["record_time"], "")).strip()
                record_time = datetime.fromisoformat(time_raw.replace("Z", "+00:00"))
                if record_time.tzinfo is None:
                    record_time = record_time.replace(tzinfo=timezone.utc)
                self.validate_value(data_type, value)
                unit_col = col_map.get("unit")
                unit = (str(row.get(unit_col, "")).strip() if unit_col else "") or self.default_unit(data_type)
                note_col = col_map.get("note")
                note = (str(row.get(note_col, "")).strip() if note_col else "") or None
                prepared.append(
                    HealthDataCreate(
                        data_type=data_type,
                        value=value,
                        unit=unit,
                        record_time=record_time,
                        note=note,
                    )
                )
            except HTTPException as exc:
                errors.append(f"第 {idx} 行: {exc.detail}")
            except Exception as exc:
                errors.append(f"第 {idx} 行: {exc}")
        try:
            for payload in prepared:
                self._add_record(db, user_id, payload, source="csv_import")
            db.commit()
        except Exception:
            db.rollback()
            raise
        success = len(prepared)
        return ImportResult(
            success_count=success,
            failure_count=len(errors),
            message=f"成功导入{success}条记录",
            errors=errors[:20],
        )

    @staticmethod
    def _parse_rows(suffix: str, raw: bytes) -> list[dict[str, str | None]]:
        if suffix == ".csv":
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            if not reader.fieldnames:
                return []
            return [dict(row) for row in reader]

        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(c).strip() if c is not None else "" for c in next(rows_iter, ())]
        if not headers:
            return []
        parsed: list[dict[str, str | None]] = []
        for cells in rows_iter:
            if all(c is None or str(c).strip() == "" for c in cells):
                continue
            parsed.append(
                {
                    headers[i]: (str(cells[i]).strip() if i < len(cells) and cells[i] is not None else None)
                    for i in range(len(headers))
                }
            )
        return parsed

    @staticmethod
    def _resolve_columns(fieldnames: list[str]) -> dict[str, str]:
        normalized = {n.strip().lower(): n for n in fieldnames}
        resolved: dict[str, str] = {}
        for key, aliases in CSV_COLUMN_ALIASES.items():
            for alias in aliases:
                if alias.lower() in normalized:
                    resolved[key] = normalized[alias.lower()]
                    break
        missing = [k for k in ("data_type", "value", "record_time") if k not in resolved]
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"缺少必要列: {', '.join(missing)}（需包含 data_type、value、record_time）",
            )
        return resolved
