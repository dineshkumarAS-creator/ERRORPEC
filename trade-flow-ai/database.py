import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker, declarative_base, Session

from config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Validate DATABASE_URL is set
database_url = settings.DATABASE_URL
if not database_url:
    error_msg = (
        "DATABASE_URL environment variable is required. "
        "Set it to your Supabase pooler connection string (do NOT add '?pgbouncer=true'): "
        "postgresql+psycopg2://postgres.ftmfspwxrqfftgokwwxg:<PASSWORD>@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
    )
    logger.error(error_msg)
    raise ValueError(error_msg)

# Configure SQLAlchemy engine with connection pooling and timeouts
engine = create_engine(
    database_url,
    pool_pre_ping=True,  # Verify connections before using
    pool_recycle=300,    # Recycle connections after 5 minutes
    pool_size=5,         # Number of connections to keep open
    max_overflow=10,     # Max connections beyond pool_size
    pool_timeout=30,     # Seconds to wait before giving up on getting a connection
    echo=settings.DEBUG, # Log SQL queries in debug mode
)

# Create session factory with explicit configuration
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,  # Prevent detached instance errors
)

# Base class for all models
Base = declarative_base()

# Set up connection logging for debugging
@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, params, context, executemany):
    if settings.DEBUG:
        logger.debug("Executing query: %s", statement)

@event.listens_for(Engine, "handle_error")
def handle_error(context):
    logger.error("Database error: %s", context.original_exception, exc_info=True)

@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Dependency for getting database session.
    Handles session lifecycle and ensures proper cleanup.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except SQLAlchemyError as e:
        logger.error("Database error: %s", str(e))
        session.rollback()
        raise
    finally:
        session.close()

def init_db() -> None:
    """
    Initialize database tables.
    Should be called during application startup.
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error("Failed to create database tables: %s", str(e))
        raise
