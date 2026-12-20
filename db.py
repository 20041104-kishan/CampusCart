
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "campuscart.db"


def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def query(sql, parameters=()):
    connection = get_connection()

    try:
        cursor = connection.execute(sql, parameters)
        results = cursor.fetchall()
        connection.commit()
        return results
    finally:
        connection.close()


def insert(sql, parameters=()):
    connection = get_connection()

    try:
        cursor = connection.execute(sql, parameters)
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def execute(sql, parameters=()):
    connection = get_connection()

    try:
        connection.execute(sql, parameters)
        connection.commit()
    finally:
        connection.close()
