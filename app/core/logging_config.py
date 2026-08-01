"""Standard-library logging configuration."""

import logging


def configure_logging(log_level: str) -> None:
    """Configure concise, consistent application logging."""
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
