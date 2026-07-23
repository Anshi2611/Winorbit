from utils.logger import logger


class ActionTracker:

    def __init__(self):

        # container_name -> set of active pause reasons
        #
        # Example:
        # {
        #     "winorbit-test": {
        #         "SCREEN_LOCK",
        #         "BATTERY_CRITICAL"
        #     }
        # }

        self.pause_constraints = {}

        logger.info(
            "Action Tracker initialized "
            "[Multi-constraint mode]"
        )

    # --------------------------------------------------
    # Add pause constraint
    # --------------------------------------------------

    def add_constraint(
        self,
        container_name,
        reason
    ):

        if container_name not in self.pause_constraints:
            self.pause_constraints[container_name] = set()

        self.pause_constraints[
            container_name
        ].add(reason)

        logger.info(
            f"Added pause constraint: "
            f"{container_name} "
            f"[Reason: {reason}]"
        )

    # --------------------------------------------------
    # Remove pause constraint
    # --------------------------------------------------

    def remove_constraint(
        self,
        container_name,
        reason
    ):

        if container_name not in self.pause_constraints:
            return

        self.pause_constraints[
            container_name
        ].discard(reason)

        logger.info(
            f"Removed pause constraint: "
            f"{container_name} "
            f"[Reason: {reason}]"
        )

        # Remove empty entry
        if not self.pause_constraints[container_name]:

            del self.pause_constraints[
                container_name
            ]

    # --------------------------------------------------
    # Check specific constraint
    # --------------------------------------------------

    def has_constraint(
        self,
        container_name,
        reason
    ):

        return reason in self.pause_constraints.get(
            container_name,
            set()
        )

    # --------------------------------------------------
    # Check whether ANY pause reason still exists
    # --------------------------------------------------

    def has_active_constraints(
        self,
        container_name
    ):

        return bool(
            self.pause_constraints.get(
                container_name
            )
        )

    # --------------------------------------------------
    # Get all reasons
    # --------------------------------------------------

    def get_constraints(
        self,
        container_name
    ):

        return self.pause_constraints.get(
            container_name,
            set()
        ).copy()

    # --------------------------------------------------
    # Debug / Dashboard use
    # --------------------------------------------------

    def get_all_constraints(self):

        return {
            name: list(reasons)
            for name, reasons
            in self.pause_constraints.items()
        }