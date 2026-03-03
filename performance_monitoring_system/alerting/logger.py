import logging
import logging.handlers
import json
import sys
import os
from pathlib import Path
from .models import Alert

class JSONFormatter(logging.Formatter):
    def format(self, record):
        data = {
            "timestamp": record.created,
            "metric": getattr(record, 'metric', ''),
            "severity": getattr(record, 'severity', ''),
            "value": getattr(record, 'value', 0),
            "z_score": getattr(record, 'z_score', 0)
        }
        return json.dumps(data)

def configure_logger(output_dir: str) -> logging.Logger:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("spm.alerts")
    logger.setLevel(logging.DEBUG)
    logger.handlers = []  # Clear any existing handlers
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)
    file_handler = logging.handlers.RotatingFileHandler(f"{output_dir}/alerts.log")
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)
    return logger

def emit_alert(logger: logging.Logger, alert: Alert) -> None:
    if alert.severity == "CRITICAL":
        logger.critical("Alert emitted", extra={"metric": alert.metric, "severity": alert.severity, "value": alert.value, "z_score": alert.z_score})
    else:
        logger.warning("Alert emitted", extra={"metric": alert.metric, "severity": alert.severity, "value": alert.value, "z_score": alert.z_score})
