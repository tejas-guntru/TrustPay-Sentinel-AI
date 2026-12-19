import json
import logging


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "event": record.msg,
            "request_id": record.request_id,
            "status": record.status,
            "environment": record.environment,
        })


def configure_logging(level: str) -> logging.Logger:
    logger = logging.getLogger("trustpay")
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(level)
    logger.propagate = False
    return logger
