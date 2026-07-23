from loguru import logger
import sys
import os

os.makedirs("logs", exist_ok=True)

logger.remove()

logger.add(
    sys.stdout,
    level="INFO",
    colorize=True
)

logger.add(
    "logs/winorbit.log",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    level="DEBUG"
)