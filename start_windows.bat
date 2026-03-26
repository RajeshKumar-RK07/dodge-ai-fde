@echo off
echo ============================================
echo  Dodge AI - ERP Context Graph Setup
echo ============================================

cd backend

echo.
echo [1/4] Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate

echo.
echo [2/4] Installing dependencies...
pip install -r requirements.txt

echo.
echo [3/4] Setting up .env file...
if not exist .env (
    copy .env.example .env
    echo.
    echo  ACTION REQUIRED: Open backend\.env and add your Gemini API key
    echo  Get a free key at: https://ai.google.dev
    echo.
    pause
)

echo.
echo [4/4] Starting backend server...
echo  Backend will run at: http://localhost:8000
echo  Open frontend\index.html in your browser
echo.
uvicorn main:app --reload --port 8000
