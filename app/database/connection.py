"""
Database connection and initialization utilities.

This module provides functions to connect to PostgreSQL
and initialize the application database schema.
"""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Create a PostgreSQL connection using environment variables."""

    return psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ.get("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def init_database():
    """Initialize application tables without deleting existing data."""

    schema_path = Path(__file__).parent / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(schema_sql)

    print("Database schema initialized successfully.")
