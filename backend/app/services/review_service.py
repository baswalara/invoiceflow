from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import InvoiceRun, RunEvent


def apply_human_review(
    db: Session,
    run_id: UUID,
    action: str,
    note: str | None,
    actor: str,
    override_recommendation: str | None = None,
) -> InvoiceRun:
    run = db.execute(select(InvoiceRun).where(InvoiceRun.id == run_id)).scalars().first()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice run not found.")
    if run.processing_status != "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only completed runs can be reviewed.",
        )

    clean_note = (note or "").strip()
    if action in ("OVERRIDDEN", "REJECTED") and not clean_note:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A reviewer note is required when rejecting or overriding a recommendation.",
        )

    prev_disposition = run.human_disposition
    now = datetime.now(timezone.utc)
    run.human_disposition = action
    run.human_review_note = clean_note or None
    run.human_reviewed_by = actor
    run.human_reviewed_at = now

    ev = RunEvent(
        run_id=run.id,
        stage_code="HUMAN_REVIEW",
        stage_name="Human review",
        status="COMPLETED",
        message=f"Reviewer ({actor}) marked disposition as {action}" + (f": {clean_note}" if clean_note else "."),
        details={
            "previous_disposition": prev_disposition,
            "new_disposition": action,
            "system_recommendation": run.recommendation,
            "override_recommendation": override_recommendation,
            "actor": actor,
            "note": clean_note,
        },
        created_at=now,
        completed_at=now,
    )
    db.add(ev)
    db.commit()
    db.refresh(run)
    return run
