import os
import sqlite3
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

def get_sqlite_path() -> str:
    path = os.getenv("SQLITE_PATH", "./data/obs_metrics.sqlite")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return path

def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_sqlite_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn