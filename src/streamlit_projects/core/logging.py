import contextlib
import logging
import os
import sys
import uuid
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from pathlib import Path

from streamlit_projects.core.paths import ensure_dir, project_root

_run_id: ContextVar[str] = ContextVar("run_id", default="-")


class RunIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.run_id = _run_id.get()
        return True


def log_dir() -> Path:
    return ensure_dir(Path(os.getenv("APP_LOG_DIR", str(project_root() / "logs"))))


def log_level() -> int:
    return logging.getLevelName(os.getenv("APP_LOG_LEVEL", "INFO").upper())


def configure_logging() -> None:
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s run_id=%(run_id)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    run_filter = RunIdFilter()
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level())

    for handler in list(root_logger.handlers):
        if getattr(handler, "_streamlit_projects_handler", False):
            root_logger.removeHandler(handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(run_filter)
    console_handler._streamlit_projects_handler = True

    file_handler = RotatingFileHandler(
        log_dir() / "streamlit-projects.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=10,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(run_filter)
    file_handler._streamlit_projects_handler = True

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def new_run_id() -> str:
    return uuid.uuid4().hex[:8]


@contextlib.contextmanager
def logging_run(run_id: str):
    token = _run_id.set(run_id)
    try:
        yield
    finally:
        _run_id.reset(token)
