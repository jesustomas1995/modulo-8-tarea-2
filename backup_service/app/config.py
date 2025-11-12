from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "backup-service"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    postgres_host: str = "backup-db"
    postgres_port: int = 5432
    postgres_db: str = "backup"
    postgres_user: str = "backup_user"
    postgres_password: str = "backup_password"

    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_backup_topic: str = "backup-requests"

    catalog_base_url: str = "http://catalog-lb:8080/api/v1"
    http_client_timeout: float = 5.0
    retry_attempts: int = 3
    retry_backoff: float = 0.5
    breaker_fail_max: int = 5
    breaker_reset_timeout: int = 60

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.example"),
        env_prefix="BACKUP_",
        env_file_encoding="utf-8",
    )

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
