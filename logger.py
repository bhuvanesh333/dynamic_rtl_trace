"""File logging with optional console output for the RTL trace runner."""

import logging
from datetime import datetime
from pathlib import Path


LOG_FILE = Path(__file__).resolve().parent / "logs" / "run.log"
CONSOLE_LOGGING = False

logger = logging.getLogger("dynamic_rtl_trace")


def setup_logging():
    """Create a separate timestamped run log, preserving previous logs."""
    global LOG_FILE
    if logger.handlers:
        return LOG_FILE

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE = LOG_FILE.parent / datetime.now().strftime("run_%Y-%m-%d_%H-%M-%S_%f.log")
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        "%Y-%m-%d %H:%M:%S",
    )

    logger.setLevel(logging.INFO)
    logger.propagate = False

    handlers = [logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")]
    if CONSOLE_LOGGING:
        handlers.append(logging.StreamHandler())

    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return LOG_FILE


def log_yosys_output(output, stream):
    """Preserve every output line, marking explicit diagnostics by level."""
    for line in output.splitlines():
        lowered = line.lower()
        if (
            "error:" in lowered
            or "fatal:" in lowered
            or "build failed" in lowered
            or "std::bad_alloc" in lowered
        ):
            level = logging.ERROR
        elif "warning:" in lowered:
            level = logging.WARNING
        else:
            level = logging.INFO

        logger.log(level, "Yosys %s | %s", stream, line)
