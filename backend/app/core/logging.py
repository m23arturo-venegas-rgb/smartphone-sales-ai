"""Logging estructurado con filtro que enmascara posibles secretos."""

from __future__ import annotations

import logging
import re

_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|password|secret|token|authorization)(\s*[=:]\s*)(\S+)"),
    re.compile(r"(AKIA|ASIA)[0-9A-Z]{16}"),
    re.compile(r"(postgresql\+?\w*://[^:/\s]+:)([^@\s]+)(@)"),
]


def redact(text: str) -> str:
    text = _SECRET_PATTERNS[0].sub(r"\1\2***", text)
    text = _SECRET_PATTERNS[1].sub("***AWS_KEY***", text)
    return _SECRET_PATTERNS[2].sub(r"\1***\3", text)


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # Primero se formatea (respeta %d, %.1f…), luego se enmascara el texto final.
        record.msg = redact(record.getMessage())
        record.args = None
        return True


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
