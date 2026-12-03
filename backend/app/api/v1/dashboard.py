from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.models import InvoiceRun, PurchaseOrder, Vendor
from app.db.session import get_db
from app.pipeline.normalizer import parse_decimal
from app.schemas.run import RunListItem

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(
    _actor: str = Depends(require_auth),
    db: Session = Depends(get_db),
):
    runs = db.execute(select(InvoiceRun).order_by(InvoiceRun.created_at.desc())).scalars().all()
    vendors = {v.id: v for v in db.execute(select(Vendor)).scalars().all()}
    pos = {p.id: p for p in db.execute(select(PurchaseOrder)).scalars().all()}

    total_runs = len(runs)
    completed_runs = sum(1 for r in runs if r.processing_status == "COMPLETED")
    failed_runs = sum(1 for r in runs if r.processing_status in ("FAILED", "INTERRUPTED"))

    rec_counts = {"APPROVE": 0, "REVIEW": 0, "REJECT": 0}
    totals_by_currency: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

    recent: list[RunListItem] = []
    for idx, r in enumerate(runs):
        if r.recommendation in rec_counts:
            rec_counts[r.recommendation] += 1

        ext = r.extracted_data or {}
        currency = ext.get("normalized_currency") or (ext.get("currency") or {}).get("value")
        tot_raw = ext.get("normalized_total_amount") or (ext.get("total_amount") or {}).get("value")
        tot_dec = parse_decimal(str(tot_raw)) if tot_raw is not None else None
        if r.processing_status == "COMPLETED" and currency and tot_dec is not None:
            totals_by_currency[currency] += tot_dec

        if idx < 8:
            v = vendors.get(r.matched_vendor_id) if r.matched_vendor_id else None
            p = pos.get(r.matched_po_id) if r.matched_po_id else None
            recent.append(
                RunListItem(
                    id=r.id,
                    original_filename=r.original_filename,
                    vendor_name=v.legal_name if v else (ext.get("vendor_name") or {}).get("value"),
                    invoice_number=(ext.get("invoice_number") or {}).get("value"),
                    invoice_date=str(ext.get("normalized_invoice_date") or (ext.get("invoice_date") or {}).get("value") or "") or None,
                    currency=currency,
                    total_amount=str(tot_dec) if tot_dec is not None else None,
                    matched_po_number=p.po_number if p else None,
                    recommendation=r.recommendation,
                    human_disposition=r.human_disposition,
                    processing_status=r.processing_status,
                    created_at=r.created_at,
                )
            )

    return {
        "total_runs": total_runs,
        "completed_runs": completed_runs,
        "failed_runs": failed_runs,
        "recommendations": rec_counts,
        "totals_by_currency": {cur: str(val.quantize(Decimal("0.01"))) for cur, val in totals_by_currency.items()},
        "recent_runs": recent,
    }
