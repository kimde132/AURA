import logging
import sys


_DEFAULT_FORMAT = "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
_DEFAULT_DATEFMT = "%H:%M:%S"
_NOISY_LIBRARY_LOGGERS = (
    "httpx",
    "httpcore",
    "urllib3",
    "transformers",
    "huggingface_hub",
    "accelerate",
)


def _make_stream_unicode_safe(stream):
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    return stream


def setup_logging(level: str = "INFO") -> None:
    normalized_level = level.upper()
    numeric_level = getattr(logging, normalized_level, logging.INFO)
    _make_stream_unicode_safe(sys.stdout)
    _make_stream_unicode_safe(sys.stderr)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    formatter = logging.Formatter(_DEFAULT_FORMAT, datefmt=_DEFAULT_DATEFMT)
    stream_handler = None
    for handler in root_logger.handlers:
        if getattr(handler, "_ai_runtime_handler", False):
            stream_handler = handler
            break

    if stream_handler is None:
        stream_handler = logging.StreamHandler(sys.stdout)
        stream_handler._ai_runtime_handler = True
        root_logger.addHandler(stream_handler)

    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(numeric_level)

    for logger_name in _NOISY_LIBRARY_LOGGERS:
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def log(message: str) -> None:
    get_logger("ai").info(message)
