import logging
import os


def configure_logging(level_name: str | None = None) -> None:
	level_str = (level_name or os.environ.get("LOG_LEVEL") or "INFO").upper()
	level = getattr(logging, level_str, logging.INFO)
	logging.basicConfig(
		level=level,
		format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
	)