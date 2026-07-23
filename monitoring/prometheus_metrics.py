from prometheus_client import Counter, Gauge, Histogram

from utils.logger import logger


# ============================================================
# WINORBIT PROMETHEUS METRICS
# ============================================================


# ------------------------------------------------------------
# POLICY / DOCKER ACTION METRICS
# ------------------------------------------------------------

ACTIONS_TOTAL = Counter(
    "winorbit_actions_total",
    "Total number of container actions executed by WinOrbit",
    ["action", "container", "status"]
)


ACTION_FAILURES_TOTAL = Counter(
    "winorbit_action_failures_total",
    "Total number of failed container actions",
    ["action", "container"]
)


ACTION_LATENCY = Histogram(
    "winorbit_action_latency_ms",
    "Latency of container actions in milliseconds",
    ["action", "container"],
    buckets=(
        10,
        25,
        50,
        75,
        100,
        150,
        200,
        300,
        500,
        1000,
        float("inf")
    )
)


# ------------------------------------------------------------
# SYSTEM RESOURCE METRICS
# ------------------------------------------------------------

CPU_USAGE = Gauge(
    "winorbit_cpu_usage_percent",
    "Current host CPU usage percentage"
)


MEMORY_USAGE = Gauge(
    "winorbit_memory_usage_percent",
    "Current host memory usage percentage"
)


BATTERY_PERCENT = Gauge(
    "winorbit_battery_percent",
    "Current battery percentage"
)


BATTERY_CHARGING = Gauge(
    "winorbit_battery_charging",
    "Battery charging state: 1 if charging, otherwise 0"
)


# ------------------------------------------------------------
# CONTAINER METRICS
# ------------------------------------------------------------

MANAGED_CONTAINERS = Gauge(
    "winorbit_containers_managed",
    "Number of containers managed by WinOrbit"
)


CONTAINER_RUNNING = Gauge(
    "winorbit_container_running",
    "Container running state: 1 if running, otherwise 0",
    ["container"]
)


CONTAINER_PAUSED = Gauge(
    "winorbit_container_paused",
    "Container paused state: 1 if paused, otherwise 0",
    ["container"]
)


# ------------------------------------------------------------
# CONSTRAINT METRICS
# ------------------------------------------------------------

ACTIVE_CONSTRAINTS = Gauge(
    "winorbit_active_constraints",
    "Number of active pause constraints for a container",
    ["container"]
)


# ------------------------------------------------------------
# POLICY EVENT METRICS
# ------------------------------------------------------------

POLICY_EVENTS_TOTAL = Counter(
    "winorbit_policy_events_total",
    "Total number of policy events received",
    ["event"]
)


# ============================================================
# HELPER CLASS
# ============================================================

class PrometheusMetrics:

    def __init__(self):

        logger.info(
            "Prometheus Metrics initialized"
        )

    # ========================================================
    # POLICY EVENTS
    # ========================================================

    @staticmethod
    def record_event(event_name):

        POLICY_EVENTS_TOTAL.labels(
            event=event_name
        ).inc()

    # ========================================================
    # ACTIONS
    # ========================================================

    @staticmethod
    def record_action(
        action,
        container,
        status,
        latency_ms=None
    ):

        action = action.upper()
        status = status.upper()

        ACTIONS_TOTAL.labels(
            action=action,
            container=container,
            status=status
        ).inc()

        if status != "SUCCESS":

            ACTION_FAILURES_TOTAL.labels(
                action=action,
                container=container
            ).inc()

        if latency_ms is not None:

            ACTION_LATENCY.labels(
                action=action,
                container=container
            ).observe(latency_ms)

    # ========================================================
    # CPU
    # ========================================================

    @staticmethod
    def set_cpu_usage(cpu_percent):

        CPU_USAGE.set(
            cpu_percent
        )

    # ========================================================
    # MEMORY
    # ========================================================

    @staticmethod
    def set_memory_usage(memory_percent):

        MEMORY_USAGE.set(
            memory_percent
        )

    # ========================================================
    # BATTERY
    # ========================================================

    @staticmethod
    def set_battery(
        percent,
        charging=False
    ):

        BATTERY_PERCENT.set(
            percent
        )

        BATTERY_CHARGING.set(
            1 if charging else 0
        )

    # ========================================================
    # MANAGED CONTAINERS
    # ========================================================

    @staticmethod
    def set_managed_containers(count):

        MANAGED_CONTAINERS.set(
            count
        )

    # ========================================================
    # CONTAINER STATE
    # ========================================================

    @staticmethod
    def set_container_state(
        container,
        running,
        paused
    ):

        CONTAINER_RUNNING.labels(
            container=container
        ).set(
            1 if running else 0
        )

        CONTAINER_PAUSED.labels(
            container=container
        ).set(
            1 if paused else 0
        )

    # ========================================================
    # ACTIVE CONSTRAINTS
    # ========================================================

    @staticmethod
    def set_active_constraints(
        container,
        count
    ):

        ACTIVE_CONSTRAINTS.labels(
            container=container
        ).set(
            count
        )