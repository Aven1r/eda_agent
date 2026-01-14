import sys

from loguru import logger

logger.remove()
## Uncomment to log into local folder
# logger.add(
#     "logs/{time:YYYY-MM-DD}.log",
#     level="DEBUG",
#     rotation=datetime.time(0, 0, 0),
#     encoding="utf-8",
#     enqueue=True,
#     backtrace=True,
#     diagnose=True,
# )

logger.add(
    sys.stdout,
    level="INFO",
    enqueue=True,
    backtrace=False,
    diagnose=True,
)
