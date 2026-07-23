from utils.logger import logger


class EventDispatcher:

    def __init__(self):
        self.handlers = {}

    def register(self, event_name, handler):

        if event_name not in self.handlers:
            self.handlers[event_name] = []

        self.handlers[event_name].append(handler)

        logger.info(f"Registered handler for {event_name}")

    def dispatch(self, event_name, data=None):

        logger.info(f"Dispatching event -> {event_name}")

        if event_name not in self.handlers:
            logger.warning(f"No handler registered for {event_name}")
            return

        for handler in self.handlers[event_name]:
            handler(data)