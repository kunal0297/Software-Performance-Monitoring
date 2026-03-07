from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Optional, Any
from queue import Queue, Empty
from enum import Enum


class MonitorState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class MonitorConfig:
    check_interval: float = 1.0
    batch_size: int = 100
    max_queue_size: int = 1000
    enable_auto_recovery: bool = True
    state_persistence_path: Optional[str] = None


@dataclass
class MonitoringEvent:
    event_type: str
    timestamp: datetime
    data: Dict = field(default_factory=dict)


class ContinuousMonitor:
    
    def __init__(
        self,
        config: MonitorConfig = None,
        logger: Optional[logging.Logger] = None
    ):
        self.config = config or MonitorConfig()
        self.logger = logger or logging.getLogger(__name__)
        
        self._state = MonitorState.IDLE
        self._worker_thread: Optional[threading.Thread] = None
        self._data_queue: Queue = Queue(maxsize=self.config.max_queue_size)
        self._event_queue: Queue = Queue()
        
        self._data_sources: Dict[str, Callable] = {}
        self._processors: List[Callable] = []
        self._alert_handlers: List[Callable] = []
        self._event_listeners: Dict[str, List[Callable]] = {}
        
        self._processed_count: int = 0
        self._alert_count: int = 0
        self._error_count: int = 0
        self._last_error: Optional[Exception] = None
        self._start_time: Optional[datetime] = None
        self._last_processed_time: Optional[datetime] = None
    
    @property
    def state(self) -> MonitorState:
        return self._state
    
    @property
    def is_running(self) -> bool:
        return self._state == MonitorState.RUNNING
    
    def register_data_source(
        self,
        name: str,
        source: Callable[[], List[Dict]]
    ) -> None:
        self._data_sources[name] = source
        self.logger.info(f"Registered data source: {name}")
    
    def register_processor(
        self,
        processor: Callable[[List[Dict]], List[Dict]]
    ) -> None:
        self._processors.append(processor)
    
    def register_alert_handler(
        self,
        handler: Callable[[Dict], None]
    ) -> None:
        self._alert_handlers.append(handler)
    
    def add_event_listener(
        self,
        event_type: str,
        listener: Callable[[MonitoringEvent], None]
    ) -> None:
        if event_type not in self._event_listeners:
            self._event_listeners[event_type] = []
        self._event_listeners[event_type].append(listener)
    
    def _emit_event(self, event: MonitoringEvent) -> None:
        for listener in self._event_listeners.get(event.event_type, []):
            try:
                listener(event)
            except Exception as e:
                self.logger.error(f"Event listener error: {e}")
    
    def start(self) -> None:
        if self._state == MonitorState.RUNNING:
            self.logger.warning("Monitor already running")
            return
        
        self._state = MonitorState.RUNNING
        self._start_time = datetime.now()
        
        self._emit_event(MonitoringEvent(
            event_type='state_change',
            timestamp=datetime.now(),
            data={'old_state': 'idle', 'new_state': 'running'}
        ))
        
        self._worker_thread = threading.Thread(target=self._run, daemon=True)
        self._worker_thread.start()
        
        self.logger.info("Continuous monitor started")
    
    def stop(self) -> None:
        if self._state != MonitorState.RUNNING:
            return
        
        self._state = MonitorState.STOPPED
        
        self._emit_event(MonitoringEvent(
            event_type='state_change',
            timestamp=datetime.now(),
            data={'old_state': 'running', 'new_state': 'stopped'}
        ))
        
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        
        self.logger.info("Continuous monitor stopped")
    
    def pause(self) -> None:
        if self._state != MonitorState.RUNNING:
            return
        
        self._state = MonitorState.PAUSED
        
        self._emit_event(MonitoringEvent(
            event_type='state_change',
            timestamp=datetime.now(),
            data={'old_state': 'running', 'new_state': 'paused'}
        ))
        
        self.logger.info("Continuous monitor paused")
    
    def resume(self) -> None:
        if self._state != MonitorState.PAUSED:
            return
        
        self._state = MonitorState.RUNNING
        
        self._emit_event(MonitoringEvent(
            event_type='state_change',
            timestamp=datetime.now(),
            data={'old_state': 'paused', 'new_state': 'running'}
        ))
        
        self.logger.info("Continuous monitor resumed")
    
    def _run(self) -> None:
        while self._state == MonitorState.RUNNING:
            try:
                data_points = []
                for name, source in self._data_sources.items():
                    try:
                        points = source()
                        data_points.extend(points)
                    except Exception as e:
                        self.logger.error(f"Data source error ({name}): {e}")
                        self._error_count += 1
                
                if data_points:
                    processed_data = self._process_data(data_points)
                    
                    for point in processed_data:
                        try:
                            self._data_queue.put_nowait(point)
                        except Exception:
                            self._data_queue.get()
                            self._data_queue.put(point)
                    
                    self._processed_count += len(processed_data)
                    self._last_processed_time = datetime.now()
                    
                    self._emit_event(MonitoringEvent(
                        event_type='data',
                        timestamp=datetime.now(),
                        data={'count': len(processed_data)}
                    ))
                
                self._check_alerts()
                
                time.sleep(self.config.check_interval)
            
            except Exception as e:
                self.logger.error(f"Monitor error: {e}")
                self._last_error = e
                self._error_count += 1
                
                if self.config.enable_auto_recovery:
                    self._state = MonitorState.ERROR
                    self._emit_event(MonitoringEvent(
                        event_type='error',
                        timestamp=datetime.now(),
                        data={'error': str(e)}
                    ))
                    
                    time.sleep(1)
                    self._state = MonitorState.RUNNING
                else:
                    raise
    
    def _process_data(self, data_points: List[Dict]) -> List[Dict]:
        processed = data_points
        
        for processor in self._processors:
            try:
                processed = processor(processed)
            except Exception as e:
                self.logger.error(f"Processor error: {e}")
        
        return processed
    
    def _check_alerts(self) -> None:
        alerts_to_process = []
        
        try:
            while len(alerts_to_process) < self.config.batch_size:
                point = self._data_queue.get_nowait()
                alerts_to_process.append(point)
        except Empty:
            pass
        
        for point in alerts_to_process:
            if point.get('_is_alert', False):
                alert = point
                self._alert_count += 1
                
                self._emit_event(MonitoringEvent(
                    event_type='alert',
                    timestamp=datetime.now(),
                    data=alert
                ))
                
                for handler in self._alert_handlers:
                    try:
                        handler(alert)
                    except Exception as e:
                        self.logger.error(f"Alert handler error: {e}")
    
    def get_queue_size(self) -> int:
        return self._data_queue.qsize()
    
    def get_statistics(self) -> Dict:
        uptime = None
        if self._start_time:
            uptime = (datetime.now() - self._start_time).total_seconds()
        
        return {
            'state': self._state.value,
            'processed_count': self._processed_count,
            'alert_count': self._alert_count,
            'error_count': self._error_count,
            'queue_size': self.get_queue_size(),
            'uptime_seconds': uptime,
            'last_processed': self._last_processed_time.isoformat() if self._last_processed_time else None,
            'last_error': str(self._last_error) if self._last_error else None
        }
    
    def reset_statistics(self) -> None:
        self._processed_count = 0
        self._alert_count = 0
        self._error_count = 0
        self._last_error = None
        self._start_time = datetime.now()


class BatchMonitor:
    
    def __init__(
        self,
        interval: float = 60.0,
        logger: Optional[logging.Logger] = None
    ):
        self.interval = interval
        self.logger = logger or logging.getLogger(__name__)
        
        self._running = False
        self._worker_thread: Optional[threading.Thread] = None
        self._data_fetcher: Optional[Callable[[], List[Dict]]] = None
        self._processors: List[Callable] = []
        self._handlers: List[Callable] = []
    
    def set_data_fetcher(
        self,
        fetcher: Callable[[], List[Dict]]
    ) -> None:
        self._data_fetcher = fetcher
    
    def add_processor(
        self,
        processor: Callable[[List[Dict]], List[Dict]]
    ) -> None:
        self._processors.append(processor)
    
    def add_handler(
        self,
        handler: Callable[[Dict], None]
    ) -> None:
        self._handlers.append(handler)
    
    def start(self) -> None:
        if self._running:
            return
        
        self._running = True
        self._worker_thread = threading.Thread(target=self._run, daemon=True)
        self._worker_thread.start()
        
        self.logger.info(f"Batch monitor started (interval: {self.interval}s)")
    
    def stop(self) -> None:
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=5)
        
        self.logger.info("Batch monitor stopped")
    
    def _run(self) -> None:
        while self._running:
            try:
                if self._data_fetcher:
                    data = self._data_fetcher()
                    
                    for processor in self._processors:
                        data = processor(data)
                    
                    for handler in self._handlers:
                        for point in data:
                            handler(point)
            
            except Exception as e:
                self.logger.error(f"Batch processing error: {e}")
            
            time.sleep(self.interval)
    
    def process_once(self) -> None:
        if self._data_fetcher:
            data = self._data_fetcher()
            
            for processor in self._processors:
                data = processor(data)
            
            for handler in self._handlers:
                for point in data:
                    handler(point)
