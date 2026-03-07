"""Alerting module for the SPOT framework.

This module provides:
- Alert models and registry
- Logging and notifications
- Webhook/Callback system
- Alert routing
- Alert enrichment
"""

from .models import Alert
from .registry import AlertRegistry
from .logger import configure_logger, emit_alert
from .webhook import WebhookManager, WebhookPayload, AlertChannel, AlertPriority
from .routing import AlertRouter, AlertRoute, RoutingStrategy, EscalationPolicy
from .enrichment import AlertEnricher, EnrichedAlert, MetricContext

__all__ = [
    "Alert",
    "AlertRegistry",
    "configure_logger",
    "emit_alert",
    "WebhookManager",
    "WebhookPayload",
    "AlertChannel",
    "AlertPriority",
    "AlertRouter",
    "AlertRoute",
    "RoutingStrategy",
    "EscalationPolicy",
    "AlertEnricher",
    "EnrichedAlert",
    "MetricContext",
]

