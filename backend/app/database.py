from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=False, pool_size=20, max_overflow=10)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def _apply_schema_ddl(sync_conn: Connection) -> None:
    """Run DDL outside a wrapping transaction so one duplicate index cannot roll back CREATE TABLE."""
    ac = sync_conn.execution_options(isolation_level="AUTOCOMMIT")
    has_venues = ac.execute(
        text(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = 'venues'"
        )
    ).scalar()
    if not has_venues:
        ac.execute(text("DROP INDEX IF EXISTS public.idx_venues_geom"))
        ac.execute(text("DROP INDEX IF EXISTS public.idx_venues_category"))
    # create_all stops at the first duplicate object error; rerun so later tables
    # (users, user_interactions, search_logs) are still created.
    for _ in range(12):
        try:
            Base.metadata.create_all(ac)
            return
        except ProgrammingError as e:
            msg = str(getattr(e, "orig", None) or e).lower()
            if "already exists" not in msg:
                raise
    Base.metadata.create_all(ac)


def ensure_sync_schema(bind: Engine | Connection) -> None:
    """Create tables and indexes (sync engine or raw connection)."""
    if isinstance(bind, Engine):
        with bind.connect() as conn:
            _apply_schema_ddl(conn)
    else:
        _apply_schema_ddl(bind)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session


async def init_db():
    # Use connect(), not begin(): DDL must not run in one rolled-back transaction
    # when a later CREATE INDEX hits "already exists".
    async with engine.connect() as conn:
        await conn.run_sync(_apply_schema_ddl)
