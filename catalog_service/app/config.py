from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "catalog-service"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    postgres_host: str = "catalog-db"
    postgres_port: int = 5432
    postgres_db: str = "catalog"
    postgres_user: str = "catalog_user"
    postgres_password: str = "catalog_password"

    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_backup_topic: str = "backup-requests"
    kafka_restore_topic: str = "restore-requests"

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.example"),
        env_prefix="CATALOG_",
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
