from __future__ import annotations

from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import InvoiceRun, PurchaseOrder, Vendor
from app.pipeline.normalizer import parse_decimal
from app.pipeline.reconciliation import PORecord, RunAmountRecord, calculate_po_balance
from app.schemas.run import PurchaseOrderSummary, VendorSummary


def mask_tax_id(tax_id: Optional[str]) -> Optional[str]:
    if not tax_id:
        return None
    if len(tax_id) <= 4:
        return "****"
    return f"{'*' * (len(tax_id) - 4)}{tax_id[-4:]}"


def to_vendor_summary(v: Vendor) -> VendorSummary:
    return VendorSummary(
        id=v.id,
        vendor_code=v.vendor_code,
        legal_name=v.legal_name,
        aliases=list(v.aliases or []),
        tax_id_masked=mask_tax_id(v.tax_id),
        status=v.status,
        allowed_currencies=list(v.allowed_currencies or []),
    )


def list_vendors(db: Session) -> list[VendorSummary]:
    rows = db.execute(select(Vendor).order_by(Vendor.vendor_code.asc())).scalars().all()
    return [to_vendor_summary(v) for v in rows]


def get_vendor(db: Session, vendor_id: UUID) -> Optional[VendorSummary]:
    v = db.get(Vendor, vendor_id)
    return to_vendor_summary(v) if v else None


def _all_counted_runs(db: Session) -> list[RunAmountRecord]:
    rows = (
        db.execute(
            select(InvoiceRun).where(InvoiceRun.processing_status == "COMPLETED")
        )
        .scalars()
        .all()
    )
    out: list[RunAmountRecord] = []
    for r in rows:
        ext = r.extracted_data or {}
        tot_raw = ext.get("normalized_total_amount")
        tot_dec = parse_decimal(str(tot_raw)) if tot_raw is not None else None
        out.append(
            RunAmountRecord(
                run_id=r.id,
                matched_po_id=r.matched_po_id,
                recommendation=r.recommendation,
                human_disposition=r.human_disposition,
                total_amount=tot_dec,
            )
        )
    return out


def to_po_summary(po: PurchaseOrder, vendor: Optional[Vendor], runs: list[RunAmountRecord]) -> PurchaseOrderSummary:
    po_rec = PORecord(
        id=po.id,
        po_number=po.po_number,
        vendor_id=po.vendor_id,
        currency=po.currency,
        total_amount=Decimal(po.total_amount),
        status=po.status,
        po_date=po.po_date,
        description=po.description,
        tolerance_amount=Decimal(po.tolerance_amount),
        tolerance_percent=Decimal(po.tolerance_percent),
    )
    bal = calculate_po_balance(po_rec, runs)
    return PurchaseOrderSummary(
        id=po.id,
        po_number=po.po_number,
        vendor_id=po.vendor_id,
        vendor_code=vendor.vendor_code if vendor else None,
        vendor_name=vendor.legal_name if vendor else None,
        currency=po.currency,
        total_amount=bal.po_total,
        counted_billed_amount=bal.counted_amount,
        remaining_balance=bal.remaining_balance,
        status=po.status,
        po_date=po.po_date,
        description=po.description,
        tolerance_amount=Decimal(po.tolerance_amount),
        tolerance_percent=Decimal(po.tolerance_percent),
    )


def list_purchase_orders(db: Session) -> list[PurchaseOrderSummary]:
    pos = db.execute(select(PurchaseOrder).order_by(PurchaseOrder.po_number.asc())).scalars().all()
    vendors = {v.id: v for v in db.execute(select(Vendor)).scalars().all()}
    runs = _all_counted_runs(db)
    return [to_po_summary(p, vendors.get(p.vendor_id), runs) for p in pos]


def get_purchase_order(db: Session, po_id: UUID) -> Optional[PurchaseOrderSummary]:
    po = db.get(PurchaseOrder, po_id)
    if po is None:
        return None
    vendor = db.get(Vendor, po.vendor_id)
    runs = _all_counted_runs(db)
    return to_po_summary(po, vendor, runs)
