# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WideStep AI is a demo AI-powered shopping assistant for a wide-fit footwear store. The key differentiator is a real-time CRM tagging panel that builds customer profiles during chat conversations. It uses Claude's tool-use (agentic loop) capability.

## Development Commands

### Local Dev (Docker Compose)
```bash
# Build and start both services
docker compose up --build

# Frontend: http://localhost:3000
# Backend API docs: http://localhost:8000/docs
```

### Local Dev (No Docker)
```bash
# Backend
cd backend
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
REACT_APP_API_URL=http://localhost:8000 npm start
```

### Helper Scripts
```bash
./dev.sh      # Starts both services locally with .env loading
./deploy.sh   # Deploys backend to Railway + frontend to Vercel
```

### No test suite or linter is configured.

## Architecture

### Backend (`backend/main.py`)

FastAPI app running an agentic loop with Claude `claude-sonnet-4-5`. On each `POST /chat` request, it runs up to 8 iterations: Claude decides which tools to call → tools execute → results returned to Claude → repeat until a text response is generated.

**7 tools defined:**
- `search_products` — filter `catalog.json` by width/category/brand/price/use case
- `check_stock` — per-variant inventory lookup
- `build_cart` — generate a checkout URL
- `get_order_status` — lookup by order ID or email
- `trigger_back_in_stock` — register email for restock alerts
- `update_crm_tags` — write profile data to `CRM_STORE[session_id]`
- `handle_catalogue_request` — collect name/address for a print catalogue

**Data is in-memory only** — `CRM_STORE` (dict) and stock quantities are lost on restart.

**Routes:**
- `POST /chat` — accepts `{session_id, message, history[]}`, returns `{reply, crm_tags, session_id}`
- `GET /crm/{session_id}` — returns current CRM profile for a session
- `GET /health` — health check

### Frontend (`frontend/src/App.js`)

React 18 single-page app. Each message sends the full conversation history to `/chat` (no server-side session persistence). The response includes `crm_tags` which are rendered live in the CRM sidebar panel.

**Session ID** is a UUID generated per browser session via `uuid` and kept in state (resets on page reload).

### Product Data (`backend/catalog.json`)

Static JSON with 6 products, each with variants by width (2E/4E/6E/8E) and UK size, plus a demo order and FAQs. Loaded at startup into memory.

## Environment Variables

| Variable | Where | Purpose |
|----------|-------|---------|
| `ANTHROPIC_API_KEY` | Backend | Required — Claude API access |
| `ALLOWED_ORIGINS` | Backend | CORS whitelist (defaults to `*`) |
| `REACT_APP_API_URL` | Frontend (build-time) | Backend base URL (defaults to `http://localhost:8000`) |
| `PORT` | Backend | Injected by Railway at runtime |

## Deployment

- **Backend**: Railway — config in `railway.toml`, Dockerfile at `backend/Dockerfile`
- **Frontend**: Vercel — config in `frontend/vercel.json`, static build served via nginx
