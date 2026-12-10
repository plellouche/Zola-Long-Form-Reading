from collections.abc import AsyncIterator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import get_settings
from .pgvector_codec import register_vector_codec


class Base(DeclarativeBase):
    pass


_settings = get_settings()

engine = create_async_engine(
    _settings.database_url,
    pool_pre_ping=True,
    future=True,
)


@event.listens_for(engine.sync_engine, "connect")
def _on_connect(dbapi_connection, _connection_record) -> None:
    # Fetch pgvector embeddings in binary (~1.5 KB) instead of text (~3.6 KB).
    # See pgvector_codec.py. `run_async` bridges to the raw asyncpg connection.
    dbapi_connection.run_async(register_vector_codec)

SessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
