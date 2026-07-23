import docker
from docker.errors import DockerException, NotFound, APIError

from utils.logger import logger


class DockerManager:

    def __init__(self):
        self.client = None

        try:
            self.client = docker.from_env()
            self.client.ping()

            logger.success("Connected to Docker Engine")

        except DockerException as e:
            logger.error(f"Docker Connection Failed: {e}")
            self.client = None

    # --------------------------------------------------
    # Docker Availability
    # --------------------------------------------------

    def is_available(self):

        if self.client is None:
            logger.error(
                "Docker Engine is unavailable. "
                "Cannot perform container operation."
            )
            return False

        return True

    # --------------------------------------------------
    # List Running Containers
    # --------------------------------------------------

    def list_running_containers(self):

        if not self.is_available():
            return []

        try:
            return self.client.containers.list()

        except APIError as e:
            logger.error(f"Failed to list containers: {e}")
            return []

    # --------------------------------------------------
    # Pause Container
    # --------------------------------------------------

    def pause_container(self, container_name):

        if not self.is_available():
            return False

        try:
            container = self.client.containers.get(container_name)

            # Get latest state from Docker
            container.reload()

            if container.attrs["State"]["Paused"]:
                logger.info(
                    f"Container '{container_name}' is already paused."
                )
                return True

            if not container.attrs["State"]["Running"]:
                logger.warning(
                    f"Container '{container_name}' is not running. "
                    "Cannot pause it."
                )
                return False

            container.pause()

            logger.success(
                f"Container '{container_name}' paused."
            )

            return True

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to pause container '{container_name}': {e}"
            )

        return False

    # --------------------------------------------------
    # Resume Container
    # --------------------------------------------------

    def resume_container(self, container_name):

        if not self.is_available():
            return False

        try:
            container = self.client.containers.get(container_name)

            container.reload()

            if not container.attrs["State"]["Paused"]:

                if container.attrs["State"]["Running"]:
                    logger.info(
                        f"Container '{container_name}' is already running."
                    )
                else:
                    logger.warning(
                        f"Container '{container_name}' is not paused."
                    )

                return True

            container.unpause()

            logger.success(
                f"Container '{container_name}' resumed."
            )

            return True

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to resume container '{container_name}': {e}"
            )

        return False

    # --------------------------------------------------
    # Stop Container
    # --------------------------------------------------

    def stop_container(self, container_name):

        if not self.is_available():
            return False

        try:
            container = self.client.containers.get(container_name)

            container.reload()

            if not container.attrs["State"]["Running"]:
                logger.info(
                    f"Container '{container_name}' is already stopped."
                )
                return True

            container.stop()

            logger.success(
                f"Container '{container_name}' stopped."
            )

            return True

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to stop container '{container_name}': {e}"
            )

        return False

    # --------------------------------------------------
    # Start Container
    # --------------------------------------------------

    def start_container(self, container_name):

        if not self.is_available():
            return False

        try:
            container = self.client.containers.get(container_name)

            container.reload()

            if container.attrs["State"]["Running"]:
                logger.info(
                    f"Container '{container_name}' is already running."
                )
                return True

            container.start()

            logger.success(
                f"Container '{container_name}' started."
            )

            return True

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to start container '{container_name}': {e}"
            )

        return False

    # --------------------------------------------------
    # Restart Container
    # --------------------------------------------------

    def restart_container(self, container_name):

        if not self.is_available():
            return False

        try:
            container = self.client.containers.get(container_name)

            container.restart()

            logger.success(
                f"Container '{container_name}' restarted."
            )

            return True

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to restart container '{container_name}': {e}"
            )

        return False

    # --------------------------------------------------
    # Inspect Container
    # --------------------------------------------------

    def inspect_container(self, container_name):

        if not self.is_available():
            return None

        try:
            container = self.client.containers.get(container_name)

            container.reload()

            return container.attrs

        except NotFound:
            logger.error(
                f"Container '{container_name}' not found."
            )

        except APIError as e:
            logger.error(
                f"Failed to inspect container '{container_name}': {e}"
            )

        return None