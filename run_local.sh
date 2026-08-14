#!/usr/bin/env bash
# Launches all 6 mock backend instances (2 per service) + the API Gateway.
# Run from the project root: ./run_local.sh
# Stop everything with Ctrl+C.

set -e

PIDS=()

cleanup() {
    echo "Stopping all services..."
    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null || true
    done
}
trap cleanup EXIT

start_instance() {
    local name=$1 instance=$2 port=$3
    SERVICE_NAME=$name INSTANCE_ID=$instance PORT=$port \
        python backend_services/mock_service.py &
    PIDS+=($!)
    echo "Started $name ($instance) on port $port [pid $!]"
}

echo "Starting backend service instances..."
start_instance "user-service"    "instance-1" 9001
start_instance "user-service"    "instance-2" 9002
start_instance "order-service"   "instance-1" 9003
start_instance "order-service"   "instance-2" 9004
start_instance "product-service" "instance-1" 9005
start_instance "product-service" "instance-2" 9006

sleep 2

echo "Starting API Gateway on port 8000..."
uvicorn gateway.main:app --host 0.0.0.0 --port 8000 --reload &
PIDS+=($!)

echo ""
echo "All services running. Gateway available at http://localhost:8000"
echo "Try:  curl -H 'X-API-Key: demo-key-123' http://localhost:8000/api/users/"
echo ""
wait
