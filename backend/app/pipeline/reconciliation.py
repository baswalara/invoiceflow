from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from app.pipeline.normalizer import normalize_po_reference


@dataclass(frozen=True)
class PORecord:
    id: UUID
    po_number: str
    vendor_id: UUID
    currency: str
    total_amount: Decimal
    status: str  # OPEN | CLOSED | CANCELLED
    po_date: date
    description: str
    tolerance_amount: Decimal
    tolerance_percent: Decimal


@dataclass(frozen=True)
class RunAmountRecord:
    run_id: UUID
    matched_po_id: Optional[UUID]
    recommendation: Optional[str]
    human_disposition: str
    total_amount: Optional[Decimal]


@dataclass(frozen=True)
class POBalance:
    po_total: Decimal
    counted_amount: Decimal
    remaining_balance: Decimal
    tolerance: Decimal


def calculate_po_balance(po: PORecord, runs: list[RunAmountRecord]) -> POBalance:
    """Shared cumulative PO balance policy used across dashboard, POs, and reconciliation.

    Counted amounts include:
    - Human-accepted runs (`human_disposition == 'ACCEPTED'`), OR
    - System `APPROVE` recommendations still pending human review (`recommendation == 'APPROVE'` and `human_disposition == 'PENDING'`).
    Excluded:
    - `REJECT` recommendations
    - `REVIEW` recommendations unless human-accepted
    - `human_disposition == 'REJECTED'`
    """
    counted = Decimal("0.00")
    for r in runs:
        if r.matched_po_id != po.id or r.total_amount is None:
            continue
        if r.human_disposition == "ACCEPTED":
            counted += r.total_amount
        elif r.recommendation == "APPROVE" and r.human_disposition == "PENDING":
            counted += r.total_amount

    counted = counted.quantize(Decimal("0.01"))
    remaining = (po.total_amount - counted).quantize(Decimal("0.01"))
    pct_tol = (po.total_amount * po.tolerance_percent / Decimal("100")).quantize(Decimal("0.01"))
    tolerance = max(po.tolerance_amount, pct_tol).quantize(Decimal("0.01"))
    return POBalance(
        po_total=po.total_amount.quantize(Decimal("0.01")),
        counted_amount=counted,
        remaining_balance=remaining,
        tolerance=tolerance,
    )
