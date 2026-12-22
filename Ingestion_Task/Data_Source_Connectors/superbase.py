
"""
PostgreSQL connector for the CDEBite data platform.

Responsible for establishing secure connections
to the Supabase PostgreSQL database.
"""
import pandas as pd
from sqlalchemy import text
import logging

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.engine import URL

from Ingestion_Task.config import settings


# Configure logging
logger = logging.getLogger(__name__)


def get_postgres_engine() -> Engine:
    """
    Create and return a SQLAlchemy PostgreSQL engine.

    Database credentials are loaded from environment settings.
    """

    # Validate required database credentials
    required_settings = {
        "SUPABASE_HOST": settings.SUPABASE_HOST,
        "SUPABASE_USER": settings.SUPABASE_USER,
        "SUPABASE_PASSWORD": settings.SUPABASE_PASSWORD,
    }

    missing_settings = [
        name
        for name, value in required_settings.items()
        if not value
    ]

    if missing_settings:
        raise ValueError(
            "Missing required database configuration: "
            + ", ".join(missing_settings)
        )

    # Build the database connection URL safely
    database_url = URL.create(
        drivername="postgresql+psycopg2",
        username=settings.SUPABASE_USER,
        password=settings.SUPABASE_PASSWORD,
        host=settings.SUPABASE_HOST,
        port=settings.SUPABASE_PORT,
        database=settings.SUPABASE_DATABASE,
        query={"sslmode": settings.SUPABASE_SSLMODE},
    )

    # Create SQLAlchemy engine
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
    )

    logger.info("PostgreSQL engine created successfully.")

    return engine




def read_sql_query(query: str) -> pd.DataFrame:
    """
    Execute a SQL query against Supabase PostgreSQL
    and return the results as a Pandas DataFrame.
    """

    engine = get_postgres_engine()

    try:
        with engine.connect() as connection:
            dataframe = pd.read_sql(
                text(query),
                connection
            )

        logger.info(
            "Query executed successfully. Retrieved %s rows.",
            len(dataframe)
        )

        return dataframe

    except Exception:
        logger.exception("Database query failed.")
        raise

    finally:
        engine.dispose()
