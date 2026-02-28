"""Structured JSON logging for observability."""

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Default log file path (relative to current working directory)
DEFAULT_LOG_FILE = Path("logs/app.log")

# Log level from environment: LOG_LEVEL=DEBUG for verbose, LOG_LEVEL=INFO (default) for production
LOG_LEVEL_ENV = os.environ.get("LOG_LEVEL", "INFO").upper()
LOG_LEVEL = getattr(logging, LOG_LEVEL_ENV, logging.INFO)


class StructuredFormatter(logging.Formatter):
    """Format log records as JSON with structured fields."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": getattr(record, "event", record.getMessage()),
            "message": record.getMessage(),
            "level": record.levelname,
        }
        if hasattr(record, "trace_id"):
            log_entry["trace_id"] = record.trace_id
        if hasattr(record, "provider"):
            log_entry["provider"] = record.provider
        if hasattr(record, "model"):
            log_entry["model"] = record.model
        if hasattr(record, "latency_ms") and record.latency_ms is not None:
            log_entry["latency_ms"] = record.latency_ms
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
            log_entry["traceback"] = self.formatException(record.exc_info)
        # Include any extra attributes (e.g. node, issue_type, decision)
        _standard = {"name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName", "sinfo", "message", "thread", "threadName", "processName", "process", "getMessage", "event", "trace_id", "provider", "model", "latency_ms", "created", "msecs", "relativeCreated"}
        for key, value in record.__dict__.items():
            if key in _standard or value is None:
                continue
            if key == "extra" and isinstance(value, dict):
                for k, v in value.items():
                    if v is not None:
                        log_entry[k] = v
            else:
                log_entry[key] = value
        return json.dumps(log_entry)


def get_logger(name: str, log_file: Path | str | None = None) -> logging.Logger:
    """Return a logger that writes structured JSON to console and to a file.

    Log level is taken from LOG_LEVEL env (default INFO). Set LOG_LEVEL=DEBUG
    to see debug logs (e.g. node input/output); in production use INFO only.
    Log file path can be set via LOG_FILE env or log_file argument.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        formatter = StructuredFormatter()
        # Console
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        # File: explicit arg > LOG_FILE env > default
        if log_file is not None:
            file_path = Path(log_file)
        elif os.environ.get("LOG_FILE"):
            file_path = Path(os.environ["LOG_FILE"])
        else:
            file_path = DEFAULT_LOG_FILE
        file_path = file_path.resolve()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(file_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.setLevel(LOG_LEVEL)
    return logger


def log_structured(
    logger: logging.Logger,
    event: str,
    *,
    trace_id: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    latency_ms: float | None = None,
    level: int = logging.INFO,
    **extra: Any,
) -> None:
    """Emit a structured log entry with optional fields."""
    extra_dict: dict[str, Any] = {"event": event, **extra}
    if trace_id is not None:
        extra_dict["trace_id"] = trace_id
    if provider is not None:
        extra_dict["provider"] = provider
    if model is not None:
        extra_dict["model"] = model
    if latency_ms is not None:
        extra_dict["latency_ms"] = round(latency_ms, 2)
    logger.log(level, event, extra=extra_dict)
