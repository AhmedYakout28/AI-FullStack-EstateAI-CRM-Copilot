"""
الإعدادات المركزية للتطبيق.
كل المتغيرات تُقرأ من البيئة (.env) — لا قيم سرّية مكتوبة هنا مباشرة.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- App ---
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "dev-secret-change-me"
    APP_NAME: str = "EstateAI"
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000"
    ENABLE_DEMO_ADMIN: bool = False
    AUTO_SEED_DEMO: bool = False
    DEMO_ORGANIZATION_NAME: str = "EstateAI Demo Brokerage"
    DEMO_ORGANIZATION_SLUG: str = "estateai-demo"
    DEMO_ADMIN_EMAIL: str = "admin@estateai.demo"
    DEMO_ADMIN_PASSWORD: str = "DemoPass!2026"
    ACCESS_TOKEN_EXPIRE_SECONDS: int = 43200
    STORAGE_PATH: str = "/app/storage"

    # --- Database ---
    DATABASE_URL: str = "postgresql+psycopg://estateai:estateai@localhost:5432/estateai"

    # --- AI Provider: OpenRouter فقط، لا يوجد أي مزوّد آخر مدعوم حاليًا ---
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "openrouter/free"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_TIMEOUT_SECONDS: int = 30
    OPENROUTER_MAX_RETRIES: int = 2

    # --- Demo data ---
    DEMO_SEED: int = 42
    DEMO_PROPERTIES_COUNT: int = 500
    DEMO_LEADS_COUNT: int = 200
    DEMO_AGENTS_COUNT: int = 22

    def validate_for_environment(self) -> None:
        if self.ENVIRONMENT.lower() == "production":
            if self.SECRET_KEY in {"", "dev-secret-change-me"} or len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY must be a strong value (32+ chars) in production")
            if self.AUTO_SEED_DEMO:
                raise ValueError("AUTO_SEED_DEMO must be false in production")
            if self.ENABLE_DEMO_ADMIN:
                raise ValueError("ENABLE_DEMO_ADMIN must be false in production")
            if not self.CORS_ALLOWED_ORIGINS.strip():
                raise ValueError("CORS_ALLOWED_ORIGINS must be configured in production")

    @property
    def ai_enabled(self) -> bool:
        """الـ CRM يجب أن يعمل حتى بدون مفتاح OpenRouter — الذكاء الاصطناعي فقط يُعطَّل."""
        return bool(self.OPENROUTER_API_KEY)


@lru_cache
def get_settings() -> Settings:
    return Settings()
