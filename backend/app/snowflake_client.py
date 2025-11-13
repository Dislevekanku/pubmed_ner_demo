"""
Utilities for writing extracted entities into Snowflake.

Usage relies on environment variables (can be set in `.env`):
    SNOWFLAKE_USER
    SNOWFLAKE_PASSWORD
    SNOWFLAKE_ACCOUNT
    SNOWFLAKE_WAREHOUSE
    SNOWFLAKE_DATABASE   (default: TEST_1)
    SNOWFLAKE_SCHEMA     (default: TEST_D)
    SNOWFLAKE_TABLE      (default: CLINICAL_ENTITIES)
"""
from __future__ import annotations

import os
from typing import Iterable, Mapping, Optional, Tuple

import pandas as pd
import snowflake.connector
from dotenv import load_dotenv
from snowflake.connector.pandas_tools import write_pandas

load_dotenv()

_CONNECTION: Optional[snowflake.connector.SnowflakeConnection] = None

SNOWFLAKE_CONFIG = {
    "user": os.getenv("SNOWFLAKE_USER"),
    "password": os.getenv("SNOWFLAKE_PASSWORD"),
    "account": os.getenv("SNOWFLAKE_ACCOUNT"),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
    "database": os.getenv("SNOWFLAKE_DATABASE", "TEST_1"),
    "schema": os.getenv("SNOWFLAKE_SCHEMA", "TEST_D"),
    "role": os.getenv("SNOWFLAKE_ROLE"),
}

SNOWFLAKE_TABLE = os.getenv("SNOWFLAKE_TABLE", "CLINICAL_ENTITIES")


def _get_connection() -> snowflake.connector.SnowflakeConnection:
    """Return a singleton Snowflake connection."""
    global _CONNECTION
    if _CONNECTION is None or _CONNECTION.is_closed():
        missing = [k for k, v in SNOWFLAKE_CONFIG.items() if k in {"user", "account"} and not v]
        if missing:
            raise ValueError(f"Missing Snowflake configuration values: {', '.join(missing)}")
        _CONNECTION = snowflake.connector.connect(
            **{k: v for k, v in SNOWFLAKE_CONFIG.items() if v is not None}
        )
    return _CONNECTION


def write_entities_to_snowflake(
    note_id: str,
    entities: Iterable[Mapping[str, object]],
    source_text: str,
) -> Tuple[bool, int]:
    """
    Persist extracted entities for a note into Snowflake using write_pandas.

    Args:
        note_id: Identifier for the source note/document.
        entities: Iterable of entity dicts (e.g. from /extract_entities).
        source_text: The original note/abstract text.

    Returns:
        Tuple[bool, int]: success flag and number of inserted rows.
    """
    records = list(entities)
    if not records:
        return True, 0

    df = pd.DataFrame(
        [
            {
                "NOTE_ID": note_id,
                "ENTITY": entity.get("text"),
                "ENTITY_TYPE": entity.get("label"),
                "SOURCE_TEXT": source_text,
                "CONFIDENCE": entity.get("score"),
            }
            for entity in records
        ]
    )

    conn = _get_connection()
    success, _, num_rows, _ = write_pandas(
        conn,
        df,
        SNOWFLAKE_TABLE,
        database=SNOWFLAKE_CONFIG.get("database"),
        schema=SNOWFLAKE_CONFIG.get("schema"),
        auto_create_table=False,
    )
    return bool(success), int(num_rows)


def close_connection() -> None:
    """Close the cached Snowflake connection, if open."""
    global _CONNECTION
    if _CONNECTION and not _CONNECTION.is_closed():
        _CONNECTION.close()
    _CONNECTION = None

