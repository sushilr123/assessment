from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import time
import logging
from typing import Dict, Any
import json
import os
from pathlib import Path

from .database import init_database
from .routes import router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Coverage Planning API",
    description="A full-stack project for robotic coverage planning with obstacle avoidance",
    version="1.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_database()
    logger.info("Database initialized successfully")

# Include API routes
app.include_router(router)

# Mount static files for frontend
# Serve static files (frontend)
frontend_path = Path(__file__).parent.parent.parent / "frontend"
if os.path.exists(frontend_path):
    # Mount static files with higher priority for specific files
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")
    
    @app.get("/app.js")
    async def get_app_js():
        return FileResponse(os.path.join(frontend_path, "app.js"))
    
    @app.get("/style.css")
    async def get_style_css():
        return FileResponse(os.path.join(frontend_path, "style.css"))
    
    @app.get("/")
    async def read_index():
        return FileResponse(os.path.join(frontend_path, "index.html"))
else:
    logger.warning(f"Frontend directory not found at {frontend_path}")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request timing middleware
request_metrics = []

@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start_time) * 1000
    
    log_data = {
        "method": request.method,
        "url": str(request.url),
        "status_code": response.status_code,
        "duration_ms": round(duration_ms, 2),
        "timestamp": time.time()
    }
    
    request_metrics.append(log_data)
    
    # Keep only last 1000 requests
    if len(request_metrics) > 1000:
        request_metrics.pop(0)
    
    logger.info(f"Request: {json.dumps(log_data)}")
    
    return response

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": time.time()}

@app.get("/metrics")
def get_metrics():
    """Get basic request metrics"""
    if not request_metrics:
        return {"message": "No metrics available yet"}
    
    durations = [m["duration_ms"] for m in request_metrics[-100:]]  # Last 100 requests
    
    return {
        "total_requests": len(request_metrics),
        "last_100_requests": {
            "count": len(durations),
            "avg_duration_ms": round(sum(durations) / len(durations), 2) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0
        }
    }

# Request timing middleware
@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start_time) * 1000
    
    log_data = {
        "method": request.method,
        "url": str(request.url),
        "status_code": response.status_code,
        "duration_ms": round(duration_ms, 2),
        "timestamp": time.time()
    }
    
    logger.info(f"Request: {json.dumps(log_data)}")
    
    return response

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "timestamp": time.time()}

@app.get("/")
def root():
    """Root endpoint with basic info"""
    return {
        "message": "Coverage Planning API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "api_docs": "/docs",
            "metrics": "/metrics"
        }
    }

# Metrics endpoint (basic implementation)
request_metrics = []

@app.get("/metrics")
def get_metrics():
    """Get basic request metrics"""
    if not request_metrics:
        return {"message": "No metrics available yet"}
    
    durations = [m["duration_ms"] for m in request_metrics[-100:]]  # Last 100 requests
    
    return {
        "total_requests": len(request_metrics),
        "last_100_requests": {
            "count": len(durations),
            "avg_duration_ms": round(sum(durations) / len(durations), 2) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)