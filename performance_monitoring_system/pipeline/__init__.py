"""Pipeline module for the SPOT framework.

This module provides:
- Orchestration of monitoring components
- Continuous monitoring capabilities
"""

from .orchestrator import MonitoringPipeline
from .continuous import ContinuousMonitor, BatchMonitor, MonitorState, MonitorConfig

__all__ = [
    "MonitoringPipeline",
    "ContinuousMonitor",
    "BatchMonitor",
    "MonitorState",
    "MonitorConfig",
]

