import logging
from typing import List, Dict, Optional
import sqlalchemy as sa
from sqlalchemy import text, inspect

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        s = get_settings()
        url = (
            f"mysql+pymysql://{s.mysql_user}:{s.mysql_password}"
            f"@{s.mysql_host}:{s.mysql_port}/{s.mysql_database}"
        )
        _engine = sa.create_engine(url, pool_size=5, max_overflow=10, pool_pre_ping=True)
    return _engine


def get_table_names() -> List[str]:
    return inspect(get_engine()).get_table_names()


def get_all_table_schemas() -> List[Dict]:
    """Return schema descriptions for every table — used at ingestion time."""
    engine = get_engine()
    inspector = inspect(engine)
    schemas = []

    for table_name in inspector.get_table_names():
        columns = inspector.get_columns(table_name)
        col_desc = ", ".join(f"{c['name']} ({c['type']})" for c in columns)

        with engine.connect() as conn:
            result = conn.execute(text(f"SELECT * FROM `{table_name}` LIMIT 3"))
            rows = [dict(zip(result.keys(), row)) for row in result]

        schema_text = (
            f"Table: {table_name}\n"
            f"Columns: {col_desc}\n"
            f"Sample rows: {rows}"
        )
        schemas.append({
            "table_name": table_name,
            "text": schema_text,
            "columns": [c["name"] for c in columns],
        })

    logger.info(f"Loaded schemas for {len(schemas)} tables")
    return schemas


def fetch_table_data(table_name: str, limit: int = None) -> str:
    """Fetch rows from a table and return as formatted text."""
    if limit is None:
        limit = get_settings().db_fetch_limit

    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT * FROM `{table_name}` LIMIT :lim"), {"lim": limit})
        rows = [dict(zip(result.keys(), row)) for row in result]

    if not rows:
        return f"Table '{table_name}' exists but contains no rows."

    columns = list(rows[0].keys())
    lines = [f"Table: {table_name}", f"Columns: {', '.join(columns)}", f"Total rows fetched: {len(rows)}", ""]
    lines += [str(row) for row in rows]
    return "\n".join(lines)


def extract_table_from_prompt(prompt: str) -> Optional[str]:
    """Return the first table name found verbatim in the prompt, or None."""
    prompt_lower = prompt.lower()
    for table in get_table_names():
        if table.lower() in prompt_lower:
            return table
    return None
