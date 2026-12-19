#!/bin/bash

# PharmaVision-AI - Startup Script
# Runs both backend and frontend servers

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
SAFETY_SERVICE_DIR="$PROJECT_DIR/services/safety-service"

echo "🚀 Starting PharmaVision-AI..."
echo ""

# Check if venv exists, create if not
if [ ! -d "$BACKEND_DIR/venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv "$BACKEND_DIR/venv"
    source "$BACKEND_DIR/venv/bin/activate"
    echo "📦 Installing Python dependencies..."
    pip install -r "$BACKEND_DIR/requirements.txt"
else
    source "$BACKEND_DIR/venv/bin/activate"
fi

# Check if node_modules exists
if [ ! -d "$PROJECT_DIR/node_modules" ]; then
    echo "📦 Installing Node.js dependencies..."
    cd "$PROJECT_DIR"
    npm install
fi

echo ""
echo "✨ Starting servers..."
echo "   Backend:  http://localhost:8000"
echo "   Safety service: http://localhost:8001"
echo "   Frontend: http://localhost:5173"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"
echo ""

# Start safety microservice in background using the backend virtual environment.
cd "$SAFETY_SERVICE_DIR"
"$BACKEND_DIR/venv/bin/uvicorn" app.main:app --reload --port 8001 &
SAFETY_PID=$!

# Start backend in background
cd "$BACKEND_DIR"
source venv/bin/activate
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend
cd "$PROJECT_DIR"
npm run dev &
FRONTEND_PID=$!

# Handle Ctrl+C to kill both processes
trap "echo ''; echo 'Stopping servers...'; kill $BACKEND_PID $SAFETY_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# Wait for both processes
wait
