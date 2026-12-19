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
            "duration_ms": record.duration_ms,
            "route": record.route,
            "method": record.method,
            "state": record.state,
            "error_code": record.error_code,
            "component": record.component,
            "feature_count": getattr(record,"feature_count",None),
            "missing_count": getattr(record,"missing_count",None),
        })


def configure_logging(level: str) -> logging.Logger:
    logger = logging.getLogger("trustpay")
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(level)
    logger.propagate = False
    return logger
