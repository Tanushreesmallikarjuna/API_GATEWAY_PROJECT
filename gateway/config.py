
"""
Central configuration for the API Gateway.
 
- SERVICES: maps a public route prefix -> backend service definition.
  Each service has a list of instances (url + weight) used for
  Weighted Round Robin load balancing, and a health-check path.
 
  By default this points at 127.0.0.1 for local development
  (matches run_local.sh). For cloud deployment (e.g. Railway), set the
  GATEWAY_SERVICES_JSON env var to override it entirely with real
  reachable URLs — see README "Deploying to Railway" section.
 
- VALID_API_KEYS: simple in-memory API key store for authentication.
  In a real system this would live in a database.
 
- RATE_LIMIT settings: sliding window parameters.
"""
 
import os
import json
 
# ---------------------------------------------------------------------------
# Backend services & their instances (for load balancing)
# ---------------------------------------------------------------------------
# Each instance has a "weight" -> higher weight receives proportionally
# more requests under Weighted Round Robin.
 
_DEFAULT_SERVICES = {
    "user-service": {
        "prefix": "/api/users",
        "health_path": "/health",
        "instances": [
            {"url": "http://127.0.0.1:9001", "weight": 3},
            {"url": "http://127.0.0.1:9002", "weight": 1},
        ],
    },
    "order-service": {
        "prefix": "/api/orders",
        "health_path": "/health",
        "instances": [
            {"url": "http://127.0.0.1:9003", "weight": 2},
            {"url": "http://127.0.0.1:9004", "weight": 2},
        ],
    },
    "product-service": {
        "prefix": "/api/products",
        "health_path": "/health",
        "instances": [
            {"url": "http://127.0.0.1:9005", "weight": 1},
            {"url": "http://127.0.0.1:9006", "weight": 3},
        ],
    },
}
 
# For cloud deployment: set GATEWAY_SERVICES_JSON to a JSON string with the
# same shape as _DEFAULT_SERVICES above, using each backend's real reachable
# URL (e.g. Railway private networking domains like
# "http://user-service-1.railway.internal:9001"). Falls back to the local
# defaults above when the env var isn't set, so local dev is unaffected.
_env_services_json = os.getenv("GATEWAY_SERVICES_JSON")
if _env_services_json:
    SERVICES = json.loads(_env_services_json)
else:
    SERVICES = _DEFAULT_SERVICES
 
# ---------------------------------------------------------------------------
# Authentication: API Key
# ---------------------------------------------------------------------------
# Keys can also be supplied via the API_GATEWAY_KEYS env var (comma separated)
_env_keys = os.getenv("API_GATEWAY_KEYS")
if _env_keys:
    VALID_API_KEYS = {k.strip() for k in _env_keys.split(",") if k.strip()}
else:
    VALID_API_KEYS = {
        "demo-key-123",
        "demo-key-456",
    }
 
API_KEY_HEADER = "X-API-Key"
 
# ---------------------------------------------------------------------------
# Rate limiting: Sliding Window
# ---------------------------------------------------------------------------
RATE_LIMIT_MAX_REQUESTS = 10       # max requests allowed
RATE_LIMIT_WINDOW_SECONDS = 60     # per this many seconds, per API key
 
# ---------------------------------------------------------------------------
# Health checking
# ---------------------------------------------------------------------------
HEALTH_CHECK_INTERVAL_SECONDS = 10
HEALTH_CHECK_TIMEOUT_SECONDS = 3
 
# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
DB_PATH = os.getenv("GATEWAY_DB_PATH", "gateway_logs.db")
UPSTREAM_TIMEOUT_SECONDS = 10
