# WideStep AI — Demo Agent

A full-stack AI shopping assistant demo for Nigel's wide-fit footwear store.

## Stack
- **Backend**: FastAPI + Anthropic Claude (agentic loop with 7 tools)
- **Frontend**: React 18 + custom CSS
- **Infra**: Docker Compose

## Features Demonstrated
- ✅ Width Fitting Advisor (2E/4E/6E/8E guidance)
- ✅ Live inventory checks with low-stock alerts
- ✅ Back-in-stock signup trigger
- ✅ Cart building with checkout link
- ✅ Order tracking
- ✅ FAQ handling (returns, Klarna, delivery, catalogue)
- ✅ Real-time CRM tagging panel (the differentiator)
- ✅ Medical/diabetic routing

## Quick Start (Docker)

```bash
# 1. Clone the repo
git clone <your-repo>
cd widestep

# 2. Add your API key
cp .env .env
# Edit .env and set ANTHROPIC_API_KEY

# 3. Build and run
docker compose up --build

# 4. Open
# Frontend: http://localhost:3000
# API docs: http://localhost:8000/docs
```

## Local Dev (No Docker)

### Backend
```bash
cd backend
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
REACT_APP_API_URL=http://localhost:8000 npm start
```

## Demo Scenarios for Nigel

| Scenario | What to type |
|---|---|
| Width advisor | "I have bunions and struggle with standard width" |
| Stock check | "Do you have New Balance 574 in 6E, UK9?" |
| Cart build | "Add the New Balance 624 in 4E, UK8 to my cart" |
| Order tracking | "Where's my order? ID: WS-10042" |
| Medical routing | "I'm diabetic and need orthotics-compatible shoes" |
| Catalogue | "I'd like a free catalogue" |
| Klarna | "Do you offer Klarna?" |

## Deployment (Railway)

```bash
# Backend on Railway
railway up --service backend

# Frontend on Vercel
cd frontend
vercel --prod
```

Set `REACT_APP_API_URL` in Vercel to your Railway backend URL.
