"""Database connection and session management."""

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from .models import Base

DATABASE_URL = "sqlite:///./tim_dev.db"

engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# SQLite does NOT enforce foreign keys (e.g. ON DELETE CASCADE, the
# student_id -> users.id and task_id/prerequisite_task_id -> tasks.id
# relationships) unless explicitly turned on per connection. Without this,
# things like cascading deletes or FK constraint checks silently do nothing
# in local dev, even though they work correctly in production Postgres.
@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    journal_columns = {
        column["name"] for column in inspect(engine).get_columns("journal_entries")
    }
    if "title" not in journal_columns:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "ALTER TABLE journal_entries ADD COLUMN title VARCHAR(255)"
            )


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()