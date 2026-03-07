from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set
from datetime import datetime, timedelta
from enum import Enum
import logging


class RoutingStrategy(Enum):
    DIRECT = "direct"
    BROADCAST = "broadcast"
    ROUND_ROBIN = "round_robin"
    PRIORITY = "priority"
    LOAD_BALANCED = "load_balanced"


@dataclass
class RoutingRule:
    name: str
    condition: Callable[["AlertRoute"], bool]
    target_handler: str
    priority: int = 0
    enabled: bool = True
    
    def matches(self, route: "AlertRoute") -> bool:
        if not self.enabled:
            return False
        try:
            return self.condition(route)
        except Exception:
            return False


@dataclass
class EscalationPolicy:
    name: str
    initial_handler: str
    escalation_delay: int
    escalation_handler: str
    max_escalations: int = 3
    
    def should_escalate(
        self, 
        alert_age: timedelta, 
        escalation_count: int
    ) -> bool:
        if escalation_count >= self.max_escalations:
            return False
        return alert_age.total_seconds() >= self.escalation_delay


@dataclass
class AlertRoute:
    alert_id: str
    metric: str
    severity: str
    value: float
    z_score: float
    timestamp: datetime
    handlers: List[str] = field(default_factory=list)
    acknowledged: bool = False
    escalation_count: int = 0
    metadata: Dict = field(default_factory=dict)
    
    def add_handler(self, handler: str) -> None:
        if handler not in self.handlers:
            self.handlers.append(handler)
    
    def age(self) -> timedelta:
        return datetime.now() - self.timestamp


class AlertRouter:
    
    def __init__(
        self,
        strategy: RoutingStrategy = RoutingStrategy.DIRECT,
        logger: Optional[logging.Logger] = None
    ):
        self.strategy = strategy
        self.logger = logger or logging.getLogger(__name__)
        self._handlers: Dict[str, List[Callable]] = {}
        self._rules: List[RoutingRule] = []
        self._escalation_policies: Dict[str, EscalationPolicy] = {}
        self._active_routes: Dict[str, AlertRoute] = {}
        self._handler_load: Dict[str, int] = {}
        self._round_robin_index: Dict[str, int] = {}
    
    def register_handler(
        self, 
        name: str, 
        handler: Callable,
        metric_filter: Optional[Set[str]] = None,
        severity_filter: Optional[Set[str]] = None
    ) -> None:
        if name not in self._handlers:
            self._handlers[name] = []
            self._handler_load[name] = 0
            self._round_robin_index[name] = 0
        
        def wrapped_handler(route: AlertRoute):
            if metric_filter and route.metric not in metric_filter:
                return
            if severity_filter and route.severity.upper() not in severity_filter:
                return
            handler(route)
        
        self._handlers[name].append(wrapped_handler)
        self.logger.info(f"Registered handler: {name}")
    
    def add_rule(
        self,
        name: str,
        condition: Callable[[AlertRoute], bool],
        target_handler: str,
        priority: int = 0
    ) -> None:
        rule = RoutingRule(
            name=name,
            condition=condition,
            target_handler=target_handler,
            priority=priority
        )
        self._rules.append(rule)
        self._rules.sort(key=lambda r: r.priority, reverse=True)
        self.logger.info(f"Added routing rule: {name}")
    
    def add_escalation_policy(self, policy: EscalationPolicy) -> None:
        self._escalation_policies[policy.name] = policy
        self.logger.info(f"Added escalation policy: {policy.name}")
    
    def create_escalation_rule(
        self,
        policy_name: str,
        metric: str,
        severity: str
    ) -> None:
        policy = self._escalation_policies.get(policy_name)
        if not policy:
            self.logger.warning(f"Escalation policy '{policy_name}' not found")
            return
        
        def condition(route: AlertRoute) -> bool:
            return (
                route.metric == metric and
                route.severity.upper() == severity.upper() and
                not route.acknowledged
            )
        
        self.add_rule(
            name=f"escalation_{policy_name}_{metric}",
            condition=condition,
            target_handler=policy.escalation_handler,
            priority=-1
        )
    
    def route_alert(
        self,
        alert_id: str,
        metric: str,
        severity: str,
        value: float,
        z_score: float,
        metadata: Dict = None
    ) -> AlertRoute:
        timestamp = datetime.now()
        route = AlertRoute(
            alert_id=alert_id,
            metric=metric,
            severity=severity,
            value=value,
            z_score=z_score,
            timestamp=timestamp,
            metadata=metadata or {}
        )
        
        if self.strategy == RoutingStrategy.DIRECT:
            self._route_direct(route)
        elif self.strategy == RoutingStrategy.BROADCAST:
            self._route_broadcast(route)
        elif self.strategy == RoutingStrategy.ROUND_ROBIN:
            self._route_round_robin(route)
        elif self.strategy == RoutingStrategy.PRIORITY:
            self._route_priority(route)
        elif self.strategy == RoutingStrategy.LOAD_BALANCED:
            self._route_load_balanced(route)
        
        for rule in self._rules:
            if rule.matches(route):
                route.add_handler(rule.target_handler)
        
        self._active_routes[alert_id] = route
        
        self._execute_handlers(route)
        
        return route
    
    def _route_direct(self, route: AlertRoute) -> None:
        if self._handlers:
            handler_name = list(self._handlers.keys())[0]
            route.add_handler(handler_name)
    
    def _route_broadcast(self, route: AlertRoute) -> None:
        for handler_name in self._handlers.keys():
            route.add_handler(handler_name)
    
    def _route_round_robin(self, route: AlertRoute) -> None:
        handler_names = list(self._handlers.keys())
        if not handler_names:
            return
        
        for name in handler_names:
            idx = self._round_robin_index.get(name, 0)
            route.add_handler(name)
            self._round_robin_index[name] = (idx + 1) % len(handler_names)
            break
    
    def _route_priority(self, route: AlertRoute) -> None:
        severity = route.severity.upper()
        
        priority_handlers = {
            "CRITICAL": "critical_handler",
            "WARNING": "warning_handler", 
            "INFO": "info_handler"
        }
        
        handler_name = priority_handlers.get(severity, "default_handler")
        if handler_name in self._handlers:
            route.add_handler(handler_name)
        elif self._handlers:
            route.add_handler(list(self._handlers.keys())[0])
    
    def _route_load_balanced(self, route: AlertRoute) -> None:
        if not self._handlers:
            return
        
        min_load = float('inf')
        min_handler = None
        
        for name, load in self._handler_load.items():
            if load < min_load:
                min_load = load
                min_handler = name
        
        if min_handler:
            route.add_handler(min_handler)
    
    def _execute_handlers(self, route: AlertRoute) -> None:
        for handler_name in route.handlers:
            handlers = self._handlers.get(handler_name, [])
            for handler in handlers:
                try:
                    handler(route)
                    self._handler_load[handler_name] = self._handler_load.get(handler_name, 0) + 1
                except Exception as e:
                    self.logger.error(f"Handler error ({handler_name}): {e}")
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        if alert_id in self._active_routes:
            self._active_routes[alert_id].acknowledged = True
            return True
        return False
    
    def get_active_alerts(self) -> List[AlertRoute]:
        return [
            r for r in self._active_routes.values() 
            if not r.acknowledged
        ]
    
    def check_escalations(self) -> List[AlertRoute]:
        escalated = []
        
        for route in self.get_active_alerts():
            for policy in self._escalation_policies.values():
                alert_age = route.age()
                if policy.should_escalate(alert_age, route.escalation_count):
                    route.escalation_count += 1
                    route.add_handler(policy.escalation_handler)
                    self._execute_handlers(route)
                    escalated.append(route)
                    self.logger.info(f"Escalated alert {route.alert_id}")
        
        return escalated
    
    def get_handler_summary(self) -> Dict:
        return {
            'total_handlers': len(self._handlers),
            'handlers': {
                name: {
                    'load': self._handler_load.get(name, 0),
                    'routes': len(self._active_routes)
                }
                for name in self._handlers.keys()
            },
            'active_alerts': len(self.get_active_alerts()),
            'routing_strategy': self.strategy.value
        }
    
    def get_routes(self) -> Dict[str, AlertRoute]:
        return self._active_routes.copy()
