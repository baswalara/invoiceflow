from __future__ import annotations

from decimal import Decimal
from typing import Optional

from app.pipeline.duplicate_detector import DuplicateCheckResult
from app.pipeline.field_validator import FieldValidationResult
from app.pipeline.po_matcher import POMatchResult
from app.pipeline.reconciliation import POBalance
from app.pipeline.vendor_matcher import VendorMatchResult
from app.schemas.decision import (
    DecisionCheck,
    DecisionOutput,
    POComparison,
    RecommendationType,
)
from app.schemas.invoice import CanonicalInvoice


def evaluate_decision(
    invoice: CanonicalInvoice,
    field_validation: FieldValidationResult,
    vendor_match: VendorMatchResult,
    po_match: POMatchResult,
    duplicate_result: DuplicateCheckResult,
    po_balance: Optional[POBalance],
) -> DecisionOutput:
    """Pure deterministic decision engine following Section 9.2 priority rules."""
    checks: list[DecisionCheck] = []
    reason_codes: list[str] = []
    has_reject = False
    has_review = False

    # Priority 2: Definite duplicate -> REJECT
    if duplicate_result.status == "definite":
        has_reject = True
        reason_codes.append("DUPLICATE_INVOICE")
        checks.append(
            DecisionCheck(
                code="DUPLICATE_INVOICE",
                label="Duplicate invoice check",
                status="FAIL",
                message=duplicate_result.reason or "Definite duplicate invoice detected.",
                evidence={
                    "matching_run_id": str(duplicate_result.matching_run_id) if duplicate_result.matching_run_id else None,
                    "matching_invoice_number": duplicate_result.matching_invoice_number,
                },
            )
        )
    elif duplicate_result.status == "potential":
        has_review = True
        reason_codes.append("POSSIBLE_DUPLICATE")
        checks.append(
            DecisionCheck(
                code="POSSIBLE_DUPLICATE",
                label="Duplicate invoice check",
                status="WARNING",
                message=duplicate_result.reason or "Potential duplicate invoice detected.",
                evidence={
                    "matching_run_id": str(duplicate_result.matching_run_id) if duplicate_result.matching_run_id else None,
                },
            )
        )
    else:
        reason_codes.append("NO_DUPLICATE")
        checks.append(
            DecisionCheck(
                code="NO_DUPLICATE",
                label="Duplicate invoice check",
                status="PASS",
                message="No exact or likely duplicate found in prior runs.",
                evidence={},
            )
        )

    # Priority 3, 5, 6: Vendor identity & status
    if vendor_match.matched and vendor_match.vendor is not None:
        v = vendor_match.vendor
        if v.status == "BLOCKED":
            has_reject = True
            reason_codes.append("VENDOR_BLOCKED")
            checks.append(
                DecisionCheck(
                    code="VENDOR_BLOCKED",
                    label="Vendor status",
                    status="FAIL",
                    message=f"{v.legal_name} ({v.vendor_code}) is BLOCKED in the vendor master.",
                    evidence={"vendor_code": v.vendor_code, "vendor_status": v.status, "match_type": vendor_match.match_type},
                )
            )
        elif v.status == "PENDING":
            has_review = True
            reason_codes.append("VENDOR_PENDING")
            checks.append(
                DecisionCheck(
                    code="VENDOR_PENDING",
                    label="Vendor status",
                    status="WARNING",
                    message=f"{v.legal_name} ({v.vendor_code}) is PENDING approval.",
                    evidence={"vendor_code": v.vendor_code, "vendor_status": v.status, "match_type": vendor_match.match_type},
                )
            )
        else:
            reason_codes.append("VENDOR_APPROVED")
            checks.append(
                DecisionCheck(
                    code="VENDOR_APPROVED",
                    label="Vendor is approved",
                    status="PASS",
                    message=f"{v.legal_name} ({v.vendor_code}) matched via {vendor_match.match_type} and is APPROVED.",
                    evidence={"vendor_code": v.vendor_code, "vendor_status": v.status, "match_type": vendor_match.match_type},
                )
            )
    elif vendor_match.match_type == "fuzzy_only":
        has_review = True
        reason_codes.append("VENDOR_FUZZY_MATCH_ONLY")
        checks.append(
            DecisionCheck(
                code="VENDOR_FUZZY_MATCH_ONLY",
                label="Vendor identity",
                status="WARNING",
                message="Only fuzzy vendor name candidates found; human confirmation required.",
                evidence={
                    "candidates": [
                        {"vendor_code": c.vendor.vendor_code, "legal_name": c.vendor.legal_name, "score": c.score}
                        for c in vendor_match.candidates
                    ]
                },
            )
        )
    else:
        has_review = True
        reason_codes.append("VENDOR_UNKNOWN")
        checks.append(
            DecisionCheck(
                code="VENDOR_UNKNOWN",
                label="Vendor identity",
                status="FAIL",
                message="Vendor could not be matched to the vendor master.",
                evidence={"extracted_vendor": invoice.vendor_name.value},
            )
        )

    # Priority 4 & 11: Critical fields, confidence, and arithmetic
    checks.extend(field_validation.checks)
    if not field_validation.critical_fields_ok:
        has_review = True
        reason_codes.append("MISSING_CRITICAL_FIELD")
    if not field_validation.high_confidence_ok:
        has_review = True
        reason_codes.append("LOW_EXTRACTION_CONFIDENCE")
    if not field_validation.arithmetic_ok:
        has_review = True
        reason_codes.append("ARITHMETIC_MISMATCH")

    # Priority 7, 8, 9, 10, 13: PO matching, vendor agreement, status, currency, balance
    po_comp: Optional[POComparison] = None
    matched_po = po_match.po

    if po_match.status == "exact" and matched_po is not None:
        reason_codes.append("PO_MATCHED")
        checks.append(
            DecisionCheck(
                code="PO_MATCHED",
                label="Purchase order matched",
                status="PASS",
                message=f"Matched explicit PO reference {matched_po.po_number}.",
                evidence={"po_number": matched_po.po_number},
            )
        )
        if po_match.vendor_matches_po is False:
            has_review = True
            reason_codes.append("PO_VENDOR_MISMATCH")
            checks.append(
                DecisionCheck(
                    code="PO_VENDOR_MISMATCH",
                    label="PO vendor agreement",
                    status="FAIL",
                    message=f"Invoice vendor does not match {matched_po.po_number} owner.",
                    evidence={"po_number": matched_po.po_number},
                )
            )
        if matched_po.status == "CANCELLED":
            has_reject = True
            reason_codes.append("PO_CANCELLED")
            checks.append(
                DecisionCheck(
                    code="PO_CANCELLED",
                    label="PO status",
                    status="FAIL",
                    message=f"{matched_po.po_number} is CANCELLED.",
                    evidence={"po_status": matched_po.status},
                )
            )
        elif matched_po.status == "CLOSED":
            has_review = True
            reason_codes.append("PO_CLOSED")
            checks.append(
                DecisionCheck(
                    code="PO_CLOSED",
                    label="PO status",
                    status="WARNING",
                    message=f"{matched_po.po_number} is CLOSED; requires reviewer confirmation.",
                    evidence={"po_status": matched_po.status},
                )
            )
        if invoice.normalized_currency and matched_po.currency != invoice.normalized_currency:
            has_review = True
            reason_codes.append("CURRENCY_MISMATCH")
            checks.append(
                DecisionCheck(
                    code="CURRENCY_MISMATCH",
                    label="Currency agreement",
                    status="FAIL",
                    message=f"Invoice currency {invoice.normalized_currency} differs from PO currency {matched_po.currency}.",
                    evidence={"invoice_currency": invoice.normalized_currency, "po_currency": matched_po.currency},
                )
            )
        if po_balance is not None and invoice.normalized_total_amount is not None:
            inv_total = invoice.normalized_total_amount
            allowed_limit = (po_balance.remaining_balance + po_balance.tolerance).quantize(Decimal("0.01"))
            within = inv_total <= allowed_limit
            overage = max(Decimal("0.00"), inv_total - po_balance.remaining_balance).quantize(Decimal("0.01"))
            remaining_after = (po_balance.remaining_balance - inv_total).quantize(Decimal("0.01"))
            po_comp = POComparison(
                po_id=matched_po.id,
                po_number=matched_po.po_number,
                po_status=matched_po.status,
                currency=matched_po.currency,
                po_total=po_balance.po_total,
                previously_counted=po_balance.counted_amount,
                remaining_before=po_balance.remaining_balance,
                invoice_total=inv_total,
                tolerance=po_balance.tolerance,
                remaining_after=remaining_after,
            )
            if within:
                reason_codes.append("AMOUNT_WITHIN_BALANCE")
                msg = (
                    f"Invoice {inv_total} {matched_po.currency} fits remaining balance "
                    f"{po_balance.remaining_balance} (tolerance {po_balance.tolerance})."
                )
                if overage > Decimal("0.00"):
                    msg = (
                        f"Invoice {inv_total} exceeds remaining {po_balance.remaining_balance} by {overage}, "
                        f"which is within configured tolerance ({po_balance.tolerance})."
                    )
                checks.append(
                    DecisionCheck(
                        code="AMOUNT_WITHIN_BALANCE",
                        label="PO balance & tolerance",
                        status="PASS",
                        message=msg,
                        evidence={
                            "po_total": str(po_balance.po_total),
                            "previously_counted": str(po_balance.counted_amount),
                            "remaining_before": str(po_balance.remaining_balance),
                            "invoice_total": str(inv_total),
                            "tolerance": str(po_balance.tolerance),
                        },
                    )
                )
            else:
                has_review = True
                reason_codes.append("PO_BALANCE_EXCEEDED")
                checks.append(
                    DecisionCheck(
                        code="PO_BALANCE_EXCEEDED",
                        label="PO balance & tolerance",
                        status="FAIL",
                        message=(
                            f"Invoice {inv_total} {matched_po.currency} exceeds remaining balance "
                            f"{po_balance.remaining_balance} + tolerance {po_balance.tolerance} "
                            f"(max {allowed_limit})."
                        ),
                        evidence={
                            "po_total": str(po_balance.po_total),
                            "previously_counted": str(po_balance.counted_amount),
                            "remaining_before": str(po_balance.remaining_balance),
                            "invoice_total": str(inv_total),
                            "tolerance": str(po_balance.tolerance),
                            "allowed_limit": str(allowed_limit),
                        },
                    )
                )
    elif po_match.status == "inferred_single" and matched_po is not None:
        has_review = True
        reason_codes.append("PO_INFERRED_SINGLE")
        checks.append(
            DecisionCheck(
                code="PO_INFERRED_SINGLE",
                label="Purchase order matching",
                status="WARNING",
                message=(
                    f"No PO reference on invoice. Single open candidate {matched_po.po_number} "
                    f"found for this vendor; human confirmation required."
                ),
                evidence={"candidate_po": matched_po.po_number},
            )
        )
    elif po_match.status == "ambiguous":
        has_review = True
        reason_codes.append("PO_AMBIGUOUS")
        checks.append(
            DecisionCheck(
                code="PO_AMBIGUOUS",
                label="Purchase order matching",
                status="WARNING",
                message="No PO reference on invoice and multiple open POs match this vendor. Human selection required.",
                evidence={"candidates": [c.po_number for c in po_match.candidates]},
            )
        )
    elif po_match.status == "not_found":
        has_review = True
        reason_codes.append("PO_NOT_FOUND")
        checks.append(
            DecisionCheck(
                code="PO_NOT_FOUND",
                label="Purchase order matching",
                status="FAIL",
                message=f"Referenced PO '{invoice.po_reference.value}' was not found in purchase orders.",
                evidence={"po_reference": invoice.po_reference.value},
            )
        )
    else:
        has_review = True
        reason_codes.append("PO_MISSING")
        checks.append(
            DecisionCheck(
                code="PO_MISSING",
                label="Purchase order matching",
                status="WARNING",
                message="Invoice does not include a PO reference and no open candidate PO was matched.",
                evidence={},
            )
        )

    recommendation: RecommendationType
    if has_reject:
        recommendation = "REJECT"
    elif has_review:
        recommendation = "REVIEW"
    else:
        recommendation = "APPROVE"

    summary = _build_summary(recommendation, invoice, vendor_match, po_match, reason_codes)
    extraction_confidence = {
        "vendor_name": invoice.vendor_name.confidence,
        "invoice_number": invoice.invoice_number.confidence,
        "invoice_date": invoice.invoice_date.confidence,
        "currency": invoice.currency.confidence,
        "total_amount": invoice.total_amount.confidence,
    }

    return DecisionOutput(
        recommendation=recommendation,
        summary=summary,
        reason_codes=list(dict.fromkeys(reason_codes)),
        checks=checks,
        matched_vendor_id=vendor_match.vendor.id if vendor_match.vendor else None,
        matched_po_id=matched_po.id if matched_po else None,
        po_comparison=po_comp,
        extraction_confidence=extraction_confidence,
        human_disposition="PENDING",
    )


def _build_summary(
    recommendation: RecommendationType,
    invoice: CanonicalInvoice,
    vendor_match: VendorMatchResult,
    po_match: POMatchResult,
    reason_codes: list[str],
) -> str:
    inv_label = invoice.invoice_number.value or "Uploaded invoice"
    vendor_label = vendor_match.vendor.legal_name if vendor_match.vendor else (invoice.vendor_name.value or "unknown vendor")
    po_label = po_match.po.po_number if po_match.po else "no matched PO"

    if recommendation == "APPROVE":
        return (
            f"Invoice {inv_label} from {vendor_label} matches {po_label}, passed duplicate and "
            f"validation checks, and fits within the remaining PO balance and tolerance."
        )
    if recommendation == "REJECT":
        if "DUPLICATE_INVOICE" in reason_codes:
            return f"Invoice {inv_label} is rejected because a definite duplicate already exists in the system."
        if "VENDOR_BLOCKED" in reason_codes:
            return f"Invoice {inv_label} is rejected because {vendor_label} is marked BLOCKED in the vendor master."
        if "PO_CANCELLED" in reason_codes:
            return f"Invoice {inv_label} is rejected because {po_label} is CANCELLED."
        return f"Invoice {inv_label} is rejected due to hard-stop policy checks ({', '.join(reason_codes)})."
    return (
        f"Invoice {inv_label} from {vendor_label} requires human review "
        f"({', '.join(c for c in reason_codes if c not in ('NO_DUPLICATE', 'VENDOR_APPROVED', 'PO_MATCHED'))})."
    )
