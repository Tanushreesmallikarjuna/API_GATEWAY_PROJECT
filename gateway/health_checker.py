"""
Periodic background health checking of backend instances.

Requirement covered: "The gateway should periodically perform health checks
on backend services and avoid routing requests to unavailable services."
"""

import asyncio
import httpx

from gateway.config import SERVICES, HEALTH_CHECK_INTERVAL_SECONDS, HEALTH_CHECK_TIMEOUT_SECONDS
from gateway.registry import registry


async def _check_instance(client: httpx.AsyncClient, url: str, health_path: str):
    try:
        resp = await client.get(f"{url}{health_path}", timeout=HEALTH_CHECK_TIMEOUT_SECONDS)
        registry.set_health(url, resp.status_code == 200)
    except Exception:
        registry.set_health(url, False)


async def _run_health_checks_once():
    async with httpx.AsyncClient() as client:
        tasks = []
        for cfg in SERVICES.values():
            for inst in cfg["instances"]:
                tasks.append(_check_instance(client, inst["url"], cfg["health_path"]))
        await asyncio.gather(*tasks)


async def health_check_loop():
    """Runs forever as a background asyncio task, checking instance health
    every HEALTH_CHECK_INTERVAL_SECONDS."""
    while True:
        await _run_health_checks_once()
        await asyncio.sleep(HEALTH_CHECK_INTERVAL_SECONDS)
