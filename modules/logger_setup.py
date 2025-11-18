# logger_setup.py
import logging
import os
import queue
import sys
import threading
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join("memory", "logs")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_PATH = os.path.join(LOG_DIR, "gptishka.log")


class UILogHandler(logging.Handler):
    """Проброс логів у ваш UI (лаунчер). add_line — callable(str)."""

    def __init__(self, add_line=None):
        super().__init__()
        self.add_line = add_line
        self.q = queue.Queue()
        if add_line:
            t = threading.Thread(target=self._pump, daemon=True)
            t.start()

    def _pump(self):
        while True:
            msg = self.q.get()
            try:
                if self.add_line:
                    self.add_line(msg)
            except Exception:
                pass

    def emit(self, record):
        msg = self.format(record)
        try:
            self.q.put_nowait(msg)
        except Exception:
            pass


def get_logger(name="gptishka", add_ui_line=None, level=None):
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    level = level or os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(level)

    fmt = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s", "%H:%M:%S")

    # 1) У файл (ротуючий)
    fh = RotatingFileHandler(
        LOG_PATH, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    fh.setFormatter(fmt)
    fh.setLevel(level)
    logger.addHandler(fh)

    # 2) У стандартну консоль (якщо відкрита)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    sh.setLevel(level)
    logger.addHandler(sh)

    # 3) У лаунчер (панель/вікно)
    uh = UILogHandler(add_ui_line)
    uh.setFormatter(fmt)
    uh.setLevel(level)
    logger.addHandler(uh)

    # Лог усіх не перехоплених винятків
    def _excepthook(exc_type, exc, tb):
        import traceback

        logger.error(
            "Uncaught exception:\n%s",
            "".join(traceback.format_exception(exc_type, exc, tb)),
        )

    sys.excepthook = _excepthook

    # Форс-скидання буферів
    os.environ["PYTHONUNBUFFERED"] = "1"

    return logger
