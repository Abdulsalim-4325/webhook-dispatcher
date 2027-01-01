from unittest.mock import AsyncMock, patch

import pytest

from backend.app.core.database import (
    Base,
    get_db,
)
from backend.app.models.base import TimestampMixin, UUIDPrimaryKeyMixin


def test_base_metadata_naming_conventions():
    """Verify that Alembic/SQLAlchemy metadata carries explicit constraint naming rules."""
    convention = Base.metadata.naming_convention
    assert convention["pk"] == "pk_%(table_name)s"
    assert convention["fk"] == "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
    assert convention["uq"] == "uq_%(table_name)s_%(column_0_name)s"
    assert convention["ix"] == "ix_%(column_0_label)s"


def test_models_base_mixins_structure():
    """Verify that mixins expose required UUID and timestamp fields."""

    class DummyModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
        __tablename__ = "dummy_test_table"

    assert hasattr(DummyModel, "id")
    assert hasattr(DummyModel, "created_at")
    assert hasattr(DummyModel, "updated_at")


@pytest.mark.asyncio
async def test_get_db_session_commit_lifecycle():
    """Verify get_db commits upon normal completion and closes."""
    mock_session = AsyncMock()
    mock_session.__aenter__.return_value = mock_session

    with patch("backend.app.core.database.AsyncSessionLocal", return_value=mock_session):
        gen = get_db()
        session = await anext(gen)
        assert session == mock_session
        with pytest.raises(StopAsyncIteration):
            await anext(gen)

    mock_session.commit.assert_awaited_once()
    mock_session.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_db_session_rollback_on_error():
    """Verify get_db triggers rollback and raises when an uncaught exception occurs."""
    mock_session = AsyncMock()
    mock_session.__aenter__.return_value = mock_session

    with patch("backend.app.core.database.AsyncSessionLocal", return_value=mock_session):
        gen = get_db()
        session = await anext(gen)
        assert session == mock_session
        with pytest.raises(RuntimeError, match="Database error"):
            await gen.athrow(RuntimeError("Database error"))

    mock_session.rollback.assert_awaited_once()
    mock_session.close.assert_awaited_once()
