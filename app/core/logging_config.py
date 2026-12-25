"""Standard-library logging configuration."""

import logging


def configure_logging(log_level: str) -> None:
    """Configure concise, consistent application logging."""
    # Replace raw query-string access logs with route-based audit logs.
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
