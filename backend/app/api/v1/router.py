from fastapi import APIRouter

from app.api.v1 import alerts, auth, chat, dashboard, health_data, health_plans, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(health_data.router)
api_router.include_router(dashboard.router)
api_router.include_router(health_plans.router)
api_router.include_router(chat.router)
api_router.include_router(alerts.router)
