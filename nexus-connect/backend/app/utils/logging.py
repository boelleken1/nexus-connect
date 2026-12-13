import logging
import re
from collections import deque
from datetime import datetime, timezone

SECRET_URI = re.compile(r"(mongodb(?:\+srv)?://)[^@\s]+@")


class RingBufferHandler(logging.Handler):
    def __init__(self, capacity: int = 2000) -> None:
        super().__init__()
        self.records: deque[dict] = deque(maxlen=capacity)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = SECRET_URI.sub(r"\1***@", record.getMessage())
            if record.exc_info and record.exc_info[1]:
                message += f" [{type(record.exc_info[1]).__name__}]"
            self.records.append(
                {
                    "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
                    "level": record.levelname.lower(),
                    "source": record.name,
                    "message": message,
                    "levelno": record.levelno,
                }
            )
        except Exception:
            self.handleError(record)

    def snapshot(self, category: str, limit: int) -> list[dict]:
        if category == "api":
            rows = [r for r in self.records if r["source"] == "nexus.api"]
        else:
            rows = [r for r in self.records if r["levelno"] >= logging.ERROR]
        return [{k: v for k, v in r.items() if k != "levelno"} for r in reversed(rows)][:limit]


ring = RingBufferHandler()


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    root = logging.getLogger()
    if ring not in root.handlers:
        root.addHandler(ring)
