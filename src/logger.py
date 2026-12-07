
import logging
from pathlib import Path

from src.config import BASE_DIR


def get_logger(name: str = "retail_pipeline") -> logging.Logger:
    """Create a logger that writes to both the console and a log file."""

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)

    log_directory = BASE_DIR / "logs"
    log_directory.mkdir(parents=True, exist_ok=True)

    log_file = log_directory / "pipeline.log"

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Write logs to the terminal
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Write logs to a file
    file_handler = logging.FileHandler(
        log_file,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger
