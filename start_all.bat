@echo off
title TDTU Student Assistant Launcher
cls
echo ======================================================================
echo                TDTU STUDENT ASSISTANT - SYSTEM STARTUP
echo ======================================================================
echo.

:: 0. Check & Start Ollama if not running
echo [1/3] Checking Ollama service...
curl -s http://localhost:11434/api/tags > nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo       Ollama is not running. Starting Ollama in background...
    start "Ollama Service" /min cmd /c "ollama serve"
    timeout /t 4 /nobreak > nul
) else (
    echo       Ollama is already running.
)

:: 1. Start FastAPI Backend Server
echo [2/3] Starting FastAPI Backend Server on port 8000...
start "TDTU Assistant - Backend (FastAPI)" cmd /k "cd /d "%~dp0" && python -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8000 --reload"

:: 2. Wait 3 seconds
timeout /t 3 /nobreak > nul

:: 3. Start React Frontend Web
echo [3/3] Starting React Frontend Web on port 3000...
start "TDTU Assistant - Frontend (React)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo ======================================================================
echo  System started successfully!
echo  - Ollama LLM:  http://localhost:11434
echo  - Backend API: http://127.0.0.1:8000/docs
echo  - Web Chat UI: http://localhost:3000
echo ======================================================================
echo.
pause
