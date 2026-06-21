from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI个性化私人健康管理系统"
    app_env: str = "development"
    debug: bool = Field(default=True, validation_alias="APP_DEBUG")
    secret_key: str = "dev-secret-change-in-production"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    allowed_hosts: str = "localhost,127.0.0.1,testserver"
    enable_api_docs: bool = True

    database_url: str = "sqlite:///./health_manager.db"
    access_token_expire_minutes: int = 60 * 24 * 7

    llm_provider: str = "mock"
    zhipu_api_key: str = ""
    zhipu_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    zhipu_model: str = "GLM-4.7-Flash"
    llm_thinking_enabled: bool = False
    llm_timeout_seconds: float = Field(default=30.0, ge=1, le=120)
    llm_max_retries: int = Field(default=1, ge=0, le=3)
    llm_rate_limit_cooldown_seconds: int = Field(default=60, ge=1, le=3600)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [host.strip() for host in self.allowed_hosts.split(",") if host.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def api_docs_enabled(self) -> bool:
        return self.enable_api_docs and not self.is_production

    @property
    def database_connection_url(self) -> str:
        if self.database_url.startswith("mysql://"):
            return self.database_url.replace("mysql://", "mysql+pymysql://", 1)

        prefix = "sqlite:///"
        if not self.database_url.startswith(prefix):
            return self.database_url

        database_path = self.database_url[len(prefix):]
        if database_path == ":memory:":
            return self.database_url

        path = Path(database_path)
        if path.is_absolute():
            return self.database_url

        resolved_path = (BACKEND_ROOT / path).resolve()
        return f"{prefix}{resolved_path.as_posix()}"

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if not self.is_production:
            return self
        if self.debug:
            raise ValueError("APP_DEBUG must be false in production")
        weak_secrets = {
            "dev-secret-change-in-production",
            "change-me-to-a-random-secret-key",
        }
        if self.secret_key in weak_secrets or len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be a non-default value of at least 32 characters")
        if not self.cors_origin_list or "*" in self.cors_origin_list:
            raise ValueError("CORS_ORIGINS must explicitly list trusted origins in production")
        if not self.allowed_host_list or "*" in self.allowed_host_list:
            raise ValueError("ALLOWED_HOSTS must explicitly list trusted hosts in production")
        if self.llm_provider.lower() == "zhipu" and (
            not self.zhipu_api_key
            or self.zhipu_api_key == "your-zhipu-api-key"
        ):
            raise ValueError("ZHIPU_API_KEY is required when LLM_PROVIDER=zhipu")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
