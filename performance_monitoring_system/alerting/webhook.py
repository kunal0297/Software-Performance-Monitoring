from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from queue import Queue


class AlertPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ChannelType(Enum):
    WEBHOOK = "webhook"
    EMAIL = "email"
    SLACK = "slack"
    PAGERDUTY = "pagerduty"
    CUSTOM = "custom"


@dataclass
class WebhookConfig:
    url: str
    method: str = "POST"
    headers: Dict[str, str] = field(default_factory=dict)
    timeout: int = 10
    retry_count: int = 3
    retry_delay: float = 1.0
    enabled: bool = True


@dataclass
class AlertChannel:
    name: str
    channel_type: ChannelType
    config: WebhookConfig
    priority_filter: List[AlertPriority] = field(default_factory=list)
    metric_filter: List[str] = field(default_factory=list)
    enabled: bool = True


@dataclass
class WebhookPayload:
    alert_id: str
    metric: str
    severity: str
    priority: str
    timestamp: str
    value: float
    z_score: float
    message: str
    trend: Optional[Dict] = None
    patterns: Optional[List[Dict]] = None
    enriched_data: Optional[Dict] = None
    
    def to_dict(self) -> Dict:
        return {
            'alert_id': self.alert_id,
            'metric': self.metric,
            'severity': self.severity,
            'priority': self.priority,
            'timestamp': self.timestamp,
            'value': self.value,
            'z_score': self.z_score,
            'message': self.message,
            'trend': self.trend,
            'patterns': self.patterns,
            'enriched_data': self.enriched_data
        }


class WebhookManager:
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self._channels: Dict[str, AlertChannel] = {}
        self._callbacks: List[Callable] = []
        self._notification_queue: Queue = Queue()
        self._worker_thread: Optional[threading.Thread] = None
        self._running = False
        self._alert_counter = 0
    
    def add_channel(self, channel: AlertChannel) -> None:
        self._channels[channel.name] = channel
        self.logger.info(f"Added alert channel: {channel.name}")
    
    def remove_channel(self, name: str) -> bool:
        if name in self._channels:
            del self._channels[name]
            self.logger.info(f"Removed alert channel: {name}")
            return True
        return False
    
    def add_webhook(
        self,
        name: str,
        url: str,
        priority_filter: List[AlertPriority] = None,
        metric_filter: List[str] = None,
        headers: Dict[str, str] = None,
        method: str = "POST",
        timeout: int = 10,
        retry_count: int = 3
    ) -> None:
        config = WebhookConfig(
            url=url,
            method=method,
            headers=headers or {"Content-Type": "application/json"},
            timeout=timeout,
            retry_count=retry_count
        )
        
        channel = AlertChannel(
            name=name,
            channel_type=ChannelType.WEBHOOK,
            config=config,
            priority_filter=priority_filter or [],
            metric_filter=metric_filter or [],
            enabled=True
        )
        
        self.add_channel(channel)
    
    def add_callback(self, callback: Callable) -> None:
        self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable) -> bool:
        if callback in self._callbacks:
            self._callbacks.remove(callback)
            return True
        return False
    
    def _determine_priority(self, severity: str, z_score: float) -> AlertPriority:
        severity = severity.upper()
        
        if severity == "CRITICAL" or abs(z_score) > 4.0:
            return AlertPriority.CRITICAL
        elif severity == "WARNING" or abs(z_score) > 3.0:
            return AlertPriority.HIGH
        else:
            return AlertPriority.MEDIUM
    
    def send_alert(
        self,
        metric: str,
        severity: str,
        value: float,
        z_score: float,
        message: str,
        trend: Dict = None,
        patterns: List[Dict] = None,
        enriched_data: Dict = None,
        sync: bool = True
    ) -> None:
        self._alert_counter += 1
        alert_id = f"alert_{self._alert_counter}_{int(time.time())}"
        
        priority = self._determine_priority(severity, z_score)
        timestamp = datetime.now().isoformat()
        
        payload = WebhookPayload(
            alert_id=alert_id,
            metric=metric,
            severity=severity,
            priority=priority.value,
            timestamp=timestamp,
            value=value,
            z_score=z_score,
            message=message,
            trend=trend,
            patterns=patterns,
            enriched_data=enriched_data
        )
        
        for callback in self._callbacks:
            try:
                callback(payload)
            except Exception as e:
                self.logger.error(f"Callback error: {e}")
        
        if sync:
            self._send_to_channels(payload)
        else:
            self._notification_queue.put(payload)
            self._start_worker()
    
    def _send_to_channels(self, payload: WebhookPayload) -> None:
        for name, channel in self._channels.items():
            if not channel.enabled:
                continue
            
            if channel.priority_filter:
                payload_priority = AlertPriority(payload.priority)
                if payload_priority not in channel.priority_filter:
                    continue
            
            if channel.metric_filter:
                if payload.metric not in channel.metric_filter:
                    continue
            
            self._send_to_channel(channel, payload)
    
    def _send_to_channel(self, channel: AlertChannel, payload: WebhookPayload) -> None:
        config = channel.config
        
        if not config.enabled:
            return
        
        data = json.dumps(payload.to_dict()).encode('utf-8')
        
        for attempt in range(config.retry_count):
            try:
                request = Request(
                    config.url,
                    data=data,
                    headers=config.headers,
                    method=config.method
                )
                
                with urlopen(request, timeout=config.timeout) as response:
                    if response.status < 400:
                        self.logger.info(f"Alert sent successfully to {channel.name}")
                        return
                    else:
                        self.logger.warning(
                            f"Webhook returned status {response.status} for {channel.name}"
                        )
            
            except HTTPError as e:
                self.logger.error(f"HTTP Error for {channel.name}: {e.code} {e.reason}")
            except URLError as e:
                self.logger.error(f"URL Error for {channel.name}: {e.reason}")
            except Exception as e:
                self.logger.error(f"Error sending to {channel.name}: {e}")
            
            if attempt < config.retry_count - 1:
                time.sleep(config.retry_delay)
        
        self.logger.error(f"Failed to send alert to {channel.name} after {config.retry_count} attempts")
    
    def _start_worker(self) -> None:
        if self._running:
            return
        
        self._running = True
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()
    
    def _worker(self) -> None:
        while self._running:
            try:
                payload = self._notification_queue.get(timeout=1)
                self._send_to_channels(payload)
            except Exception:
                continue
    
    def stop(self) -> None:
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
    
    def get_channels(self) -> Dict[str, AlertChannel]:
        return self._channels.copy()
    
    def enable_channel(self, name: str) -> bool:
        if name in self._channels:
            self._channels[name].enabled = True
            return True
        return False
    
    def disable_channel(self, name: str) -> bool:
        if name in self._channels:
            self._channels[name].enabled = False
            return True
        return False
    
    def get_summary(self) -> Dict:
        return {
            'total_channels': len(self._channels),
            'enabled_channels': sum(1 for c in self._channels.values() if c.enabled),
            'channels': {
                name: {
                    'type': ch.channel_type.value,
                    'enabled': ch.enabled,
                    'priority_filter': [p.value for p in ch.priority_filter],
                    'metric_filter': ch.metric_filter
                }
                for name, ch in self._channels.items()
            },
            'callbacks_registered': len(self._callbacks),
            'alerts_sent': self._alert_counter
        }
