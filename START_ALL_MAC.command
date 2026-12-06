#!/bin/bash

set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=========================================="
echo " AI Smart University Assistant"
echo "=========================================="

# Local development configuration
export APP_ENV=development
export APP_ORIGIN=http://localhost:5173
export COOKIE_SECURE=false

export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://sua:sua_local_dev_2026@127.0.0.1:5433/sua_db}"

echo "[1/5] Starting PostgreSQL..."

if ! docker info >/dev/null 2>&1; then
    open -a Docker

    for i in {1..60}; do
        docker info >/dev/null 2>&1 && break
        sleep 2
    done
fi

docker info >/dev/null 2>&1 || {
    echo "Docker is not available."
    exit 1
}

if ! docker container inspect sua-postgres >/dev/null 2>&1; then
    echo "Missing sua-postgres container. Complete database setup first."
    exit 1
fi

docker start sua-postgres >/dev/null

for i in {1..30}; do
    docker exec sua-postgres pg_isready -U sua -d sua_db >/dev/null 2>&1 && break
    sleep 2
done

docker exec sua-postgres pg_isready -U sua -d sua_db

echo "[2/5] Starting Ollama..."

brew services start ollama

if ! ollama list | grep -q 'qwen3:4b'; then
    ollama pull qwen3:4b
fi

echo "[3/5] Preparing backend..."

cd "$ROOT/backend"

if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
    .venv/bin/python -m pip install -e ".[dev]"
fi

source .venv/bin/activate
alembic upgrade head

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    if [ -n "$BACKEND_PID" ]; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    if [ -n "$FRONTEND_PID" ]; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
}

trap cleanup EXIT
trap 'exit 0' INT TERM

echo "[4/5] Starting backend..."

if curl -fsS http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1; then
    echo "Backend is already running."
elif lsof -tiTCP:8000 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port 8000 is occupied. Check the existing process."
    exit 1
else
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
    BACKEND_PID=$!
fi

for i in {1..60}; do
    curl -fsS http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1 && break
    sleep 2
done

curl -fsS http://127.0.0.1:8000/api/v1/health
echo

echo "[5/5] Starting frontend..."

cd "$ROOT/frontend"

if [ ! -d node_modules ]; then
    npm ci
fi

if lsof -tiTCP:5173 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port 5173 already has a running service. Reusing it."
else
    VITE_MOCK_MODE=false \
    VITE_API_TARGET=http://127.0.0.1:8000 \
    npm run dev -- --port 5173 --strictPort &
    FRONTEND_PID=$!
fi

for i in {1..30}; do
    curl -fsS http://localhost:5173 >/dev/null 2>&1 && break
    sleep 2
done

curl -fsS http://localhost:5173 >/dev/null

echo ""
echo "=========================================="
echo " Application available"
echo " Website: http://localhost:5173"
echo " API: http://127.0.0.1:8000/api/v1/docs"
echo "=========================================="

open http://localhost:5173

echo "Keep this Terminal open for services started here."
echo "Press Ctrl+C to stop those application processes."

wait
