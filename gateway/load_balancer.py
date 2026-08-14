"""
Weighted Round Robin load balancing.

Requirement covered: "Implement one load balancing algorithm: Weighted Round Robin."

Algorithm (smooth weighted round robin, same approach used by nginx):
    Each instance has a `weight` and a running `current_weight` (starts at 0).
    On every selection:
        1. current_weight += weight  (for every instance)
        2. pick the instance with the highest current_weight
        3. that instance's current_weight -= total_weight
    This spreads out selections proportionally to weight instead of
    bursting all requests to the heaviest instance first.

Unhealthy instances (per the ServiceRegistry) are skipped entirely.
"""

import threading
from typing import Optional, Dict, List

from gateway.config import SERVICES
from gateway.registry import registry


class _WeightedRoundRobinPool:
    def __init__(self, instances: List[dict]):
        # instances: [{"url": ..., "weight": ...}, ...]
        self._instances = instances
        self._current_weights = {inst["url"]: 0 for inst in instances}
        self._lock = threading.Lock()

    def next_instance(self) -> Optional[str]:
        with self._lock:
            healthy = [i for i in self._instances if registry.is_healthy(i["url"])]
            if not healthy:
                return None

            total_weight = sum(i["weight"] for i in healthy)
            best_url = None
            best_weight = None

            for inst in healthy:
                url = inst["url"]
                self._current_weights[url] += inst["weight"]
                if best_weight is None or self._current_weights[url] > best_weight:
                    best_weight = self._current_weights[url]
                    best_url = url

            self._current_weights[best_url] -= total_weight
            return best_url


class LoadBalancer:
    def __init__(self):
        self._pools: Dict[str, _WeightedRoundRobinPool] = {
            service_name: _WeightedRoundRobinPool(cfg["instances"])
            for service_name, cfg in SERVICES.items()
        }

    def get_instance(self, service_name: str) -> Optional[str]:
        pool = self._pools.get(service_name)
        if not pool:
            return None
        return pool.next_instance()


load_balancer = LoadBalancer()
