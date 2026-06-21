#!/usr/bin/env python
"""初始化数据库表。

在项目根目录执行:
    cd backend && python -m scripts.init_db
或:
    python scripts/init_db.py  (需在 backend 目录下)
"""

import sys
import os

# 确保能找到 app 模块
backend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.database import init_db

if __name__ == "__main__":
    init_db()
    print("数据库表已创建")
