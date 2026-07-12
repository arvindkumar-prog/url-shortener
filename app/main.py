import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import engine
from app import models
from app.routers import urls, users

# Create all tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="URL Shortener API",
    description="Production-grade URL shortener with auth, caching, and analytics",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start_time = time.time()
    print(f"\n[{request_id}] → {request.method} {request.url.path}")
    response = await call_next(request)
    duration = (time.time() - start_time) * 1000
    print(f"[{request_id}] ← {response.status_code} ({duration:.2f}ms)")
    return response

# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "message": str(exc)}
    )

# Include routers
app.include_router(users.router)
app.include_router(urls.router)

@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "1.0.0"}