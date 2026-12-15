"""Structured JSON logging.

Every log line is a single JSON object on stdout. Docker captures stdout,
Grafana Alloy reads it from the Docker socket and ships it to Loki, where the
`level` field becomes a label we can filter on.
"""

import json
import logging
import sys
from datetime import datetime, timezone

# Attributes that exist on every LogRecord; anything else was passed via `extra=`.
_STANDARD_ATTRS = set(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {
    "message",
    "asctime",
    "taskName",
}


class JsonFormatter(logging.Formatter):
    def __init__(self, team: str = "") -> None:
        super().__init__()
        self.team = team

    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
        }
        if self.team:
            entry["team"] = self.team
        for key, value in vars(record).items():
            if key not in _STANDARD_ATTRS and not key.startswith("_"):
                entry[key] = value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging(level: str = "INFO", team: str = "") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(team=team))

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())

    # We write our own access log line per request, so silence uvicorn's.
    logging.getLogger("uvicorn.access").disabled = True
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
