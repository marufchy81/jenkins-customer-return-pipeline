"""
Customer Return Policy Microservice
Handles return eligibility, policy lookup, and return request processing.
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import os
from datetime import datetime

from app.routes import returns, policy, health
from app.config import Settings

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
settings = Settings()

app = FastAPI(
    title="Customer Return Policy Service",
    description="Microservice to manage customer return policies, eligibility checks, and return requests.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health.router, tags=["Health"])
app.include_router(policy.router, prefix="/api/v1/policy", tags=["Policy"])
app.include_router(returns.router, prefix="/api/v1/returns", tags=["Returns"])


# ── Global exception handler ──────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal error occurred. Please try again later."},
    )


@app.on_event("startup")
async def startup_event():
    logger.info(f"Return Policy Service v1.0.0 started | env={settings.ENV}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Return Policy Service shutting down")
