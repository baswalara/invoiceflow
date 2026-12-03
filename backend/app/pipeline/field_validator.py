from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.schemas.decision import DecisionCheck
from app.schemas.invoice import CanonicalInvoice, ExtractedField


@dataclass(frozen=True)
class FieldValidationResult:
    critical_fields_ok: bool
    high_confidence_ok: bool
    arithmetic_ok: bool
    checks: list[DecisionCheck]
    missing_fields: list[str]
    low_confidence_fields: list[str]


def validate_invoice_fields(
    invoice: CanonicalInvoice,
    high_threshold: float = 0.90,
) -> FieldValidationResult:
    checks: list[DecisionCheck] = []
    missing_fields: list[str] = []
    low_confidence_fields: list[str] = []

    required: list[tuple[str, str, ExtractedField, object]] = [
        ("vendor_name", "Vendor name", invoice.vendor_name, invoice.normalized_vendor_name),
        ("invoice_number", "Invoice number", invoice.invoice_number, invoice.normalized_invoice_number),
        ("invoice_date", "Invoice date", invoice.invoice_date, invoice.normalized_invoice_date),
        ("currency", "Currency", invoice.currency, invoice.normalized_currency),
        ("total_amount", "Total amount", invoice.total_amount, invoice.normalized_total_amount),
    ]

    for key, label, field, normalized_val in required:
        if field.value is None or normalized_val is None:
            missing_fields.append(key)
        elif field.confidence < high_threshold:
            low_confidence_fields.append(f"{key} ({field.confidence:.2f})")

    if invoice.normalized_total_amount is not None and invoice.normalized_total_amount <= Decimal("0.00"):
        missing_fields.append("total_amount_positive")

    critical_ok = len(missing_fields) == 0
    confidence_ok = len(low_confidence_fields) == 0

    if not critical_ok:
        checks.append(
            DecisionCheck(
                code="MISSING_CRITICAL_FIELD",
                label="Critical invoice fields present",
                status="FAIL",
                message=f"Missing or invalid required fields: {', '.join(missing_fields)}.",
                evidence={"missing_fields": missing_fields},
            )
        )
    else:
        checks.append(
            DecisionCheck(
                code="CRITICAL_FIELDS_PRESENT",
                label="Critical invoice fields present",
                status="PASS",
                message="All required header fields (vendor, invoice #, date, currency, positive total) were extracted.",
                evidence={},
            )
        )

    if not confidence_ok:
        checks.append(
            DecisionCheck(
                code="LOW_EXTRACTION_CONFIDENCE",
                label="Extraction confidence threshold",
                status="WARNING",
                message=f"Fields below {high_threshold:.2f} confidence threshold: {', '.join(low_confidence_fields)}.",
                evidence={"low_confidence_fields": low_confidence_fields, "threshold": high_threshold},
            )
        )
    elif critical_ok:
        checks.append(
            DecisionCheck(
                code="EXTRACTION_CONFIDENCE_OK",
                label="Extraction confidence threshold",
                status="PASS",
                message=f"All critical fields meet the {high_threshold:.2f} confidence threshold.",
                evidence={"threshold": high_threshold},
            )
        )

    arithmetic_ok = True
    if invoice.normalized_subtotal is not None and invoice.normalized_total_amount is not None:
        tax = invoice.normalized_tax_amount or Decimal("0.00")
        shipping = invoice.normalized_shipping_amount or Decimal("0.00")
        discount = invoice.normalized_discount_amount or Decimal("0.00")
        calculated = (invoice.normalized_subtotal + tax + shipping - discount).quantize(Decimal("0.01"))
        diff = abs(calculated - invoice.normalized_total_amount)
        if diff > Decimal("0.01"):
            arithmetic_ok = False
            checks.append(
                DecisionCheck(
                    code="ARITHMETIC_MISMATCH",
                    label="Invoice arithmetic check",
                    status="WARNING",
                    message=(
                        f"Calculated total ({calculated}) differs from extracted total "
                        f"({invoice.normalized_total_amount}) by {diff}."
                    ),
                    evidence={
                        "subtotal": str(invoice.normalized_subtotal),
                        "tax": str(tax),
                        "shipping": str(shipping),
                        "discount": str(discount),
                        "calculated_total": str(calculated),
                        "extracted_total": str(invoice.normalized_total_amount),
                    },
                )
            )
        else:
            checks.append(
                DecisionCheck(
                    code="ARITHMETIC_MATCH",
                    label="Invoice arithmetic check",
                    status="PASS",
                    message=f"Subtotal + tax + shipping - discount equals {calculated}.",
                    evidence={"calculated_total": str(calculated)},
                )
            )
    else:
        checks.append(
            DecisionCheck(
                code="ARITHMETIC_NOT_CHECKED",
                label="Invoice arithmetic check",
                status="NOT_CHECKED",
                message="Subtotal or total not available; arithmetic cross-check skipped.",
                evidence={},
            )
        )

    return FieldValidationResult(
        critical_fields_ok=critical_ok,
        high_confidence_ok=confidence_ok,
        arithmetic_ok=arithmetic_ok,
        checks=checks,
        missing_fields=missing_fields,
        low_confidence_fields=low_confidence_fields,
    )
