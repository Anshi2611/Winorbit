import time
import psutil

from utils.logger import logger
from monitoring.prometheus_metrics import PrometheusMetrics


class BatteryMonitor:

    def __init__(self, dispatcher, interval=10):

        self.dispatcher = dispatcher
        self.interval = interval

        self.last_state = None
        self.was_plugged = None

        logger.info("Battery Monitor initialized")

    def get_battery_state(self, percentage):

        if percentage <= 25:
            return "CRITICAL"

        elif percentage <= 50:
            return "LOW"

        elif percentage <= 75:
            return "MODERATE"

        else:
            return "GOOD"

    def start(self):

        logger.info("Battery Monitor Started")

        while True:

            battery = psutil.sensors_battery()

            if battery is None:
                logger.warning(
                    "Battery information unavailable."
                )
                return

            percentage = battery.percent
            plugged = battery.power_plugged

            # =================================
            # PROMETHEUS
            # =================================

            PrometheusMetrics.set_battery(
                percentage,
                plugged
            )

            # =================================
            # BATTERY STATE
            # =================================

            current_state = self.get_battery_state(
                percentage
            )

            # ---------------------------------
            # Initial battery information
            # ---------------------------------

            if self.last_state is None:

                logger.info(
                    f"Battery: {percentage}% | "
                    f"State: {current_state} | "
                    f"Charging: {plugged}"
                )

            # ---------------------------------
            # Detect battery state change
            # ---------------------------------

            if current_state != self.last_state:

                logger.info(
                    f"Battery State Changed: "
                    f"{self.last_state} -> {current_state} "
                    f"({percentage}%)"
                )

                self.dispatcher.dispatch(
                    f"BATTERY_{current_state}",
                    {
                        "percentage": percentage,
                        "state": current_state,
                        "plugged": plugged
                    }
                )

                self.last_state = current_state

            # ---------------------------------
            # Detect charger connection
            # ---------------------------------

            if (
                self.was_plugged is not None
                and plugged
                and not self.was_plugged
            ):

                logger.success(
                    f"AC Power Connected "
                    f"[Battery: {percentage}%]"
                )

                self.dispatcher.dispatch(
                    "POWER_RESTORED",
                    {
                        "percentage": percentage
                    }
                )

            # ---------------------------------
            # Detect charger disconnection
            # ---------------------------------

            elif (
                self.was_plugged is not None
                and not plugged
                and self.was_plugged
            ):

                logger.warning(
                    f"AC Power Disconnected "
                    f"[Battery: {percentage}%]"
                )

                self.dispatcher.dispatch(
                    "POWER_DISCONNECTED",
                    {
                        "percentage": percentage
                    }
                )

            self.was_plugged = plugged

            time.sleep(self.interval)