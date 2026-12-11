import logging
import re

from app.security.url_redactor import redact_url_string


_URL_IN_LOG_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)


class PrivacyRedactingFilter(logging.Filter):
    """Scrubs sensitive query parameters and embedded credentials from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _URL_IN_LOG_RE.sub(lambda m: redact_url_string(m.group(0)), record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    _URL_IN_LOG_RE.sub(lambda m: redact_url_string(m.group(0)), arg)
                    if isinstance(arg, str)
                    else arg
                    for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: (
                        _URL_IN_LOG_RE.sub(lambda m: redact_url_string(m.group(0)), v)
                        if isinstance(v, str)
                        else v
                    )
                    for k, v in record.args.items()
                }
        return True


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not root.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ",
        )
        handler.setFormatter(formatter)
        handler.addFilter(PrivacyRedactingFilter())
        root.addHandler(handler)
    else:
        for handler in root.handlers:
            handler.addFilter(PrivacyRedactingFilter())
