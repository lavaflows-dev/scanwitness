"""Per-run logging without mutating an application's root logger."""

from __future__ import annotations

import logging
from pathlib import Path


def create_run_logger(output_dir: Path, *, verbose: bool = False) -> logging.Logger:
    """Create a private file logger for one comparison run."""

    logger = logging.getLogger(f"scanwitness.run.{id(output_dir)}")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.propagate = False
    logger.handlers.clear()
    handler = logging.FileHandler(output_dir / "analysis.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger


def close_run_logger(logger: logging.Logger) -> None:
    """Flush and close handlers owned by a run logger."""

    for handler in tuple(logger.handlers):
        handler.flush()
        handler.close()
        logger.removeHandler(handler)
