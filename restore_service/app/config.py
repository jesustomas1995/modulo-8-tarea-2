from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "restore-service"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    postgres_host: str = "restore-db"
    postgres_port: int = 5432
    postgres_db: str = "restore"
    postgres_user: str = "restore_user"
    postgres_password: str = "restore_password"

    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_restore_topic: str = "restore-requests"

    catalog_base_url: str = "http://catalog-lb:8080/api/v1"
    http_client_timeout: float = 5.0
    retry_attempts: int = 3
    retry_backoff: float = 0.5
    breaker_fail_max: int = 5
    breaker_reset_timeout: int = 60

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.example"),
        env_prefix="RESTORE_",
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
