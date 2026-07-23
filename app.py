import threading

from prometheus_client import start_http_server

from docker_engine.docker_manager import DockerManager

from event_engine.dispatcher import EventDispatcher
from event_engine.windows_listener import WindowsListener

from policy_engine.policy_manager import PolicyManager

from monitoring.battery_monitor import BatteryMonitor
from monitoring.resource_monitor import ResourceMonitor

from utils.logger import logger


def main():

    # ======================================================
    # STARTUP
    # ======================================================

    logger.info("Starting WinOrbit...")

    # ======================================================
    # PROMETHEUS METRICS SERVER
    # ======================================================

    try:

        start_http_server(8001)

        logger.success(
            "Prometheus metrics available on port 8001"
        )

    except Exception as e:

        logger.error(
            f"Failed to start Prometheus server: {e}"
        )

    # ======================================================
    # DOCKER ENGINE
    # ======================================================

    docker = DockerManager()

    if not docker.is_available():

        logger.error(
            "Docker Engine unavailable. "
            "WinOrbit cannot continue."
        )

        return

    # ======================================================
    # EVENT DISPATCHER
    # ======================================================

    dispatcher = EventDispatcher()

    # ======================================================
    # POLICY ENGINE
    # ======================================================

    policy = PolicyManager(
        docker
    )

    # ======================================================
    # REGISTER EVENTS
    # ======================================================

    events = [

        "SCREEN_LOCK",
        "SCREEN_UNLOCK",

        "BATTERY_GOOD",
        "BATTERY_MODERATE",
        "BATTERY_LOW",
        "BATTERY_CRITICAL",

        "POWER_RESTORED",
        "POWER_DISCONNECTED",

        "CPU_HIGH",
        "CPU_NORMAL",

        "MEMORY_HIGH",
        "MEMORY_NORMAL"
    ]

    for event_name in events:

        dispatcher.register(
            event_name,
            lambda data,
            event=event_name:
                policy.handle_event(
                    event,
                    data
                )
        )

    # ======================================================
    # WINDOWS EVENT LISTENER
    # ======================================================

    windows_listener = WindowsListener(
        dispatcher
    )

    windows_thread = threading.Thread(
        target=windows_listener.start,
        name="WindowsListener",
        daemon=True
    )

    # ======================================================
    # BATTERY MONITOR
    # ======================================================

    battery_monitor = BatteryMonitor(
        dispatcher
    )

    battery_thread = threading.Thread(
        target=battery_monitor.start,
        name="BatteryMonitor",
        daemon=True
    )

    # ======================================================
    # RESOURCE MONITOR
    # ======================================================

    resource_monitor = ResourceMonitor(
        dispatcher,
        cpu_threshold=90,
        memory_threshold=85,
        interval=5
    )

    resource_thread = threading.Thread(
        target=resource_monitor.start,
        name="ResourceMonitor",
        daemon=True
    )

    # ======================================================
    # START BACKGROUND SERVICES
    # ======================================================

    windows_thread.start()

    battery_thread.start()

    resource_thread.start()

    # ======================================================
    # DISPLAY CONTAINERS
    # ======================================================

    try:

        containers = (
            docker.list_running_containers()
        )

        logger.success(
            f"{len(containers)} "
            f"running container(s):"
        )

        for container in containers:

            logger.info(
                f"Container -> "
                f"{container.name}"
            )

    except Exception as e:

        logger.error(
            f"Failed to list containers: {e}"
        )

    # ======================================================
    # WINORBIT READY
    # ======================================================

    logger.success(
        "WinOrbit is running..."
    )

    logger.info(
        "Prometheus -> "
        "http://127.0.0.1:8001"
    )

    # ======================================================
    # KEEP APPLICATION ALIVE
    # ======================================================

    try:

        input(
            "Press ENTER to exit...\n"
        )

    except KeyboardInterrupt:

        logger.info(
            "Keyboard interrupt received."
        )

    # ======================================================
    # SHUTDOWN
    # ======================================================

    logger.info(
        "Stopping WinOrbit..."
    )

    try:

        windows_listener.stop()

    except Exception as e:

        # Hidden Win32 window belongs to the listener
        # thread, so Windows may reject DestroyWindow
        # from the main thread during shutdown.
        logger.warning(
            f"Windows Listener "
            f"shutdown warning: {e}"
        )

    logger.success(
        "WinOrbit stopped."
    )


# ==========================================================
# ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    main()