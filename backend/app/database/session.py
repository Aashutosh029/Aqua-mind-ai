from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

# Configure PostgreSQL with asyncpg
# Make sure your DATABASE_URL in .env starts with postgresql+asyncpg://
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG_MODE,  # Log SQL queries if in debug mode
    pool_pre_ping=True,   # Check connection health before checking out
    pool_size=5,          # Maintain up to 5 connections
    max_overflow=10       # Allow up to 10 more if pool is full
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to provide an async database session per request.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
