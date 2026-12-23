
import logging
import pandas as pd

from Ingestion_Task.Data_Source_Connectors.superbase import read_sql_query


logger = logging.getLogger(__name__)


def extract_table(schema: str, table_name: str) -> pd.DataFrame:
    """
    Extract all records from a PostgreSQL source table.
    """

    query = f'''
        SELECT *
        FROM "{schema}"."{table_name}";
    '''

    logger.info("Extracting table: %s.%s", schema, table_name)

    df = read_sql_query(query)

    logger.info(
        "Successfully extracted %s records from %s.%s",
        len(df),
        schema,
        table_name
    )

    return df
