import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from utils.logger import logger


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "winorbit.db"


class DatabaseManager:

    def __init__(self):

        DATA_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        self.lock = threading.Lock()

        self._initialize_database()

        logger.success(
            f"SQLite database initialized: {DB_PATH}"
        )

    # ==================================================
    # CONNECTION
    # ==================================================

    def _get_connection(self):

        return sqlite3.connect(
            DB_PATH,
            timeout=10
        )

    # ==================================================
    # CREATE TABLES
    # ==================================================

    def _initialize_database(self):

        with self.lock:

            connection = self._get_connection()

            try:

                cursor = connection.cursor()

                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,

                        timestamp TEXT NOT NULL,

                        event_name TEXT NOT NULL,

                        container_name TEXT,

                        action TEXT,

                        status TEXT NOT NULL,

                        latency_ms REAL,

                        details TEXT
                    )
                    """
                )

                connection.commit()

            finally:

                connection.close()

    # ==================================================
    # SAVE EVENT
    # ==================================================

    def log_event(
        self,
        event_name,
        status,
        container_name=None,
        action=None,
        latency_ms=None,
        details=None
    ):

        timestamp = datetime.now().isoformat(
            timespec="milliseconds"
        )

        with self.lock:

            connection = self._get_connection()

            try:

                cursor = connection.cursor()

                cursor.execute(
                    """
                    INSERT INTO events (
                        timestamp,
                        event_name,
                        container_name,
                        action,
                        status,
                        latency_ms,
                        details
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        timestamp,
                        event_name,
                        container_name,
                        action,
                        status,
                        latency_ms,
                        details
                    )
                )

                connection.commit()

            except sqlite3.Error as e:

                logger.error(
                    f"Database write failed: {e}"
                )

            finally:

                connection.close()

    # ==================================================
    # GET RECENT EVENTS
    # ==================================================

    def get_recent_events(
        self,
        limit=50
    ):

        with self.lock:

            connection = self._get_connection()

            try:

                cursor = connection.cursor()

                cursor.execute(
                    """
                    SELECT
                        id,
                        timestamp,
                        event_name,
                        container_name,
                        action,
                        status,
                        latency_ms,
                        details
                    FROM events
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,)
                )

                return cursor.fetchall()

            finally:

                connection.close()

    # ==================================================
    # EVENT COUNT
    # ==================================================

    def get_event_count(self):

        with self.lock:

            connection = self._get_connection()

            try:

                cursor = connection.cursor()

                cursor.execute(
                    "SELECT COUNT(*) FROM events"
                )

                result = cursor.fetchone()

                return result[0]

            finally:

                connection.close()