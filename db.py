import os

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL")


def get_connection():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL environment variable is missing.")

    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


def query(sql, parameters=()):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)
            return cursor.fetchall()


def insert(sql, parameters=()):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)

            if cursor.description:
                result = cursor.fetchone()
                return result

            return None


def execute(sql, parameters=()):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql, parameters)