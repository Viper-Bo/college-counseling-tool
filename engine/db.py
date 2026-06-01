"""Database connection and query helpers."""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'colleges.db')

def get_connection():
    """Get a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initialize the database from schema.sql."""
    schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'schema.sql')
    conn = get_connection()
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def query_all(query, params=None):
    """Execute a query and return all results as list of dicts."""
    conn = get_connection()
    cursor = conn.execute(query, params or ())
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def query_one(query, params=None):
    """Execute a query and return first result as dict or None."""
    conn = get_connection()
    cursor = conn.execute(query, params or ())
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def execute(query, params=None):
    """Execute a write query and return lastrowid."""
    conn = get_connection()
    cursor = conn.execute(query, params or ())
    conn.commit()
    last_id = cursor.lastrowid
    conn.close()
    return last_id
