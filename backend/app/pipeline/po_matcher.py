from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional
from uuid import UUID

from app.pipeline.normalizer import normalize_po_reference
from app.pipeline.reconciliation import PORecord, RunAmountRecord, calculate_po_balance


@dataclass(frozen=True)
class POMatchResult:
    status: str  # exact | not_found | missing_po_ref | inferred_single | ambiguous
    po: Optional[PORecord] = None
    vendor_matches_po: Optional[bool] = None
    candidates: list[PORecord] = field(default_factory=list)


def match_purchase_order(
    normalized_po_ref: Optional[str],
    matched_vendor_id: Optional[UUID],
    invoice_currency: Optional[str],
    invoice_total: Optional[Decimal],
    purchase_orders: list[PORecord],
    prior_runs: list[RunAmountRecord],
) -> POMatchResult:
    if normalized_po_ref:
        for po in purchase_orders:
            if normalize_po_reference(po.po_number) == normalized_po_ref:
                vendor_ok = (matched_vendor_id == po.vendor_id) if matched_vendor_id else None
                return POMatchResult(
                    status="exact",
                    po=po,
                    vendor_matches_po=vendor_ok,
                )
        return POMatchResult(status="not_found")

    # Missing PO reference: look for OPEN POs for the resolved vendor & currency
    if not matched_vendor_id:
        return POMatchResult(status="missing_po_ref")

    candidates: list[tuple[Decimal, PORecord]] = []
    for po in purchase_orders:
        if po.vendor_id != matched_vendor_id or po.status != "OPEN":
            continue
        if invoice_currency and po.currency != invoice_currency:
            continue
        bal = calculate_po_balance(po, prior_runs)
        if invoice_total is not None and invoice_total <= bal.remaining_balance + bal.tolerance:
            diff = abs(bal.remaining_balance - invoice_total)
            candidates.append((diff, po))
        elif invoice_total is None:
            candidates.append((Decimal("0.00"), po))

    candidates.sort(key=lambda item: item[0])
    ordered = [item[1] for item in candidates]

    if len(ordered) == 1:
        return POMatchResult(
            status="inferred_single",
            po=ordered[0],
            vendor_matches_po=True,
            candidates=ordered,
        )
    if len(ordered) > 1:
        return POMatchResult(
            status="ambiguous",
            candidates=ordered,
        )
    return POMatchResult(status="missing_po_ref")
