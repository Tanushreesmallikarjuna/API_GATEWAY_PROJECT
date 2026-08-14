# API Gateway with Request Routing and Traffic Management

A backend API Gateway built with **Python + FastAPI** that serves as a single
entry point for client requests, implementing authentication, rate limiting,
load balancing, request logging, and health-check driven failover across
multiple backend services.

## Stack / Algorithms Used

| Concern            | Choice                     |
|---------------------|-----------------------------|
| Language/Framework  | Python 3.11 + FastAPI       |
| Authentication      | API Key (`X-API-Key` header) |
| Load Balancing      | Weighted Round Robin        |
| Rate Limiting       | Sliding Window              |
| Storage             | SQLite (request/response logs) |

## Project Structure

```
api-gateway-project/
├── gateway/
│   ├── main.py            # FastAPI app: routing, proxying, orchestration
│   ├── config.py          # Services, instances, weights, API keys, limits
│   ├── auth.py             # API Key authentication
│   ├── rate_limiter.py     # Sliding Window rate limiter
│   ├── load_balancer.py    # Weighted Round Robin load balancer
│   ├── registry.py         # In-memory instance health registry
│   ├── health_checker.py   # Background periodic health checks
│   ├── db.py                # SQLite logging
│   └── schemas.py           # Pydantic response models
├── backend_services/
│   └── mock_service.py     # Generic mock backend, run 6x as 3 services x 2 instances
├── requirements.txt
├── run_local.sh             # Launches everything locally (no Docker needed)
├── Dockerfile.gateway
├── Dockerfile.service
└── docker-compose.yml       # Optional containerized setup
```

## How It Maps to the Assignment ("Working" steps)

1. **Client → Gateway**: all requests hit `gateway/main.py`'s catch-all route.
2. **Authentication**: `auth.py` validates the `X-API-Key` header before anything else runs.
3. **Rate limiting**: `rate_limiter.py` checks the Sliding Window count for that API key.
4. **Service resolution**: `_resolve_service()` matches the request path to a configured service by prefix (`/api/users`, `/api/orders`, `/api/products`).
5. **Load balancing**: `load_balancer.py` picks a healthy instance using Weighted Round Robin.
6. **Forwarding**: the request is proxied to the chosen instance via `httpx`.
7. **Backend processes & responds**: handled by `mock_service.py`.
8. **Logging**: `db.py` records timestamp, status code, and latency to SQLite.
9. **Response returned** to the client, preserving status code and body.
10. **Health monitoring**: `health_checker.py` runs in the background every 10s, pinging each instance's `/health` endpoint and marking it healthy/unhealthy in the shared registry — the load balancer automatically skips unhealthy instances.

## Running Locally (no Docker)

```bash
pip install -r requirements.txt
chmod +x run_local.sh
./run_local.sh
```

This starts:
- 6 mock backend instances (ports 9001–9006: two each for user/order/product services)
- The gateway itself on port **8000**

## Running with Docker (optional)

```bash
docker compose up --build
```

> Note: if you run via Docker Compose, update the instance URLs in
> `gateway/config.py` from `127.0.0.1:<port>` to the Compose service names
> (e.g. `http://user-service-1:9001`), since containers can't reach each
> other via `127.0.0.1`.

## Example Requests

```bash
# List users (routes to user-service, load balanced across 2 instances)
curl -H "X-API-Key: demo-key-123" http://localhost:8000/api/users/

# Get a specific order
curl -H "X-API-Key: demo-key-123" http://localhost:8000/api/orders/101

# Create a product
curl -X POST -H "X-API-Key: demo-key-123" -H "Content-Type: application/json" \
     -d '{"name": "New Widget"}' http://localhost:8000/api/products/

# Missing API key -> 401
curl http://localhost:8000/api/users/

# Unknown route -> 404
curl -H "X-API-Key: demo-key-123" http://localhost:8000/api/unknown/

# Trigger rate limit (11th request within 60s) -> 429
for i in $(seq 1 11); do curl -H "X-API-Key: demo-key-123" http://localhost:8000/api/users/; done
```

## Gateway Introspection Endpoints

| Endpoint             | Purpose                                      |
|-----------------------|-----------------------------------------------|
| `GET /gateway/health`   | Health status of every backend instance      |
| `GET /gateway/logs`     | Recent request/response logs (SQLite)        |
| `GET /gateway/services` | Configured services and their instances      |

## HTTP Status Codes Used

| Code | Meaning                                             |
|------|------------------------------------------------------|
| 200/201 | Success                                            |
| 401  | Missing or invalid API key                           |
| 404  | No service registered for the requested path         |
| 429  | Rate limit exceeded (Sliding Window)                  |
| 502  | Upstream backend instance did not respond              |
| 503  | No healthy instances available for the target service |

## Configuration

Edit `gateway/config.py` to:
- Add/remove backend services or instances
- Change instance weights (affects Weighted Round Robin distribution)
- Adjust rate limit (`RATE_LIMIT_MAX_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`)
- Adjust health check interval/timeout
- Add/remove valid API keys (or set `API_GATEWAY_KEYS` env var, comma-separated)

## Requirements Checklist (from the assignment)

- [x] Language: Python
- [x] Single entry point for all client requests
- [x] Backend services are independent REST services
- [x] One authentication mechanism: API Key
- [x] One load balancing algorithm: Weighted Round Robin
- [x] One rate limiting algorithm: Sliding Window
- [x] Routes to a minimum of 3 backend services (user, order, product)
- [x] Request and response logs (SQLite)
- [x] Periodic health checks with automatic failover
- [x] Exposes REST APIs
- [x] Uses a database (SQLite) for logging
- [x] Dockerization available (optional, provided)
- [x] Runs locally without cloud infrastructure
- [x] Uses a suitable backend framework: FastAPI
- [x] Appropriate HTTP status codes for errors
