import time
import psutil

from utils.logger import logger
from monitoring.prometheus_metrics import PrometheusMetrics


class ResourceMonitor:

    def __init__(
        self,
        dispatcher,
        cpu_threshold=90,
        memory_threshold=85,
        interval=5
    ):
        self.dispatcher = dispatcher

        self.cpu_threshold = cpu_threshold
        self.memory_threshold = memory_threshold
        self.interval = interval

        self.cpu_pressure_active = False
        self.memory_pressure_active = False

        logger.info(
            f"Resource Monitor initialized "
            f"[CPU: {cpu_threshold}% | "
            f"RAM: {memory_threshold}%]"
        )

    def start(self):

        logger.info("Resource Monitor Started")

        while True:

            try:

                # ======================================
                # READ SYSTEM RESOURCES
                # ======================================

                cpu_percent = psutil.cpu_percent(
                    interval=1
                )

                memory = psutil.virtual_memory()
                memory_percent = memory.percent

                # ======================================
                # PROMETHEUS METRICS
                # ======================================

                PrometheusMetrics.set_cpu_usage(
                    cpu_percent
                )

                PrometheusMetrics.set_memory_usage(
                    memory_percent
                )

                # ======================================
                # CPU PRESSURE
                # ======================================

                if (
                    cpu_percent >= self.cpu_threshold
                    and not self.cpu_pressure_active
                ):

                    logger.warning(
                        f"High CPU detected: "
                        f"{cpu_percent}%"
                    )

                    self.dispatcher.dispatch(
                        "CPU_HIGH",
                        {
                            "cpu_percent": cpu_percent
                        }
                    )

                    self.cpu_pressure_active = True

                # ======================================
                # CPU RECOVERY
                # ======================================

                elif (
                    cpu_percent < self.cpu_threshold
                    and self.cpu_pressure_active
                ):

                    logger.success(
                        f"CPU recovered: "
                        f"{cpu_percent}%"
                    )

                    self.dispatcher.dispatch(
                        "CPU_NORMAL",
                        {
                            "cpu_percent": cpu_percent
                        }
                    )

                    self.cpu_pressure_active = False

                # ======================================
                # MEMORY PRESSURE
                # ======================================

                if (
                    memory_percent >= self.memory_threshold
                    and not self.memory_pressure_active
                ):

                    logger.warning(
                        f"Memory pressure detected: "
                        f"{memory_percent}%"
                    )

                    self.dispatcher.dispatch(
                        "MEMORY_HIGH",
                        {
                            "memory_percent":
                                memory_percent,

                            "available_mb":
                                round(
                                    memory.available
                                    / (1024 * 1024),
                                    2
                                )
                        }
                    )

                    self.memory_pressure_active = True

                # ======================================
                # MEMORY RECOVERY
                # ======================================

                elif (
                    memory_percent < self.memory_threshold
                    and self.memory_pressure_active
                ):

                    logger.success(
                        f"Memory recovered: "
                        f"{memory_percent}%"
                    )

                    self.dispatcher.dispatch(
                        "MEMORY_NORMAL",
                        {
                            "memory_percent":
                                memory_percent
                        }
                    )

                    self.memory_pressure_active = False

                time.sleep(self.interval)

            except Exception as e:

                logger.error(
                    f"Resource Monitor Error: {e}"
                )

                time.sleep(self.interval)