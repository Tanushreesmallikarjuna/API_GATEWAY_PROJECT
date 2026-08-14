"""
API Gateway — main application.

Ties together:
  - Authentication (API Key)
  - Rate limiting (Sliding Window)
  - Routing to backend services based on path prefix
  - Load balancing across backend instances (Weighted Round Robin)
  - Health-check driven failover (skips unhealthy instances)
  - Request/response logging (SQLite)

Run with:
    uvicorn gateway.main:app --host 0.0.0.0 --port 8000 --reload
"""

import time
import asyncio
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from gateway.config import SERVICES, UPSTREAM_TIMEOUT_SECONDS
from gateway.auth import verify_api_key
from gateway.rate_limiter import rate_limiter
from gateway.load_balancer import load_balancer
from gateway.registry import registry
from gateway.health_checker import health_check_loop
from gateway import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    # Reuse a single AsyncClient (and its connection pool) for the whole
    # gateway's lifetime, instead of creating/tearing one down per request.
    # Creating a fresh client per request is expensive on Windows in
    # particular and was adding seconds of latency per proxied call.
    app.state.http_client = httpx.AsyncClient()
    task = asyncio.create_task(health_check_loop())
    yield
    task.cancel()
    await app.state.http_client.aclose()


app = FastAPI(title="API Gateway", version="1.0.0", lifespan=lifespan)


def _resolve_service(path: str):
    """Find which configured service a request path belongs to, by longest
    matching prefix. Returns (service_name, remaining_path) or (None, None)."""
    best_match = None
    for service_name, cfg in SERVICES.items():
        prefix = cfg["prefix"]
        if path == prefix or path.startswith(prefix + "/"):
            if best_match is None or len(prefix) > len(SERVICES[best_match]["prefix"]):
                best_match = service_name
    if best_match is None:
        return None, None
    remaining = path[len(SERVICES[best_match]["prefix"]):]
    return best_match, remaining


@app.get("/gateway/health")
async def gateway_health():
    """Aggregate health status of every backend instance."""
    return {"instances": registry.snapshot()}


@app.get("/gateway/logs")
async def gateway_logs(limit: int = 50):
    """Recent request/response logs."""
    return {"logs": db.get_recent_logs(limit)}


@app.get("/gateway/services")
async def gateway_services():
    """Configured services and their instances."""
    return {"services": SERVICES}


@app.api_route(
    "/{full_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
)
async def gateway_proxy(full_path: str, request: Request, api_key: str = Depends(verify_api_key)):
    start = time.monotonic()
    path = f"/{full_path}"

    # 1. Rate limiting (Sliding Window), keyed per API key
    if not rate_limiter.is_allowed(api_key):
        latency_ms = (time.monotonic() - start) * 1000
        db.log_request("N/A" if request.method is None else request.method, path,
                        status.HTTP_429_TOO_MANY_REQUESTS, latency_ms, client_key=api_key)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please slow down.",
        )

    # 2. Route resolution
    service_name, remaining_path = _resolve_service(path)
    if service_name is None:
        latency_ms = (time.monotonic() - start) * 1000
        db.log_request(request.method, path, status.HTTP_404_NOT_FOUND, latency_ms, client_key=api_key)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No service registered for path '{path}'.")

    # 3. Load balancing (Weighted Round Robin), skipping unhealthy instances
    instance_url = load_balancer.get_instance(service_name)
    if instance_url is None:
        latency_ms = (time.monotonic() - start) * 1000
        db.log_request(request.method, path, status.HTTP_503_SERVICE_UNAVAILABLE, latency_ms,
                        service=service_name, client_key=api_key)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"No healthy instances available for '{service_name}'.",
        )

    # 4. Forward the request to the selected backend instance
    target_url = f"{instance_url}{remaining_path or '/'}"
    body = await request.body()
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")}

    try:
        client: httpx.AsyncClient = request.app.state.http_client
        upstream_resp = await client.request(
            request.method,
            target_url,
            params=request.query_params,
            content=body,
            headers=headers,
            timeout=UPSTREAM_TIMEOUT_SECONDS,
        )
    except httpx.RequestError:
        registry.set_health(instance_url, False)
        latency_ms = (time.monotonic() - start) * 1000
        db.log_request(request.method, path, status.HTTP_502_BAD_GATEWAY, latency_ms,
                        service=service_name, instance_url=instance_url, client_key=api_key)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Upstream service '{service_name}' at {instance_url} did not respond.",
        )

    # 5. Log request metadata (timestamp, response status, latency)
    latency_ms = (time.monotonic() - start) * 1000
    db.log_request(
        request.method, path, upstream_resp.status_code, latency_ms,
        service=service_name, instance_url=instance_url, client_key=api_key,
    )

    # 6. Return the processed response to the client
    response_headers = {
        k: v for k, v in upstream_resp.headers.items()
        if k.lower() not in (
            "content-length", "transfer-encoding", "connection",
            "date", "server",  # uvicorn adds its own; forwarding upstream's causes duplicates
        )
    }
    return JSONResponse(
        content=_safe_json(upstream_resp),
        status_code=upstream_resp.status_code,
        headers=response_headers,
    )


def _safe_json(resp: httpx.Response):
    try:
        return resp.json()
    except ValueError:
        return {"raw": resp.text}