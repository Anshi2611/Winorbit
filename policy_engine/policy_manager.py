import time

from models.priority import Priority
from policy_engine.config_loader import ConfigLoader
from state.action_tracker import ActionTracker
from storage.database import DatabaseManager
from utils.logger import logger


class PolicyManager:

    def __init__(self, docker_manager):

        self.docker = docker_manager

        # Load container and policy configuration
        self.containers = ConfigLoader.load_containers()
        self.policies = ConfigLoader.load_policies()

        # Tracks why containers are currently paused
        self.action_tracker = ActionTracker()

        # Persistent audit/event storage
        self.database = DatabaseManager()

        logger.success(
            f"Loaded {len(self.containers)} container(s) "
            f"and {len(self.policies)} policy(ies)."
        )

    # ==================================================
    # HANDLE EVENT
    # ==================================================

    def handle_event(self, event_name, data=None):

        event_name = event_name.upper()

        logger.info(
            f"Evaluating policies for event: {event_name}"
        )

        matching_policies = [
            policy
            for policy in self.policies
            if policy.enabled
            and policy.event == event_name
        ]

        if not matching_policies:

            logger.info(
                f"No action policy configured for event: "
                f"{event_name}"
            )

            return

        for policy in matching_policies:

            logger.info(
                f"Executing policy: {policy.name} "
                f"[Action: {policy.action}]"
            )

            self.execute_action(
                action=policy.action,
                target_priorities=policy.target_priorities,
                event_name=event_name
            )

    # ==================================================
    # EXECUTE ACTION
    # ==================================================

    def execute_action(
        self,
        action,
        target_priorities,
        event_name
    ):

        for container in self.containers:

            # ==========================================
            # BASIC ELIGIBILITY
            # ==========================================

            if not container.enabled:

                logger.info(
                    f"Skipping disabled container: "
                    f"{container.name}"
                )

                continue

            # CRITICAL containers are protected
            if container.priority == Priority.CRITICAL:

                logger.info(
                    f"Skipping critical container: "
                    f"{container.name}"
                )

                continue

            # Check whether this policy targets
            # the container's priority
            if container.priority not in target_priorities:

                logger.info(
                    f"Skipping {container.name} "
                    f"[Priority: {container.priority.value}] "
                    f"- not targeted by policy"
                )

                continue

            # ==========================================
            # PAUSE
            # ==========================================

            if action == "PAUSE":

                if not container.auto_pause:

                    logger.info(
                        f"Auto-pause disabled for "
                        f"{container.name}"
                    )

                    continue

                # Add event as an active pause constraint.
                #
                # Example:
                #
                # winorbit-test:
                # {
                #     SCREEN_LOCK,
                #     CPU_HIGH,
                #     MEMORY_HIGH
                # }

                self.action_tracker.add_constraint(
                    container.name,
                    event_name
                )

                logger.info(
                    f"Policy decision -> PAUSE "
                    f"{container.name} "
                    f"[Priority: {container.priority.value}] "
                    f"[Reason: {event_name}]"
                )

                # --------------------------------------
                # Measure Docker pause latency
                # --------------------------------------

                start_time = time.perf_counter()

                success = self.docker.pause_container(
                    container.name
                )

                latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

                status = (
                    "SUCCESS"
                    if success
                    else "FAILED"
                )

                # --------------------------------------
                # Store action in SQLite
                # --------------------------------------

                self.database.log_event(
                    event_name=event_name,
                    container_name=container.name,
                    action="PAUSE",
                    status=status,
                    latency_ms=round(
                        latency_ms,
                        3
                    ),
                    details=(
                        f"Priority="
                        f"{container.priority.value}"
                    )
                )

                # --------------------------------------
                # Result
                # --------------------------------------

                if success:

                    constraints = (
                        self.action_tracker.get_constraints(
                            container.name
                        )
                    )

                    logger.info(
                        f"Active constraints for "
                        f"{container.name}: "
                        f"{sorted(constraints)}"
                    )

                    logger.info(
                        f"Pause latency: "
                        f"{latency_ms:.2f} ms"
                    )

                else:

                    logger.warning(
                        f"Pause operation failed "
                        f"for {container.name}"
                    )

            # ==========================================
            # RESUME
            # ==========================================

            elif action == "RESUME":

                if not container.auto_resume:

                    logger.info(
                        f"Auto-resume disabled for "
                        f"{container.name}"
                    )

                    continue

                # Find which active constraints
                # this recovery event resolves.

                reasons_to_remove = (
                    self._get_constraints_to_clear(
                        container.name,
                        event_name
                    )
                )

                if not reasons_to_remove:

                    logger.info(
                        f"{event_name} does not clear "
                        f"any active constraint for "
                        f"{container.name}"
                    )

                    continue

                # --------------------------------------
                # Clear resolved constraints
                # --------------------------------------

                for reason in reasons_to_remove:

                    self.action_tracker.remove_constraint(
                        container.name,
                        reason
                    )

                # --------------------------------------
                # Other constraints still active?
                # --------------------------------------

                if self.action_tracker.has_active_constraints(
                    container.name
                ):

                    remaining = (
                        self.action_tracker.get_constraints(
                            container.name
                        )
                    )

                    logger.warning(
                        f"Container {container.name} "
                        f"remains paused. "
                        f"Active constraints: "
                        f"{sorted(remaining)}"
                    )

                    continue

                # --------------------------------------
                # No constraints remain
                # Safe to resume
                # --------------------------------------

                logger.info(
                    f"All pause constraints cleared "
                    f"for {container.name}"
                )

                logger.info(
                    f"Policy decision -> RESUME "
                    f"{container.name} "
                    f"[Event: {event_name}]"
                )

                # --------------------------------------
                # Measure Docker resume latency
                # --------------------------------------

                start_time = time.perf_counter()

                success = self.docker.resume_container(
                    container.name
                )

                latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

                status = (
                    "SUCCESS"
                    if success
                    else "FAILED"
                )

                # --------------------------------------
                # Store action in SQLite
                # --------------------------------------

                self.database.log_event(
                    event_name=event_name,
                    container_name=container.name,
                    action="RESUME",
                    status=status,
                    latency_ms=round(
                        latency_ms,
                        3
                    ),
                    details=(
                        "All pause constraints cleared"
                    )
                )

                # --------------------------------------
                # Result
                # --------------------------------------

                if success:

                    logger.success(
                        f"{container.name} "
                        f"safely resumed."
                    )

                    logger.info(
                        f"Resume latency: "
                        f"{latency_ms:.2f} ms"
                    )

                else:

                    logger.warning(
                        f"Resume operation failed "
                        f"for {container.name}"
                    )

            # ==========================================
            # STOP
            # ==========================================

            elif action == "STOP":

                logger.info(
                    f"Policy decision -> STOP "
                    f"{container.name} "
                    f"[Event: {event_name}]"
                )

                start_time = time.perf_counter()

                success = self.docker.stop_container(
                    container.name
                )

                latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

                status = (
                    "SUCCESS"
                    if success
                    else "FAILED"
                )

                self.database.log_event(
                    event_name=event_name,
                    container_name=container.name,
                    action="STOP",
                    status=status,
                    latency_ms=round(
                        latency_ms,
                        3
                    ),
                    details=(
                        f"Priority="
                        f"{container.priority.value}"
                    )
                )

                logger.info(
                    f"Stop latency: "
                    f"{latency_ms:.2f} ms"
                )

            # ==========================================
            # START
            # ==========================================

            elif action == "START":

                logger.info(
                    f"Policy decision -> START "
                    f"{container.name} "
                    f"[Event: {event_name}]"
                )

                start_time = time.perf_counter()

                success = self.docker.start_container(
                    container.name
                )

                latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

                status = (
                    "SUCCESS"
                    if success
                    else "FAILED"
                )

                self.database.log_event(
                    event_name=event_name,
                    container_name=container.name,
                    action="START",
                    status=status,
                    latency_ms=round(
                        latency_ms,
                        3
                    ),
                    details=(
                        f"Priority="
                        f"{container.priority.value}"
                    )
                )

                logger.info(
                    f"Start latency: "
                    f"{latency_ms:.2f} ms"
                )

            # ==========================================
            # RESTART
            # ==========================================

            elif action == "RESTART":

                logger.info(
                    f"Policy decision -> RESTART "
                    f"{container.name} "
                    f"[Event: {event_name}]"
                )

                start_time = time.perf_counter()

                success = self.docker.restart_container(
                    container.name
                )

                latency_ms = (
                    time.perf_counter() - start_time
                ) * 1000

                status = (
                    "SUCCESS"
                    if success
                    else "FAILED"
                )

                self.database.log_event(
                    event_name=event_name,
                    container_name=container.name,
                    action="RESTART",
                    status=status,
                    latency_ms=round(
                        latency_ms,
                        3
                    ),
                    details=(
                        f"Priority="
                        f"{container.priority.value}"
                    )
                )

                logger.info(
                    f"Restart latency: "
                    f"{latency_ms:.2f} ms"
                )

            # ==========================================
            # UNKNOWN ACTION
            # ==========================================

            else:

                logger.warning(
                    f"Unsupported policy action: "
                    f"{action}"
                )

    # ==================================================
    # RECOVERY EVENT → CONSTRAINT MAPPING
    # ==================================================

    def _get_constraints_to_clear(
        self,
        container_name,
        event_name
    ):

        reverse_events = {

            # Windows session
            "SCREEN_UNLOCK": [
                "SCREEN_LOCK"
            ],

            # Battery
            "POWER_RESTORED": [
                "BATTERY_LOW",
                "BATTERY_CRITICAL"
            ],

            # CPU
            "CPU_NORMAL": [
                "CPU_HIGH"
            ],

            # Memory
            "MEMORY_NORMAL": [
                "MEMORY_HIGH"
            ]
        }

        possible_reasons = reverse_events.get(
            event_name,
            []
        )

        active_constraints = (
            self.action_tracker.get_constraints(
                container_name
            )
        )

        reasons_to_remove = [
            reason
            for reason in possible_reasons
            if reason in active_constraints
        ]

        return reasons_to_remove

    # ==================================================
    # RELOAD CONFIG
    # ==================================================

    def reload_config(self):

        self.containers = (
            ConfigLoader.load_containers()
        )

        self.policies = (
            ConfigLoader.load_policies()
        )

        logger.success(
            f"Configuration reloaded: "
            f"{len(self.containers)} container(s), "
            f"{len(self.policies)} policy(ies)."
        )

    # ==================================================
    # GET ACTIVE CONSTRAINTS
    # ==================================================

    def get_active_constraints(self):

        return (
            self.action_tracker.get_all_constraints()
        )