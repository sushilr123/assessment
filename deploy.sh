#!/bin/bash

# Coverage Planning System Deployment Script
# This script sets up and runs the coverage planning application

echo "🚀 Coverage Planning System Deployment"
echo "======================================"

# Check Python version
python_version=$(python --version 2>&1)
echo "✓ Python Version: $python_version"

# Check if we're in the right directory
if [ ! -f "requirements.txt" ]; then
    echo "❌ Error: requirements.txt not found. Please run this script from the project root directory."
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to install dependencies"
    exit 1
fi

echo "✓ Dependencies installed successfully"

# Run tests to validate deployment
echo "🧪 Running tests..."
python -m pytest tests/ -v --tb=short

if [ $? -ne 0 ]; then
    echo "❌ Error: Tests failed. Please check the test output above."
    exit 1
fi

echo "✅ All tests passed!"

# Check if server is already running
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null ; then
    echo "⚠️  Warning: Port 8000 is already in use. Attempting to stop existing server..."
    pkill -f "uvicorn"
    sleep 2
fi

# Start the server
echo "🌐 Starting the Coverage Planning Server..."
echo "   - Web Interface: http://127.0.0.1:8000"
echo "   - API Documentation: http://127.0.0.1:8000/docs"
echo "   - Health Check: http://127.0.0.1:8000/health"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

cd backend
python run_server.py