from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import tempfile
import time
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import InvoiceRun, PurchaseOrder, RunEvent, Vendor
from app.pipeline.decision_engine import evaluate_decision
from app.pipeline.duplicate_detector import PriorRunSummary, detect_duplicates
from app.pipeline.field_extractor import PageContent, extract_canonical_invoice
from app.pipeline.field_validator import validate_invoice_fields
from app.pipeline.normalizer import parse_date, parse_decimal
from app.pipeline.ocr_engine import run_ocr_on_pages
from app.pipeline.pdf_extractor import extract_native_text
from app.pipeline.po_matcher import match_purchase_order
from app.pipeline.reconciliation import PORecord, RunAmountRecord, calculate_po_balance
from app.pipeline.vendor_matcher import VendorRecord, match_vendor
from app.services.storage_service import StorageBackend, get_storage_service


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _record_event(
    db: Session,
    run_id: UUID,
    stage_code: str,
    stage_name: str,
    status: str,
    message: str,
    details: dict | None = None,
) -> None:
    now = _utcnow()
    ev = RunEvent(
        run_id=run_id,
        stage_code=stage_code,
        stage_name=stage_name,
        status=status,
        message=message,
        details=details or {},
        created_at=now,
        completed_at=now if status in ("COMPLETED", "FAILED", "SKIPPED") else None,
    )
    db.add(ev)
    db.commit()


def _load_vendor_records(db: Session) -> list[VendorRecord]:
    rows = db.execute(select(Vendor)).scalars().all()
    return [
        VendorRecord(
            id=v.id,
            vendor_code=v.vendor_code,
            legal_name=v.legal_name,
            normalized_name=v.normalized_name,
            aliases=list(v.aliases or []),
            tax_id=v.tax_id,
            status=v.status,
            allowed_currencies=list(v.allowed_currencies or []),
        )
        for v in rows
    ]


def _load_po_records(db: Session) -> list[PORecord]:
    rows = db.execute(select(PurchaseOrder)).scalars().all()
    return [
        PORecord(
            id=p.id,
            po_number=p.po_number,
            vendor_id=p.vendor_id,
            currency=p.currency,
            total_amount=Decimal(p.total_amount),
            status=p.status,
            po_date=p.po_date,
            description=p.description,
            tolerance_amount=Decimal(p.tolerance_amount),
            tolerance_percent=Decimal(p.tolerance_percent),
        )
        for p in rows
    ]


def _load_prior_runs(db: Session, exclude_run_id: UUID) -> tuple[list[PriorRunSummary], list[RunAmountRecord]]:
    rows = (
        db.execute(
            select(InvoiceRun)
            .where(InvoiceRun.id != exclude_run_id)
            .where(InvoiceRun.processing_status == "COMPLETED")
            .order_by(InvoiceRun.created_at.asc())
        )
        .scalars()
        .all()
    )
    summaries: list[PriorRunSummary] = []
    amounts: list[RunAmountRecord] = []
    for r in rows:
        ext = r.extracted_data or {}
        norm_inv = ext.get("normalized_invoice_number")
        inv_date_raw = ext.get("normalized_invoice_date")
        inv_date = parse_date(inv_date_raw) if isinstance(inv_date_raw, str) else None
        tot_raw = ext.get("normalized_total_amount")
        tot_dec = parse_decimal(str(tot_raw)) if tot_raw is not None else None
        summaries.append(
            PriorRunSummary(
                run_id=r.id,
                file_sha256=r.file_sha256,
                matched_vendor_id=r.matched_vendor_id,
                normalized_invoice_number=norm_inv,
                invoice_date=inv_date,
                total_amount=tot_dec,
                recommendation=r.recommendation,
                human_disposition=r.human_disposition,
            )
        )
        amounts.append(
            RunAmountRecord(
                run_id=r.id,
                matched_po_id=r.matched_po_id,
                recommendation=r.recommendation,
                human_disposition=r.human_disposition,
                total_amount=tot_dec,
            )
        )
    return summaries, amounts


def process_invoice_run(
    db: Session,
    run_id: UUID,
    storage: Optional[StorageBackend] = None,
    settings: Optional[Settings] = None,
) -> None:
    cfg = settings or get_settings()
    store = storage or get_storage_service(cfg)
    start_ns = time.monotonic_ns()

    run = db.get(InvoiceRun, run_id)
    if run is None:
        return

    run.processing_status = "RUNNING"
    run.started_at = _utcnow()
    run.error_message = None
    db.commit()

    try:
        with tempfile.TemporaryDirectory(prefix="invoiceflow_") as tmpdir:
            local_pdf = Path(tmpdir) / "invoice.pdf"
            pdf_bytes = store.download_pdf(run.storage_path)
            local_pdf.write_bytes(pdf_bytes)

            # Stage: Document validation
            _record_event(
                db, run_id, "DOC_VALIDATION", "Document validation", "COMPLETED",
                f"Validated PDF ({run.page_count} page(s), {run.file_size_bytes} bytes).",
                {"page_count": run.page_count, "file_sha256": run.file_sha256},
            )

            # Stage: Native text extraction
            native_res = extract_native_text(str(local_pdf), min_chars_per_page=cfg.min_native_text_chars_per_page)
            _record_event(
                db, run_id, "TEXT_EXTRACTION", "Native text extraction", "COMPLETED",
                f"Extracted {native_res.total_chars} characters across {native_res.page_count} page(s).",
                {"total_chars": native_res.total_chars, "pages_needing_ocr": native_res.needs_ocr_pages},
            )

            # Stage: OCR fallback
            page_contents: list[PageContent] = []
            ocr_pages_map = {}
            if native_res.needs_ocr_pages:
                _record_event(
                    db, run_id, "OCR_FALLBACK", "OCR fallback", "IN_PROGRESS",
                    f"Running Tesseract OCR on page(s): {', '.join(map(str, native_res.needs_ocr_pages))}.",
                )
                ocr_res = run_ocr_on_pages(
                    str(local_pdf),
                    native_res.needs_ocr_pages,
                    dpi=cfg.ocr_dpi,
                    language=cfg.ocr_language,
                )
                for p in ocr_res.pages:
                    ocr_pages_map[p.page_number] = p
                if ocr_res.succeeded:
                    _record_event(
                        db, run_id, "OCR_FALLBACK", "OCR fallback", "COMPLETED",
                        f"Tesseract OCR completed for {len(ocr_res.pages)} page(s).",
                        {
                            "pages": [
                                {"page": p.page_number, "words": p.word_count, "mean_confidence": p.mean_confidence}
                                for p in ocr_res.pages
                            ]
                        },
                    )
                else:
                    _record_event(
                        db, run_id, "OCR_FALLBACK", "OCR fallback", "FAILED",
                        ocr_res.error_message or "OCR failed; continuing with available text for REVIEW.",
                    )
            else:
                _record_event(
                    db, run_id, "OCR_FALLBACK", "OCR fallback", "SKIPPED",
                    "Sufficient native text detected on all pages; OCR not required.",
                )

            used_native = False
            used_ocr = False
            for np in native_res.pages:
                if np.page_number in ocr_pages_map and ocr_pages_map[np.page_number].text.strip():
                    op = ocr_pages_map[np.page_number]
                    used_ocr = True
                    page_contents.append(
                        PageContent(
                            page_number=np.page_number,
                            text=op.text,
                            source="ocr",
                            ocr_confidence=op.mean_confidence,
                        )
                    )
                else:
                    if np.text.strip():
                        used_native = True
                    page_contents.append(
                        PageContent(
                            page_number=np.page_number,
                            text=np.text,
                            source="native_text",
                        )
                    )

            if used_ocr and used_native:
                extraction_method = "MIXED"
            elif used_ocr:
                extraction_method = "OCR"
            else:
                extraction_method = "NATIVE_TEXT"

            # Stage: Field extraction
            invoice = extract_canonical_invoice(page_contents)
            _record_event(
                db, run_id, "FIELD_EXTRACTION", "Field extraction", "COMPLETED",
                f"Extracted invoice fields using {extraction_method}.",
                {
                    "vendor_name": invoice.vendor_name.value,
                    "invoice_number": invoice.invoice_number.value,
                    "invoice_date": str(invoice.normalized_invoice_date) if invoice.normalized_invoice_date else None,
                    "currency": invoice.normalized_currency,
                    "total_amount": str(invoice.normalized_total_amount) if invoice.normalized_total_amount else None,
                    "po_reference": invoice.po_reference.value,
                },
            )

            # Stage: Field validation
            field_val = validate_invoice_fields(invoice, high_threshold=cfg.field_confidence_threshold)
            _record_event(
                db, run_id, "FIELD_VALIDATION", "Field validation", "COMPLETED",
                "Validated required fields, confidence thresholds, and arithmetic.",
                {
                    "critical_fields_ok": field_val.critical_fields_ok,
                    "high_confidence_ok": field_val.high_confidence_ok,
                    "arithmetic_ok": field_val.arithmetic_ok,
                },
            )

            # Stage: Vendor matching
            vendors = _load_vendor_records(db)
            vendor_match = match_vendor(
                invoice.vendor_name.value,
                invoice.vendor_tax_id.value,
                vendors,
            )
            _record_event(
                db, run_id, "VENDOR_MATCHING", "Vendor matching", "COMPLETED",
                (
                    f"Matched vendor {vendor_match.vendor.legal_name} ({vendor_match.match_type})."
                    if vendor_match.matched and vendor_match.vendor
                    else f"Vendor resolution: {vendor_match.match_type}."
                ),
                {
                    "match_type": vendor_match.match_type,
                    "vendor_code": vendor_match.vendor.vendor_code if vendor_match.vendor else None,
                    "candidates": [
                        {"vendor_code": c.vendor.vendor_code, "legal_name": c.vendor.legal_name, "score": c.score}
                        for c in vendor_match.candidates
                    ],
                },
            )

            # Load prior runs & POs
            prior_summaries, prior_amounts = _load_prior_runs(db, run_id)
            pos = _load_po_records(db)

            # Stage: PO matching
            po_match = match_purchase_order(
                invoice.normalized_po_reference,
                vendor_match.vendor.id if vendor_match.vendor else None,
                invoice.normalized_currency,
                invoice.normalized_total_amount,
                pos,
                prior_amounts,
            )
            _record_event(
                db, run_id, "PO_MATCHING", "PO matching", "COMPLETED",
                (
                    f"PO match status: {po_match.status}"
                    + (f" ({po_match.po.po_number})" if po_match.po else "")
                ),
                {
                    "status": po_match.status,
                    "po_number": po_match.po.po_number if po_match.po else None,
                    "candidates": [p.po_number for p in po_match.candidates],
                },
            )

            # Stage: Duplicate detection
            dup_res = detect_duplicates(
                current_run_id=run_id,
                file_sha256=run.file_sha256,
                matched_vendor_id=vendor_match.vendor.id if vendor_match.vendor else None,
                normalized_invoice_number=invoice.normalized_invoice_number,
                invoice_date=invoice.normalized_invoice_date,
                total_amount=invoice.normalized_total_amount,
                prior_runs=prior_summaries,
                date_window_days=cfg.duplicate_date_window_days,
            )
            _record_event(
                db, run_id, "DUPLICATE_DETECTION", "Duplicate detection", "COMPLETED",
                dup_res.reason or "No duplicate found.",
                {
                    "status": dup_res.status,
                    "matching_run_id": str(dup_res.matching_run_id) if dup_res.matching_run_id else None,
                },
            )

            # Stage: Reconciliation + Final Decision (lock PO row in transaction for concurrency safety)
            po_balance = None
            if po_match.po is not None:
                locked_po = (
                    db.execute(
                        select(PurchaseOrder)
                        .where(PurchaseOrder.id == po_match.po.id)
                        .with_for_update()
                    )
                    .scalars()
                    .first()
                )
                if locked_po is not None:
                    _, latest_amounts = _load_prior_runs(db, run_id)
                    po_rec = PORecord(
                        id=locked_po.id,
                        po_number=locked_po.po_number,
                        vendor_id=locked_po.vendor_id,
                        currency=locked_po.currency,
                        total_amount=Decimal(locked_po.total_amount),
                        status=locked_po.status,
                        po_date=locked_po.po_date,
                        description=locked_po.description,
                        tolerance_amount=Decimal(locked_po.tolerance_amount),
                        tolerance_percent=Decimal(locked_po.tolerance_percent),
                    )
                    po_balance = calculate_po_balance(po_rec, latest_amounts)

            _record_event(
                db, run_id, "RECONCILIATION", "Reconciliation & tolerance", "COMPLETED",
                (
                    f"Remaining PO balance before invoice: {po_balance.remaining_balance} {po_match.po.currency} "
                    f"(tolerance {po_balance.tolerance})."
                    if po_balance and po_match.po
                    else "PO balance reconciliation skipped (no exact PO matched)."
                ),
                {
                    "po_total": str(po_balance.po_total),
                    "counted_amount": str(po_balance.counted_amount),
                    "remaining_balance": str(po_balance.remaining_balance),
                    "tolerance": str(po_balance.tolerance),
                } if po_balance else {},
            )

            decision = evaluate_decision(
                invoice=invoice,
                field_validation=field_val,
                vendor_match=vendor_match,
                po_match=po_match,
                duplicate_result=dup_res,
                po_balance=po_balance,
            )

            # Persist final run state
            run = db.get(InvoiceRun, run_id)
            assert run is not None
            run.processing_status = "COMPLETED"
            run.extraction_method = extraction_method
            run.extracted_data = invoice.model_dump(mode="json")
            run.matched_vendor_id = decision.matched_vendor_id
            run.matched_po_id = decision.matched_po_id
            run.recommendation = decision.recommendation
            run.recommendation_summary = decision.summary
            run.reason_codes = decision.reason_codes
            run.decision_checks = [c.model_dump(mode="json") for c in decision.checks]
            run.completed_at = _utcnow()
            run.processing_duration_ms = int((time.monotonic_ns() - start_ns) // 1_000_000)

            _record_event(
                db, run_id, "DECISION", "Decision generated", "COMPLETED",
                f"Recommendation: {decision.recommendation} — {decision.summary}",
                {
                    "recommendation": decision.recommendation,
                    "reason_codes": decision.reason_codes,
                    "po_comparison": decision.po_comparison.model_dump(mode="json") if decision.po_comparison else None,
                },
            )
    except Exception as exc:
        db.rollback()
        failed_run = db.get(InvoiceRun, run_id)
        if failed_run is not None:
            failed_run.processing_status = "FAILED"
            failed_run.error_message = f"Processing error: {exc.__class__.__name__}"
            failed_run.completed_at = _utcnow()
            failed_run.processing_duration_ms = int((time.monotonic_ns() - start_ns) // 1_000_000)
            db.commit()
            _record_event(
                db, run_id, "PIPELINE_ERROR", "Processing error", "FAILED",
                f"Processing failed ({exc.__class__.__name__}). You can safely retry this run.",
            )
