import asyncio
import logging
from collections.abc import AsyncGenerator

from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from backend.app.core.config import settings

logger = logging.getLogger("database_engine")

# Enterprise PostgreSQL Constraint Naming Conventions (Ensures deterministic Alembic migrations)
POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def build_async_engine() -> AsyncEngine:
    """
    Constructs an asynchronous SQLAlchemy engine optimized for high-throughput
    event workloads and serverless PostgreSQL providers (Neon / Supabase).
    """
    connect_args = {}
    if "ssl=require" in settings.DATABASE_URL or "sslmode=require" in settings.DATABASE_URL:
        connect_args["server_settings"] = {"application_name": "sentinel-dispatcher"}

    return create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_timeout=settings.DB_POOL_TIMEOUT,
        pool_recycle=settings.DB_POOL_RECYCLE,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


# Shared Async Engine Instance
engine = build_async_engine()

# Shared Async Session Factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Root Declarative Base for all SQLAlchemy models with strict constraint naming."""

    metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides an asynchronous database session per request.
    Automatically handles commit on normal completion and rollback on exceptions.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as exc:
            logger.error("Database transaction rolled back due to error: %s", exc)
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_database_health(timeout_seconds: float = 3.0) -> bool:
    """
    Executes a lightweight 'SELECT 1' probe against PostgreSQL.
    Used by Kubernetes / Cloud readiness health endpoints.
    """
    try:
        async with asyncio.timeout(timeout_seconds):
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))
                return True
    except Exception as err:
        logger.warning("Database health check probe failed: %s", err)
        return False


async def close_database_connections() -> None:
    """Disposes the connection pool cleanly during application shutdown."""
    logger.info("Disposing PostgreSQL connection pool...")
    await engine.dispose()
