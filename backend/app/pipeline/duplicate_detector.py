from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID


@dataclass(frozen=True)
class PriorRunSummary:
    run_id: UUID
    file_sha256: str
    matched_vendor_id: Optional[UUID]
    normalized_invoice_number: Optional[str]
    invoice_date: Optional[date]
    total_amount: Optional[Decimal]
    recommendation: Optional[str]
    human_disposition: str


@dataclass(frozen=True)
class DuplicateCheckResult:
    status: str  # none | definite | potential
    reason: Optional[str] = None
    matching_run_id: Optional[UUID] = None
    matching_invoice_number: Optional[str] = None


def detect_duplicates(
    current_run_id: UUID,
    file_sha256: str,
    matched_vendor_id: Optional[UUID],
    normalized_invoice_number: Optional[str],
    invoice_date: Optional[date],
    total_amount: Optional[Decimal],
    prior_runs: list[PriorRunSummary],
    date_window_days: int = 2,
) -> DuplicateCheckResult:
    # 1. Exact SHA-256 hash match
    for prior in prior_runs:
        if prior.run_id == current_run_id:
            continue
        if prior.file_sha256 == file_sha256:
            return DuplicateCheckResult(
                status="definite",
                reason="Exact PDF file SHA-256 hash was already processed in an earlier run.",
                matching_run_id=prior.run_id,
                matching_invoice_number=prior.normalized_invoice_number,
            )

    # 2. Same resolved vendor + same normalized invoice number
    if matched_vendor_id and normalized_invoice_number:
        for prior in prior_runs:
            if prior.run_id == current_run_id:
                continue
            if (
                prior.matched_vendor_id == matched_vendor_id
                and prior.normalized_invoice_number == normalized_invoice_number
                and (prior.recommendation is not None or prior.human_disposition == "ACCEPTED")
            ):
                return DuplicateCheckResult(
                    status="definite",
                    reason=(
                        f"Invoice number {normalized_invoice_number} for this vendor was already "
                        f"processed in run {prior.run_id}."
                    ),
                    matching_run_id=prior.run_id,
                    matching_invoice_number=prior.normalized_invoice_number,
                )

    # 3. Potential duplicate: same vendor + same total + close invoice date
    if matched_vendor_id and total_amount is not None and invoice_date is not None:
        for prior in prior_runs:
            if prior.run_id == current_run_id:
                continue
            if (
                prior.matched_vendor_id == matched_vendor_id
                and prior.total_amount == total_amount
                and prior.invoice_date is not None
                and abs((invoice_date - prior.invoice_date).days) <= date_window_days
            ):
                return DuplicateCheckResult(
                    status="potential",
                    reason=(
                        f"Same vendor and total ({total_amount}) within {date_window_days} days "
                        f"of run {prior.run_id} ({prior.normalized_invoice_number or 'unknown invoice #'})."
                    ),
                    matching_run_id=prior.run_id,
                    matching_invoice_number=prior.normalized_invoice_number,
                )

    return DuplicateCheckResult(status="none")
