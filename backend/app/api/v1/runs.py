from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from typing import Optional
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import require_auth
from app.db.models import InvoiceRun, PurchaseOrder, RunEvent, Vendor
from app.db.session import SessionLocal, get_db
from app.pipeline.file_validation import validate_pdf_bytes
from app.pipeline.orchestrator import process_invoice_run
from app.schemas.run import (
    RunCreatedResponse,
    RunDetailResponse,
    RunEventResponse,
    RunListItem,
    RunListResponse,
)
from app.services.procurement_service import get_purchase_order, get_vendor
from app.services.storage_service import get_storage_service

router = APIRouter(prefix="/runs", tags=["runs"])


def _run_background_task(run_id: UUID) -> None:
    db = SessionLocal()
    try:
        process_invoice_run(db, run_id)
    finally:
        db.close()


@router.post("", response_model=RunCreatedResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_run(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    content = await file.read()
    validation = validate_pdf_bytes(
        content=content,
        filename=file.filename or "invoice.pdf",
        content_type=file.content_type,
        max_upload_bytes=settings.max_upload_bytes,
        max_pdf_pages=settings.max_pdf_pages,
    )
    if not validation.valid:
        code_status = (
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
            if validation.error_code == "FILE_TOO_LARGE"
            else status.HTTP_422_UNPROCESSABLE_ENTITY
        )
        raise HTTPException(status_code=code_status, detail=validation.error_message)

    run_id = uuid4()
    sha256_hex = hashlib.sha256(content).hexdigest()
    object_path = f"runs/{run_id}/{validation.safe_filename}"

    storage = get_storage_service(settings)
    storage.upload_pdf(object_path, content)

    now = datetime.now(timezone.utc)
    run = InvoiceRun(
        id=run_id,
        original_filename=validation.safe_filename,
        storage_path=object_path,
        file_sha256=sha256_hex,
        file_size_bytes=len(content),
        page_count=validation.page_count,
        processing_status="QUEUED",
        reason_codes=[],
        decision_checks=[],
        human_disposition="PENDING",
        created_at=now,
        updated_at=now,
    )
    db.add(run)
    db.add(
        RunEvent(
            run_id=run_id,
            stage_code="FILE_RECEIVED",
            stage_name="File received",
            status="COMPLETED",
            message=f"Received {validation.safe_filename} ({len(content)} bytes) and stored in private bucket.",
            details={"actor": actor, "sha256": sha256_hex, "storage_path": object_path},
            created_at=now,
            completed_at=now,
        )
    )
    db.commit()

    background_tasks.add_task(_run_background_task, run_id)
    return RunCreatedResponse(
        run_id=run_id,
        processing_status="QUEUED",
        message="Invoice received. Processing has started.",
    )


@router.get("", response_model=RunListResponse)
def list_runs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    recommendation: Optional[str] = Query(default=None),
    processing_status: Optional[str] = Query(default=None),
    sort: str = Query(default="newest", pattern="^(newest|oldest)$"),
    _actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
):
    stmt = select(InvoiceRun)
    if recommendation:
        stmt = stmt.where(InvoiceRun.recommendation == recommendation)
    if processing_status:
        stmt = stmt.where(InvoiceRun.processing_status == processing_status)
    stmt = stmt.order_by(InvoiceRun.created_at.desc() if sort == "newest" else InvoiceRun.created_at.asc())
    all_rows = db.execute(stmt).scalars().all()

    vendors = {v.id: v for v in db.execute(select(Vendor)).scalars().all()}
    pos = {p.id: p for p in db.execute(select(PurchaseOrder)).scalars().all()}

    items: list[RunListItem] = []
    q = (search or "").strip().lower()
    for r in all_rows:
        ext = r.extracted_data or {}
        v = vendors.get(r.matched_vendor_id) if r.matched_vendor_id else None
        p = pos.get(r.matched_po_id) if r.matched_po_id else None
        vendor_name = v.legal_name if v else (ext.get("vendor_name") or {}).get("value")
        invoice_number = (ext.get("invoice_number") or {}).get("value")
        invoice_date = ext.get("normalized_invoice_date") or (ext.get("invoice_date") or {}).get("value")
        currency = ext.get("normalized_currency") or (ext.get("currency") or {}).get("value")
        total_amount = ext.get("normalized_total_amount") or (ext.get("total_amount") or {}).get("value")
        po_num = p.po_number if p else None

        if q:
            haystack = " ".join(
                str(x).lower() for x in (r.original_filename, vendor_name, invoice_number, po_num) if x
            )
            if q not in haystack:
                continue

        items.append(
            RunListItem(
                id=r.id,
                original_filename=r.original_filename,
                vendor_name=vendor_name,
                invoice_number=invoice_number,
                invoice_date=str(invoice_date) if invoice_date else None,
                currency=currency,
                total_amount=str(total_amount) if total_amount is not None else None,
                matched_po_number=po_num,
                recommendation=r.recommendation,
                human_disposition=r.human_disposition,
                processing_status=r.processing_status,
                created_at=r.created_at,
            )
        )

    total = len(items)
    start = (page - 1) * page_size
    paged = items[start : start + page_size]
    return RunListResponse(items=paged, total=total, page=page, page_size=page_size)


@router.get("/{run_id}", response_model=RunDetailResponse)
def get_run(
    run_id: UUID,
    _actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
):
    run = db.get(InvoiceRun, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice run not found.")

    events = (
        db.execute(select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.created_at.asc()))
        .scalars()
        .all()
    )
    matched_vendor = get_vendor(db, run.matched_vendor_id) if run.matched_vendor_id else None
    matched_po = get_purchase_order(db, run.matched_po_id) if run.matched_po_id else None

    po_comp = None
    for ev in reversed(events):
        if ev.stage_code == "DECISION" and isinstance(ev.details, dict) and ev.details.get("po_comparison"):
            po_comp = ev.details["po_comparison"]
            break

    return RunDetailResponse(
        id=run.id,
        original_filename=run.original_filename,
        file_sha256=run.file_sha256,
        file_size_bytes=run.file_size_bytes,
        page_count=run.page_count,
        processing_status=run.processing_status,
        recommendation=run.recommendation,
        recommendation_summary=run.recommendation_summary,
        reason_codes=list(run.reason_codes or []),
        decision_checks=list(run.decision_checks or []),
        extracted_data=run.extracted_data,
        extraction_method=run.extraction_method,
        matched_vendor=matched_vendor,
        matched_po=matched_po,
        po_comparison=po_comp,
        human_disposition=run.human_disposition,
        human_review_note=run.human_review_note,
        human_reviewed_by=run.human_reviewed_by,
        human_reviewed_at=run.human_reviewed_at,
        started_at=run.started_at,
        completed_at=run.completed_at,
        processing_duration_ms=run.processing_duration_ms,
        error_message=run.error_message,
        document_download_url=f"/api/v1/runs/{run.id}/document",
        events=[
            RunEventResponse(
                id=ev.id,
                stage_code=ev.stage_code,
                stage_name=ev.stage_name,
                status=ev.status,
                message=ev.message,
                details=ev.details or {},
                created_at=ev.created_at,
                completed_at=ev.completed_at,
            )
            for ev in events
        ],
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


@router.get("/{run_id}/document")
def download_run_document(
    run_id: UUID,
    _actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    run = db.get(InvoiceRun, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice run not found.")
    storage = get_storage_service(settings)
    pdf_bytes = storage.download_pdf(run.storage_path)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{run.original_filename}"'},
    )


@router.post("/{run_id}/retry", response_model=RunCreatedResponse, status_code=status.HTTP_202_ACCEPTED)
def retry_run(
    run_id: UUID,
    background_tasks: BackgroundTasks,
    actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
):
    run = db.get(InvoiceRun, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice run not found.")
    if run.processing_status not in ("FAILED", "INTERRUPTED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only FAILED or INTERRUPTED runs can be retried.",
        )

    now = datetime.now(timezone.utc)
    run.processing_status = "QUEUED"
    run.error_message = None
    run.recommendation = None
    run.recommendation_summary = None
    run.reason_codes = []
    run.decision_checks = []
    run.matched_vendor_id = None
    run.matched_po_id = None
    db.add(
        RunEvent(
            run_id=run_id,
            stage_code="RETRY_QUEUED",
            stage_name="Retry queued",
            status="COMPLETED",
            message=f"Run re-queued for processing by {actor}.",
            details={"actor": actor},
            created_at=now,
            completed_at=now,
        )
    )
    db.commit()

    background_tasks.add_task(_run_background_task, run_id)
    return RunCreatedResponse(
        run_id=run.id,
        processing_status="QUEUED",
        message="Retry queued. Processing has started.",
    )
