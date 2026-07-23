from sre.sli_engine import SLIEngine
from utils.logger import logger


class SLOEngine:

    def __init__(self):

        self.sli = SLIEngine()

        # ----------------------------------------------
        # SLO definitions
        # ----------------------------------------------

        self.slos = {

            "pause_latency": {
                "action": "PAUSE",
                "target_percent": 99.0,
                "latency_target_ms": 100.0
            },

            "resume_latency": {
                "action": "RESUME",
                "target_percent": 99.0,
                "latency_target_ms": 200.0
            },

            "pause_success": {
                "action": "PAUSE",
                "target_percent": 99.9
            },

            "resume_success": {
                "action": "RESUME",
                "target_percent": 99.9
            }
        }

        logger.info(
            "SLO Engine initialized"
        )

    # ==================================================
    # LATENCY SLO
    # ==================================================

    def evaluate_latency_slo(
        self,
        action,
        latency_target_ms,
        target_percent
    ):

        connection = self.sli._get_connection()

        try:

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM events
                WHERE action = ?
                AND status = 'SUCCESS'
                AND latency_ms IS NOT NULL
                """,
                (action,)
            )

            total = cursor.fetchone()[0]

            if total == 0:

                return {
                    "action": action,
                    "total": 0,
                    "compliant": 0,
                    "compliance_percent": 0.0,
                    "target_percent": target_percent,
                    "latency_target_ms": latency_target_ms,
                    "status": "NO_DATA"
                }

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM events
                WHERE action = ?
                AND status = 'SUCCESS'
                AND latency_ms <= ?
                """,
                (
                    action,
                    latency_target_ms
                )
            )

            compliant = cursor.fetchone()[0]

            compliance_percent = (
                compliant / total
            ) * 100

            status = (
                "HEALTHY"
                if compliance_percent >= target_percent
                else "VIOLATED"
            )

            return {
                "action": action,
                "total": total,
                "compliant": compliant,
                "compliance_percent": round(
                    compliance_percent,
                    3
                ),
                "target_percent": target_percent,
                "latency_target_ms": latency_target_ms,
                "status": status
            }

        finally:

            connection.close()

    # ==================================================
    # SUCCESS RATE SLO
    # ==================================================

    def evaluate_success_slo(
        self,
        action,
        target_percent
    ):

        total = (
            self.sli.get_total_operations(
                action
            )
        )

        success_rate = (
            self.sli.get_success_rate(
                action
            )
        )

        if total == 0:

            return {
                "action": action,
                "total": 0,
                "success_rate": 0.0,
                "target_percent": target_percent,
                "status": "NO_DATA"
            }

        status = (
            "HEALTHY"
            if success_rate >= target_percent
            else "VIOLATED"
        )

        return {
            "action": action,
            "total": total,
            "success_rate": success_rate,
            "target_percent": target_percent,
            "status": status
        }

    # ==================================================
    # ERROR BUDGET
    # ==================================================

    def calculate_error_budget(
        self,
        action,
        target_percent
    ):

        total = (
            self.sli.get_total_operations(
                action
            )
        )

        if total == 0:

            return {
                "action": action,
                "total_operations": 0,
                "allowed_failures": 0.0,
                "actual_failures": 0,
                "remaining_budget": 0.0,
                "budget_percent_remaining": 0.0,
                "status": "NO_DATA"
            }

        success_rate = (
            self.sli.get_success_rate(
                action
            )
        )

        # Example:
        #
        # SLO = 99%
        # Error budget = 1%

        error_budget_percent = (
            100 - target_percent
        )

        allowed_failures = (
            total
            * error_budget_percent
            / 100
        )

        successful_operations = (
            total
            * success_rate
            / 100
        )

        actual_failures = (
            total - successful_operations
        )

        remaining_budget = (
            allowed_failures
            - actual_failures
        )

        # Do not display negative remaining percentage
        if allowed_failures > 0:

            budget_percent_remaining = (
                remaining_budget
                / allowed_failures
            ) * 100

        else:

            budget_percent_remaining = 0.0

        status = (
            "AVAILABLE"
            if remaining_budget >= 0
            else "EXHAUSTED"
        )

        return {
            "action": action,

            "total_operations": total,

            "error_budget_percent":
                round(
                    error_budget_percent,
                    4
                ),

            "allowed_failures":
                round(
                    allowed_failures,
                    3
                ),

            "actual_failures":
                round(
                    actual_failures,
                    3
                ),

            "remaining_budget":
                round(
                    remaining_budget,
                    3
                ),

            "budget_percent_remaining":
                round(
                    max(
                        budget_percent_remaining,
                        0
                    ),
                    2
                ),

            "status": status
        }

    # ==================================================
    # FULL SLO REPORT
    # ==================================================

    def get_report(self):

        pause_latency = (
            self.evaluate_latency_slo(
                action="PAUSE",
                latency_target_ms=100,
                target_percent=99
            )
        )

        resume_latency = (
            self.evaluate_latency_slo(
                action="RESUME",
                latency_target_ms=200,
                target_percent=99
            )
        )

        pause_success = (
            self.evaluate_success_slo(
                action="PAUSE",
                target_percent=99.9
            )
        )

        resume_success = (
            self.evaluate_success_slo(
                action="RESUME",
                target_percent=99.9
            )
        )

        pause_error_budget = (
            self.calculate_error_budget(
                action="PAUSE",
                target_percent=99.9
            )
        )

        resume_error_budget = (
            self.calculate_error_budget(
                action="RESUME",
                target_percent=99.9
            )
        )

        return {

            "pause_latency_slo":
                pause_latency,

            "resume_latency_slo":
                resume_latency,

            "pause_success_slo":
                pause_success,

            "resume_success_slo":
                resume_success,

            "pause_error_budget":
                pause_error_budget,

            "resume_error_budget":
                resume_error_budget
        }