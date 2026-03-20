#!/bin/bash
# deploy.sh — Deploy WideStep to Railway (backend) + Vercel (frontend)
# Run from project root: chmod +x deploy.sh && ./deploy.sh

set -e

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   WideStep AI — Deploy Script        ║"
echo "╚══════════════════════════════════════╝"
echo ""

# ── Preflight checks ────────────────────────────────────────────────────────
check_cmd() {
  if ! command -v "$1" &>/dev/null; then
    echo "❌ '$1' not found. Install it first:"
    echo "   $2"
    exit 1
  fi
}

check_cmd git    "https://git-scm.com"
check_cmd railway "npm install -g @railway/cli  →  then: railway login"
check_cmd vercel  "npm install -g vercel  →  then: vercel login"

if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "❌ ANTHROPIC_API_KEY is not set."
  echo "   Run: export ANTHROPIC_API_KEY=sk-ant-..."
  exit 1
fi

echo "✅ All prerequisites met."
echo ""

# ── Git init if needed ───────────────────────────────────────────────────────
if [ ! -d ".git" ]; then
  echo "→ Initialising git repo..."
  git init
  git add .
  git commit -m "Initial WideStep demo commit"
fi

# ── Backend → Railway ────────────────────────────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo " STEP 1: Deploying backend to Railway"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

railway up --service widestep-backend --dockerfile backend/Dockerfile

echo "→ Setting ANTHROPIC_API_KEY on Railway..."
railway variables set ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY" --service widestep-backend

BACKEND_URL=$(railway domain --service widestep-backend 2>/dev/null | head -1)

if [ -z "$BACKEND_URL" ]; then
  echo ""
  echo "⚠️  Could not auto-detect Railway URL."
  read -rp "   Paste your Railway backend URL (e.g. https://xxx.up.railway.app): " BACKEND_URL
fi

echo "✅ Backend live at: $BACKEND_URL"
echo ""

# ── Frontend → Vercel ────────────────────────────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo " STEP 2: Deploying frontend to Vercel"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd frontend

REACT_APP_API_URL="$BACKEND_URL" vercel --prod --yes \
  --build-env REACT_APP_API_URL="$BACKEND_URL"

FRONTEND_URL=$(vercel --prod 2>/dev/null | grep "https://" | tail -1 || echo "")
cd ..

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║  ✅  WideStep Demo is LIVE                           ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║                                                      ║"
printf "║  🌐 Demo URL:    %-36s║\n" "${FRONTEND_URL:-"Check Vercel dashboard"}"
printf "║  🔧 API Docs:    %-36s║\n" "${BACKEND_URL}/docs"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
echo "Send Nigel this URL: ${FRONTEND_URL}"
echo ""
