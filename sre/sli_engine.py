import sqlite3
from pathlib import Path

from utils.logger import logger


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "winorbit.db"


class SLIEngine:

    def __init__(self):

        self.db_path = DB_PATH

        logger.info(
            "SLI Engine initialized"
        )

    # ==================================================
    # DATABASE
    # ==================================================

    def _get_connection(self):

        return sqlite3.connect(
            self.db_path
        )

    # ==================================================
    # SUCCESS RATE
    # ==================================================

    def get_success_rate(self, action=None):

        connection = self._get_connection()

        try:

            cursor = connection.cursor()

            if action:

                cursor.execute(
                    """
                    SELECT
                        COUNT(*),
                        SUM(
                            CASE
                                WHEN status = 'SUCCESS'
                                THEN 1
                                ELSE 0
                            END
                        )
                    FROM events
                    WHERE action = ?
                    """,
                    (action.upper(),)
                )

            else:

                cursor.execute(
                    """
                    SELECT
                        COUNT(*),
                        SUM(
                            CASE
                                WHEN status = 'SUCCESS'
                                THEN 1
                                ELSE 0
                            END
                        )
                    FROM events
                    """
                )

            total, successful = cursor.fetchone()

            if total == 0:
                return 0.0

            successful = successful or 0

            return round(
                (successful / total) * 100,
                3
            )

        finally:

            connection.close()

    # ==================================================
    # AVERAGE LATENCY
    # ==================================================

    def get_average_latency(self, action):

        connection = self._get_connection()

        try:

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT AVG(latency_ms)
                FROM events
                WHERE action = ?
                AND status = 'SUCCESS'
                AND latency_ms IS NOT NULL
                """,
                (action.upper(),)
            )

            result = cursor.fetchone()[0]

            if result is None:
                return 0.0

            return round(result, 3)

        finally:

            connection.close()

    # ==================================================
    # PERCENTILE LATENCY
    # ==================================================

    def get_percentile_latency(
        self,
        action,
        percentile=95
    ):

        connection = self._get_connection()

        try:

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT latency_ms
                FROM events
                WHERE action = ?
                AND status = 'SUCCESS'
                AND latency_ms IS NOT NULL
                ORDER BY latency_ms
                """,
                (action.upper(),)
            )

            rows = cursor.fetchall()

            if not rows:
                return 0.0

            values = [
                row[0]
                for row in rows
            ]

            index = int(
                (percentile / 100)
                * (len(values) - 1)
            )

            return round(
                values[index],
                3
            )

        finally:

            connection.close()

    # ==================================================
    # TOTAL OPERATIONS
    # ==================================================

    def get_total_operations(self, action=None):

        connection = self._get_connection()

        try:

            cursor = connection.cursor()

            if action:

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM events
                    WHERE action = ?
                    """,
                    (action.upper(),)
                )

            else:

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM events
                    """
                )

            return cursor.fetchone()[0]

        finally:

            connection.close()

    # ==================================================
    # SLI SUMMARY
    # ==================================================

    def get_summary(self):

        return {

            "pause": {
                "total":
                    self.get_total_operations(
                        "PAUSE"
                    ),

                "success_rate":
                    self.get_success_rate(
                        "PAUSE"
                    ),

                "avg_latency_ms":
                    self.get_average_latency(
                        "PAUSE"
                    ),

                "p95_latency_ms":
                    self.get_percentile_latency(
                        "PAUSE",
                        95
                    )
            },

            "resume": {
                "total":
                    self.get_total_operations(
                        "RESUME"
                    ),

                "success_rate":
                    self.get_success_rate(
                        "RESUME"
                    ),

                "avg_latency_ms":
                    self.get_average_latency(
                        "RESUME"
                    ),

                "p95_latency_ms":
                    self.get_percentile_latency(
                        "RESUME",
                        95
                    )
            }
        }