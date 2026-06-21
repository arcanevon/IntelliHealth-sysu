@echo off
REM 启动后端开发服务器 (Windows)

echo === AI个性化私人健康管理系统 — 后端启动 ===

if not exist backend\.env (
    echo [WARN] backend\.env 不存在，从 .env.example 复制...
    copy backend\.env.example backend\.env
    echo [INFO] 默认 LLM_PROVIDER=mock，无需配置 API Key
)

echo [INFO] 安装 Python 依赖...
pip install -r backend\requirements.txt

echo [INFO] 启动 FastAPI 服务...
echo [INFO] 接口文档: http://localhost:8000/docs
cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
