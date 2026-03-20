#!/bin/bash
# dev.sh — Start both services locally without Docker
# Usage: chmod +x dev.sh && ./dev.sh

set -e

if [ -z "$ANTHROPIC_API_KEY" ]; then
  if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Loaded .env"
  else
    echo "❌ No .env file and ANTHROPIC_API_KEY not set."
    echo "   cp .env.example .env  →  add your key"
    exit 1
  fi
fi

# Kill any existing processes on these ports
fuser -k 8000/tcp 2>/dev/null || true
fuser -k 3000/tcp 2>/dev/null || true

echo "🚀 Starting backend on :8000..."
cd backend
pip install -q -r requirements.txt
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

sleep 2

echo "🚀 Starting frontend on :3000..."
cd frontend
npm install --silent
REACT_APP_API_URL=http://localhost:8000 npm start &
FRONTEND_PID=$!
cd ..

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  WideStep running locally"
echo "  Frontend → http://localhost:3000"
echo "  API docs → http://localhost:8000/docs"
echo "  Ctrl+C to stop both"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Trap Ctrl+C and kill both
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
