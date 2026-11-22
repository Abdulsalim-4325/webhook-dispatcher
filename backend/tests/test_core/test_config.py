import pytest
from backend.app.core.config import Settings, parse_cors_origins


def test_cors_origins_parsing_json_string():
    """Verify JSON array strings are cleanly parsed into lists."""
    raw = '["http://localhost:3000", "https://app.sentinel.dev"]'
    parsed = parse_cors_origins(raw)
    assert parsed == ["http://localhost:3000", "https://app.sentinel.dev"]


def test_cors_origins_parsing_comma_separated():
    """Verify comma-delimited strings are parsed into trimmed string lists."""
    raw = "http://localhost:3000, https://app.sentinel.dev"
    parsed = parse_cors_origins(raw)
    assert parsed == ["http://localhost:3000", "https://app.sentinel.dev"]


def test_cors_origins_parsing_list():
    """Verify existing lists are preserved."""
    raw = ["http://localhost:3000"]
    parsed = parse_cors_origins(raw)
    assert parsed == ["http://localhost:3000"]


def test_database_url_converts_postgres_scheme():
    """Verify postgres:// is rewritten to postgresql+asyncpg://."""
    url = "postgres://user:pass@ep-xyz.neon.tech/neondb?sslmode=require"
    converted = Settings.assemble_async_db_url(url)
    assert converted.startswith("postgresql+asyncpg://")
    assert "user:pass@ep-xyz.neon.tech/neondb?sslmode=require" in converted


def test_database_url_converts_postgresql_scheme():
    """Verify standard postgresql:// is rewritten to postgresql+asyncpg://."""
    url = "postgresql://postgres:secret@localhost:5432/sentinel_db"
    converted = Settings.assemble_async_db_url(url)
    assert converted == "postgresql+asyncpg://postgres:secret@localhost:5432/sentinel_db"


def test_database_url_preserves_asyncpg_scheme():
    """Verify postgresql+asyncpg:// remains unchanged."""
    url = "postgresql+asyncpg://user:pass@localhost:5432/sentinel_db"
    converted = Settings.assemble_async_db_url(url)
    assert converted == url


def test_environment_helper_properties():
    """Verify environment detection flags."""
    dev_settings = Settings(ENVIRONMENT="development")
    assert dev_settings.is_development is True
    assert dev_settings.is_production is False
    assert dev_settings.is_testing is False

    prod_settings = Settings(ENVIRONMENT="production")
    assert prod_settings.is_production is True
    assert prod_settings.is_development is False

    test_settings = Settings(ENVIRONMENT="testing")
    assert test_settings.is_testing is True