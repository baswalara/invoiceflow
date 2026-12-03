from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.session import get_db
from app.schemas.run import HumanReviewRequest
from app.services.review_service import apply_human_review

router = APIRouter(prefix="/runs", tags=["review"])


@router.post("/{run_id}/review")
def review_run(
    run_id: UUID,
    body: HumanReviewRequest,
    actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
):
    run = apply_human_review(
        db=db,
        run_id=run_id,
        action=body.action,
        note=body.note,
        actor=actor,
        override_recommendation=body.override_recommendation,
    )
    return {
        "run_id": str(run.id),
        "recommendation": run.recommendation,
        "human_disposition": run.human_disposition,
        "human_review_note": run.human_review_note,
        "human_reviewed_by": run.human_reviewed_by,
        "human_reviewed_at": run.human_reviewed_at,
    }
