"""
Generic mock backend service used to simulate real backend microservices
(user-service, order-service, product-service).

Configured entirely via environment variables so the SAME script can be run
multiple times to represent multiple instances of a service:

    SERVICE_NAME   e.g. "user-service"
    INSTANCE_ID    e.g. "instance-1"
    PORT           e.g. 9001

Run directly:
    SERVICE_NAME=user-service INSTANCE_ID=instance-1 PORT=9001 python backend_services/mock_service.py
"""

import os
import time
from fastapi import FastAPI
from fastapi.responses import JSONResponse

SERVICE_NAME = os.getenv("SERVICE_NAME", "generic-service")
INSTANCE_ID = os.getenv("INSTANCE_ID", "instance-1")
PORT = int(os.getenv("PORT", "9000"))

app = FastAPI(title=f"{SERVICE_NAME} ({INSTANCE_ID})")

START_TIME = time.time()

# Tiny in-memory "database" so each mock service can respond to basic CRUD
_FAKE_DB = {
    "user-service": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}],
    "order-service": [{"id": 101, "item": "Keyboard"}, {"id": 102, "item": "Mouse"}],
    "product-service": [{"id": 501, "name": "Widget"}, {"id": 502, "name": "Gadget"}],
}


@app.get("/health")
async def health():
    return {"status": "healthy", "service": SERVICE_NAME, "instance": INSTANCE_ID}


@app.get("/")
async def root():
    return {
        "service": SERVICE_NAME,
        "instance": INSTANCE_ID,
        "port": PORT,
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "data": _FAKE_DB.get(SERVICE_NAME, []),
    }


@app.get("/{item_id}")
async def get_item(item_id: str):
    records = _FAKE_DB.get(SERVICE_NAME, [])
    for record in records:
        if str(record["id"]) == item_id:
            return {"service": SERVICE_NAME, "instance": INSTANCE_ID, "item": record}
    return JSONResponse(status_code=404, content={"error": "Not found", "id": item_id})


@app.post("/")
async def create_item(payload: dict):
    records = _FAKE_DB.setdefault(SERVICE_NAME, [])
    new_id = max([r["id"] for r in records], default=0) + 1
    record = {"id": new_id, **payload}
    records.append(record)
    return JSONResponse(
        status_code=201,
        content={"service": SERVICE_NAME, "instance": INSTANCE_ID, "created": record},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
