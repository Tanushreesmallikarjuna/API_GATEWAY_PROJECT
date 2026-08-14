"""
In-memory service registry.

Tracks, for every configured backend instance, whether it is currently
considered healthy. The health checker background task updates this;
the load balancer reads it so unhealthy instances are skipped.

Requirement covered: "The gateway should periodically perform health checks
on backend services and avoid routing requests to unavailable services."
"""

import threading
from datetime import datetime, timezone
from typing import Dict, Any

from gateway.config import SERVICES


class ServiceRegistry:
    def __init__(self):
        self._lock = threading.Lock()
        # instance_url -> {"healthy": bool, "last_checked": iso str, "weight": int, "service": str}
        self._status: Dict[str, Dict[str, Any]] = {}
        for service_name, cfg in SERVICES.items():
            for inst in cfg["instances"]:
                self._status[inst["url"]] = {
                    "healthy": True,  # assume healthy until first check proves otherwise
                    "last_checked": None,
                    "weight": inst["weight"],
                    "service": service_name,
                }

    def set_health(self, url: str, healthy: bool):
        with self._lock:
            if url in self._status:
                self._status[url]["healthy"] = healthy
                self._status[url]["last_checked"] = datetime.now(timezone.utc).isoformat()

    def is_healthy(self, url: str) -> bool:
        with self._lock:
            return self._status.get(url, {}).get("healthy", False)

    def snapshot(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {url: dict(info) for url, info in self._status.items()}


registry = ServiceRegistry()
