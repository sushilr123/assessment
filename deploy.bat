@echo off
REM Coverage Planning System Deployment Script for Windows
REM This script sets up and runs the coverage planning application

echo 🚀 Coverage Planning System Deployment
echo ======================================

REM Check if we're in the right directory
if not exist "requirements.txt" (
    echo ❌ Error: requirements.txt not found. Please run this script from the project root directory.
    pause
    exit /b 1
)

REM Display Python version
echo ✓ Checking Python installation...
python --version
if errorlevel 1 (
    echo ❌ Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Install dependencies
echo 📦 Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Error: Failed to install dependencies
    pause
    exit /b 1
)

echo ✓ Dependencies installed successfully

REM Run tests to validate deployment
echo 🧪 Running tests...
python -m pytest tests/ -v --tb=short
if errorlevel 1 (
    echo ❌ Error: Tests failed. Please check the test output above.
    pause
    exit /b 1
)

echo ✅ All tests passed!

REM Check if port 8000 is in use and attempt to free it
echo 🔍 Checking if port 8000 is available...
netstat -ano | findstr :8000 > nul
if not errorlevel 1 (
    echo ⚠️ Warning: Port 8000 is already in use. Attempting to stop existing processes...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do taskkill /f /pid %%a 2>nul
    timeout /t 2 > nul
)

REM Start the server
echo 🌐 Starting the Coverage Planning Server...
echo    - Web Interface: http://127.0.0.1:8000
echo    - API Documentation: http://127.0.0.1:8000/docs  
echo    - Health Check: http://127.0.0.1:8000/health
echo.
echo Press Ctrl+C to stop the server
echo.

cd backend
python run_server.py

pause