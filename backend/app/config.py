"""
CareIQ Application Configuration -- loads all settings from environment variables.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # ── Application ──────────────────────────────────────
    app_name: str = "CareIQ"
    app_env: str = "development"
    app_debug: bool = True
    app_secret_key: str = "change-me-to-a-random-64-char-string"
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    # ── Database ─────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "careiq"
    postgres_user: str = "careiq_user"
    postgres_password: str = "careiq_dev_password_change_me"

    # ── Redis ────────────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ── JWT ──────────────────────────────────────────────
    jwt_private_key_path: str = "/app/keys/private.pem"
    jwt_public_key_path: str = "/app/keys/public.pem"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7
    jwt_algorithm: str = "RS256"

    # ── OpenAI ───────────────────────────────────────────
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o"
    openai_whisper_model: str = "whisper-1"

    # ── Pinecone ─────────────────────────────────────────
    pinecone_api_key: str = ""
    pinecone_environment: str = "us-east-1"
    pinecone_index_name: str = "careiq-residents"

    # ── S3 Storage ───────────────────────────────────────
    s3_bucket_name: str = "careiq-storage"
    s3_region: str = "us-east-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    s3_endpoint_url: str = ""

    # ── Email ────────────────────────────────────────────
    email_provider: str = "sendgrid"
    sendgrid_api_key: str = ""
    email_from_address: str = "noreply@careiq.app"
    email_from_name: str = "CareIQ"

    # ── Backup ───────────────────────────────────────────
    backup_local_path: str = "/app/backups"
    backup_retention_days: int = 30
    backup_snapshot_versions: int = 10

    # ── Rate Limiting ────────────────────────────────────
    rate_limit_per_minute: int = 100

    # ── Encryption ───────────────────────────────────────
    master_encryption_key: str = ""

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
