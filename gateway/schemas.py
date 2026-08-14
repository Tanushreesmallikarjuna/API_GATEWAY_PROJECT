from pydantic import BaseModel
from typing import Optional


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    status_code: int


class LogEntry(BaseModel):
    id: int
    timestamp: str
    method: str
    path: str
    service: Optional[str]
    instance_url: Optional[str]
    status_code: int
    latency_ms: float
    client_key: Optional[str]


class ServiceInstanceStatus(BaseModel):
    url: str
    weight: int
    healthy: bool
    last_checked: Optional[str] = None
