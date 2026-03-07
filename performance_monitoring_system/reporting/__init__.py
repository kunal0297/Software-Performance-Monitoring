"""Reporting module for the SPOT framework.

This module provides:
- Dashboard generation
- HTML report creation
- Visualization tools
"""

from .dashboard import DashboardGenerator, DashboardConfig, generate_metric_dashboard

__all__ = [
    "DashboardGenerator",
    "DashboardConfig",
    "generate_metric_dashboard",
]

