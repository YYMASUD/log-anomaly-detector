"""Environment-backed settings shared by all services."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment variables and an optional .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "log_anomaly"
    postgres_user: str = "log_anomaly"
    postgres_password: str = "log_anomaly"
    redis_url: str = "redis://localhost:6379/0"
    slack_webhook_url: str | None = None
    llm_enabled: bool = False
    model_dir: str = "./models"
    anomaly_spike_z_threshold: float = Field(default=4.0, ge=0)
    anomaly_minimum_count: int = Field(default=3, ge=1)
    detector_window_seconds: int = Field(default=60, ge=1)
    rca_deploy_window_minutes: int = Field(default=10, ge=1)
    dependency_graph: str = '{"auth": [], "catalog": ["auth"], "payment": ["catalog"]}'
    llm_endpoint: str = "http://localhost:11434/api/generate"
    alert_minimum_severity: str = "medium"
    alert_cooldown_minutes: int = Field(default=5, ge=1)
    dashboard_url: str = "http://localhost:8501"
    detector_state_file: str = "models/detector_state.json"
    isolation_forest_file: str = "models/isolation_forest.pkl"
    sequence_model_file: str = "models/deeplog_lstm.pt"

    @property
    def database_url(self) -> str:
        """Return the SQLAlchemy PostgreSQL connection URL."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
