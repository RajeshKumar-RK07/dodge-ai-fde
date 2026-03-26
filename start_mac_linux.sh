#!/bin/bash
set -e

echo "============================================"
echo " Dodge AI - ERP Context Graph Setup"
echo "============================================"

cd backend

echo ""
echo "[1/4] Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo ""
echo "[2/4] Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "[3/4] Setting up .env file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "  ⚠️  ACTION REQUIRED:"
    echo "  Open backend/.env and paste your Gemini API key"
    echo "  Get a FREE key at: https://ai.google.dev"
    echo ""
    echo "  Press Enter after you've added your key..."
    read
fi

echo ""
echo "[4/4] Starting backend server..."
echo "  ✅ Backend will run at: http://localhost:8000"
echo "  ✅ Open frontend/index.html in your browser"
echo ""
uvicorn main:app --reload --port 8000
