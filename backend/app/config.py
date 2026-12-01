from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    APP_NAME: str = "Grievance Root-Cause Intelligence & Repeat-Complaint Prevention System"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'grievance_intelligence.db').as_posix()}"
    POSTGRES_URL: str = ""
    REDIS_URL: str = ""
    KV_URL: str = ""
    SENTRY_DSN: str = ""
    EXPOSE_DEMO_PASSWORDS: bool = False
    SECRET_KEY: str = "mp-grievance-intel-dev-secret-key-2026"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.38
    CLUSTER_MIN_SIZE: int = 3
    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,"
        "https://grievance-intelligence-frontend-seven.vercel.app,"
        "https://grievance-intelligence.vercel.app"
    )

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def effective_database_url(self) -> str:
        # Prefer Neon/Vercel pooled POSTGRES_URL when configured alongside default SQLite
        url = self.POSTGRES_URL.strip() if self.POSTGRES_URL.strip() else self.DATABASE_URL
        if self.ENVIRONMENT == "production" and "sqlite" in url and "/tmp/" not in url:
            return "sqlite:////tmp/grievance_intelligence.db"
        if url.startswith("postgres://"):
            url = "postgresql+psycopg2://" + url[len("postgres://"):]
        elif url.startswith("postgresql://") and "+psycopg2" not in url:
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url

    @property
    def effective_redis_url(self) -> str:
        return (self.REDIS_URL or self.KV_URL).strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
