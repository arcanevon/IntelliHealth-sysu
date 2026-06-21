#!/usr/bin/env python
"""初始化演示账号并导入演示健康数据。

在项目根目录执行:
    python scripts/seed_demo.py

默认创建本地演示账号，并从 data/demo_health_data.csv 导入匿名健康数据。
可通过 DEMO_PASSWORD 环境变量覆盖本地密码。
适用于 SQLite 本地开发环境；共享部署请使用独立数据库和专用账号初始化流程。
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# Keep relative .env and SQLite paths consistent with `cd backend && uvicorn ...`.
os.chdir(BACKEND)

from app.core.security import get_password_hash
from app.database import SessionLocal, init_db
from app.models.health_data import HealthData
from app.models.user import User

DEMO_EMAIL = "demo@intellihealth.local"
DEMO_USERNAME = "demo"
DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "LocalDemo1234!")
DEMO_CSV = ROOT / "data" / "demo_health_data.csv"


def seed_demo_user(db) -> User:
    user = db.query(User).filter(User.username == DEMO_USERNAME).first()
    if user:
        print(f"[INFO] 演示账号已存在: {DEMO_USERNAME}")
        return user

    user = User(
        email=DEMO_EMAIL,
        username=DEMO_USERNAME,
        hashed_password=get_password_hash(DEMO_PASSWORD),
        full_name="演示用户",
        gender="男",
        age=28,
        height_cm=175.0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"[OK] 已创建演示账号: {DEMO_USERNAME} / {DEMO_PASSWORD}")
    return user


def import_demo_csv(db, user_id: int) -> int:
    if not DEMO_CSV.exists():
        print(f"[WARN] 演示 CSV 不存在: {DEMO_CSV}")
        return 0

    existing = db.query(HealthData).filter(HealthData.user_id == user_id).count()
    if existing > 0:
        print(f"[INFO] 用户已有 {existing} 条健康数据，跳过 CSV 导入")
        return 0

    count = 0
    with DEMO_CSV.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            record_time = datetime.fromisoformat(row["record_time"])
            db.add(
                HealthData(
                    user_id=user_id,
                    data_type=row["data_type"],
                    value=float(row["value"]),
                    unit=row.get("unit") or None,
                    record_time=record_time,
                    source="import",
                    note=row.get("note") or None,
                )
            )
            count += 1
    db.commit()
    print(f"[OK] 已导入 {count} 条演示健康数据")
    return count


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        user = seed_demo_user(db)
        import_demo_csv(db, user.id)
    finally:
        db.close()


if __name__ == "__main__":
    main()
