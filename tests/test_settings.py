"""Tests for the configuration boundary."""

from config.settings import Settings


def test_database_url_uses_environment_values() -> None:
    settings = Settings(
        postgres_host="db",
        postgres_port=5433,
        postgres_db="events",
        postgres_user="reader",
        postgres_password="secret",
    )

    assert settings.database_url == "postgresql+psycopg://reader:secret@db:5433/events"


def test_safe_defaults() -> None:
    settings = Settings()

    assert settings.redis_url == "redis://localhost:6379/0"
    assert settings.llm_enabled is False
    assert settings.anomaly_spike_z_threshold == 4.0

