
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


def discover_tables():
    """
    List all application tables in the PostgreSQL database.
    """

    query = """
        SELECT
            table_schema,
            table_name
        FROM information_schema.tables
        WHERE table_type = 'BASE TABLE'
          AND table_schema NOT IN (
              'pg_catalog',
              'information_schema'
          )
        ORDER BY table_schema, table_name;
    """

    return read_sql_query(query)


def inspect_table_structure(schema: str, table_name: str):
    """
    Inspect the columns and data types of a PostgreSQL table.
    """

    query = """
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default
        FROM information_schema.columns
        WHERE table_schema = :schema
          AND table_name = :table_name
        ORDER BY ordinal_position;
    """

    engine = get_postgres_engine()

    try:
        with engine.connect() as connection:
            dataframe = pd.read_sql(
                text(query),
                connection,
                params={
                    "schema": schema,
                    "table_name": table_name
                }
            )

        return dataframe

    finally:
        engine.dispose()



def inspect_table_constraints(schema: str):
    """
    Identify primary keys, foreign keys and unique constraints.
    """

    query = """
        SELECT
            tc.table_name,
            tc.constraint_name,
            tc.constraint_type,
            kcu.column_name,
            ccu.table_name AS referenced_table,
            ccu.column_name AS referenced_column
        FROM information_schema.table_constraints tc

        LEFT JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
            AND tc.table_name = kcu.table_name

        LEFT JOIN information_schema.constraint_column_usage ccu
            ON tc.constraint_name = ccu.constraint_name
            AND tc.table_schema = ccu.constraint_schema

        WHERE tc.table_schema = :schema
          AND tc.constraint_type IN (
              'PRIMARY KEY',
              'FOREIGN KEY',
              'UNIQUE'
          )

        ORDER BY
            tc.table_name,
            tc.constraint_type,
            kcu.column_name;
    """

    engine = get_postgres_engine()

    try:
        with engine.connect() as connection:
            dataframe = pd.read_sql(
                text(query),
                connection,
                params={"schema": schema}
            )

        return dataframe

    finally:
        engine.dispose()



def check_primary_key_quality(schema: str):
    """
    Check for null and duplicate values in expected primary key columns.
    """

    tables = {
        "users": "user_id",
        "restaurants": "restaurant_id",
        "orders": "order_id",
        "order_items": "order_item_id",
        "payments": "payment_id",
        "couriers": "courier_id",
    }

    results = []

    for table, key_column in tables.items():

        query = f"""
            SELECT
                COUNT(*) AS total_rows,
                COUNT(*) FILTER (
                    WHERE {key_column} IS NULL
                ) AS null_keys,
                COUNT(*) - COUNT(DISTINCT {key_column})
                    AS duplicate_keys
            FROM "{schema}"."{table}";
        """

        dataframe = read_sql_query(query)

        results.append({
            "table_name": table,
            "total_rows": int(dataframe.iloc[0]["total_rows"]),
            "null_keys": int(dataframe.iloc[0]["null_keys"]),
            "duplicate_keys": int(
                dataframe.iloc[0]["duplicate_keys"]
            )
        })

    return pd.DataFrame(results)




def check_foreign_key_quality(schema: str):
    """
    Identify records referencing missing parent records.
    """

    query = f"""
        SELECT
            'orders.user_id -> users.user_id' AS relationship,
            COUNT(*) AS orphan_records
        FROM "{schema}".orders o
        LEFT JOIN "{schema}".users u
            ON o.user_id = u.user_id
        WHERE u.user_id IS NULL

        UNION ALL

        SELECT
            'orders.restaurant_id -> restaurants.restaurant_id',
            COUNT(*)
        FROM "{schema}".orders o
        LEFT JOIN "{schema}".restaurants r
            ON o.restaurant_id = r.restaurant_id
        WHERE r.restaurant_id IS NULL

        UNION ALL

        SELECT
            'orders.courier_id -> couriers.courier_id',
            COUNT(*)
        FROM "{schema}".orders o
        LEFT JOIN "{schema}".couriers c
            ON o.courier_id = c.courier_id
        WHERE o.courier_id IS NOT NULL
          AND c.courier_id IS NULL

        UNION ALL

        SELECT
            'payments.order_id -> orders.order_id',
            COUNT(*)
        FROM "{schema}".payments p
        LEFT JOIN "{schema}".orders o
            ON p.order_id = o.order_id
        WHERE o.order_id IS NULL

        UNION ALL

        SELECT
            'order_items.order_id -> orders.order_id',
            COUNT(*)
        FROM "{schema}".order_items oi
        LEFT JOIN "{schema}".orders o
            ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL;
    """

    return read_sql_query(query)



def inspect_timestamp_ranges(schema: str):
    """
    Inspect timestamp coverage across the six source tables.
    """

    if schema != "cde_capstone_project":
        raise ValueError("Unexpected database schema.")

    query = f"""
        SELECT 'users' AS table_name,
               'signup_at' AS timestamp_column,
               COUNT(*) AS total_records,
               MIN(signup_at) AS earliest_timestamp,
               MAX(signup_at) AS latest_timestamp
        FROM "{schema}".users

        UNION ALL

        SELECT 'users', 'updated_at',
               COUNT(*), MIN(updated_at), MAX(updated_at)
        FROM "{schema}".users

        UNION ALL

        SELECT 'restaurants', 'created_at',
               COUNT(*), MIN(created_at), MAX(created_at)
        FROM "{schema}".restaurants

        UNION ALL

        SELECT 'restaurants', 'updated_at',
               COUNT(*), MIN(updated_at), MAX(updated_at)
        FROM "{schema}".restaurants

        UNION ALL

        SELECT 'orders', 'placed_at',
               COUNT(*), MIN(placed_at), MAX(placed_at)
        FROM "{schema}".orders

        UNION ALL

        SELECT 'orders', 'updated_at',
               COUNT(*), MIN(updated_at), MAX(updated_at)
        FROM "{schema}".orders

        UNION ALL

        SELECT 'order_items', 'created_at',
               COUNT(*), MIN(created_at), MAX(created_at)
        FROM "{schema}".order_items

        UNION ALL

        SELECT 'payments', 'created_at',
               COUNT(*), MIN(created_at), MAX(created_at)
        FROM "{schema}".payments

        UNION ALL

        SELECT 'payments', 'updated_at',
               COUNT(*), MIN(updated_at), MAX(updated_at)
        FROM "{schema}".payments

        UNION ALL

        SELECT 'couriers', 'created_at',
               COUNT(*), MIN(created_at), MAX(created_at)
        FROM "{schema}".couriers

        ORDER BY table_name, timestamp_column;
    """

    return read_sql_query(query)



def preview_source_table(table_name: str, limit: int = 5):
    """
    Preview a limited number of records from an approved source table.
    """

    allowed_tables = {
        "users",
        "restaurants",
        "orders",
        "order_items",
        "payments",
        "couriers",
    }

    if table_name not in allowed_tables:
        raise ValueError("Table is not an approved source table.")

    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20.")

    query = f"""
        SELECT *
        FROM "cde_capstone_project"."{table_name}"
        LIMIT {limit};
    """

    return read_sql_query(query)



def inspect_order_statuses():
    """
    Count orders by their current status.
    """

    query = """
        SELECT
            LOWER(TRIM(order_status)) AS order_status,
            COUNT(*) AS total_orders
        FROM cde_capstone_project.orders
        GROUP BY LOWER(TRIM(order_status))
        ORDER BY total_orders DESC;
    """

    return read_sql_query(query)


def inspect_order_lifecycle_quality():
    """
    Check timestamp completeness and chronology
    across the different order statuses.
    """

    query = """
        SELECT
            LOWER(TRIM(order_status)) AS order_status,
            COUNT(*) AS total_orders,

            COUNT(*) FILTER (
                WHERE preparing_at IS NULL
            ) AS missing_preparing_at,

            COUNT(*) FILTER (
                WHERE picked_up_at IS NULL
            ) AS missing_picked_up_at,

            COUNT(*) FILTER (
                WHERE delivered_at IS NULL
            ) AS missing_delivered_at,

            COUNT(*) FILTER (
                WHERE cancelled_at IS NULL
            ) AS missing_cancelled_at,

            COUNT(*) FILTER (
                WHERE preparing_at < placed_at
            ) AS invalid_preparing_sequence,

            COUNT(*) FILTER (
                WHERE picked_up_at < preparing_at
            ) AS invalid_pickup_sequence,

            COUNT(*) FILTER (
                WHERE delivered_at < picked_up_at
            ) AS invalid_delivery_sequence

        FROM cde_capstone_project.orders
        GROUP BY LOWER(TRIM(order_status))
        ORDER BY total_orders DESC;
    """

    return read_sql_query(query)