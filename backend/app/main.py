from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text

from app.api.v1 import auth, dashboard, purchase_orders, review, runs, vendors
from app.core.config import get_settings
from app.db.base import Base
from app.db.models import InvoiceRun, RunEvent
from app.db.session import SessionLocal, engine


def _recover_interrupted_runs() -> None:
    db = SessionLocal()
    try:
        stale = (
            db.execute(select(InvoiceRun).where(InvoiceRun.processing_status == "RUNNING"))
            .scalars()
            .all()
        )
        now = datetime.now(timezone.utc)
        for run in stale:
            run.processing_status = "INTERRUPTED"
            run.error_message = "Run interrupted by server restart; safe to retry."
            db.add(
                RunEvent(
                    run_id=run.id,
                    stage_code="INTERRUPTED",
                    stage_name="Processing interrupted",
                    status="FAILED",
                    message="Processing was interrupted by a server restart. Click Retry to reprocess.",
                    details={},
                    created_at=now,
                    completed_at=now,
                )
            )
        if stale:
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    _recover_interrupted_runs()
    yield


settings = get_settings()
app = FastAPI(
    title="InvoiceFlow API",
    version="1.0.0",
    description="AI-assisted Accounts Payable invoice processing from PDF to explainable decision.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/ready")
def health_ready():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    finally:
        db.close()


app.include_router(auth.router, prefix="/api/v1")
app.include_router(runs.router, prefix="/api/v1")
app.include_router(review.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(vendors.router, prefix="/api/v1")
app.include_router(purchase_orders.router, prefix="/api/v1")
