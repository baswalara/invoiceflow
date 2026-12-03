from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import uuid4

from app.pipeline.decision_engine import evaluate_decision
from app.pipeline.duplicate_detector import PriorRunSummary, detect_duplicates
from app.pipeline.field_extractor import PageContent, extract_canonical_invoice
from app.pipeline.field_validator import validate_invoice_fields
from app.pipeline.file_validation import validate_pdf_bytes
from app.pipeline.normalizer import (
    normalize_currency,
    normalize_invoice_number,
    normalize_po_reference,
    normalize_vendor_name,
    parse_date,
    parse_decimal,
)
from app.pipeline.ocr_engine import run_ocr_on_pages
from app.pipeline.pdf_extractor import extract_native_text
from app.pipeline.po_matcher import match_purchase_order
from app.pipeline.reconciliation import PORecord, RunAmountRecord, calculate_po_balance
from app.pipeline.vendor_matcher import VendorRecord, match_vendor


def _sample_vendors() -> list[VendorRecord]:
    return [
        VendorRecord(
            id=uuid4(),
            vendor_code="VEN-001",
            legal_name="Acme Services Pvt Ltd",
            normalized_name="acme services pvt ltd",
            aliases=["Acme Services"],
            tax_id="27AABCA1234F1Z5",
            status="APPROVED",
            allowed_currencies=["INR"],
        ),
        VendorRecord(
            id=uuid4(),
            vendor_code="VEN-004",
            legal_name="Greenline Consulting",
            normalized_name="greenline consulting",
            aliases=[],
            tax_id="07AAACG3456P1Z1",
            status="PENDING",
            allowed_currencies=["INR"],
        ),
        VendorRecord(
            id=uuid4(),
            vendor_code="VEN-005",
            legal_name="Redstone Trading",
            normalized_name="redstone trading",
            aliases=[],
            tax_id="24AAACR7890L1Z9",
            status="BLOCKED",
            allowed_currencies=["INR"],
        ),
    ]


def test_normalizers():
    assert normalize_vendor_name("  Acme Services, Pvt. Ltd. ") == "acme services pvt ltd"
    assert normalize_invoice_number(" inv / 2026 -- 1042 ") == "INV-2026-1042"
    assert normalize_po_reference("P.O. # PO-2026-001") == "PO-2026-001"
    assert parse_date("18/11/2026") == date(2026, 11, 18)
    assert parse_date("2026-11-18") == date(2026, 11, 18)
    assert normalize_currency("₹") == "INR"
    assert normalize_currency("$") is None  # ambiguous symbol
    assert parse_decimal("₹50,000.00") == Decimal("50000.00")


def test_file_validation_rejects_corrupt_and_oversized():
    bad_ext = validate_pdf_bytes(b"%PDF-1.4", "invoice.txt", "text/plain", 10_000_000, 10)
    assert not bad_ext.valid
    assert bad_ext.error_code == "INVALID_FILE"

    oversized = validate_pdf_bytes(b"%PDF-1.4" + b"0" * 100, "inv.pdf", "application/pdf", 50, 10)
    assert not oversized.valid
    assert oversized.error_code == "FILE_TOO_LARGE"

    corrupt = validate_pdf_bytes(b"%PDF-1.4\ngarbage", "inv.pdf", "application/pdf", 10_000_000, 10)
    assert not corrupt.valid
    assert corrupt.error_code == "PDF_CORRUPT"


def test_native_and_ocr_detection(tmp_path):
    from pathlib import Path
    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    happy = extract_native_text(str(fixtures / "01_happy_path_acme.pdf"))
    assert happy.total_chars > 100
    assert happy.needs_ocr_pages == []

    scanned = extract_native_text(str(fixtures / "02_scanned_northstar.pdf"))
    assert scanned.needs_ocr_pages == [1]

    with patch("app.pipeline.ocr_engine.pytesseract.image_to_data") as mock_data, \
         patch("app.pipeline.ocr_engine.pytesseract.image_to_string") as mock_str:
        mock_data.return_value = {"text": ["Northstar", "Office"], "conf": ["95", "92"]}
        mock_str.return_value = "Northstar Office Supplies\nInvoice No: NOS-8812\nGrand Total: INR 22,500.00"
        ocr_res = run_ocr_on_pages(str(fixtures / "02_scanned_northstar.pdf"), [1])
        assert ocr_res.succeeded
        assert ocr_res.pages[0].mean_confidence > 0.90


def test_vendor_matching_and_fuzzy_safety():
    vendors = _sample_vendors()
    exact = match_vendor("Acme Services", None, vendors)
    assert exact.matched and exact.exact and exact.vendor.vendor_code == "VEN-001"

    fuzzy = match_vendor("Acme Servicess Ltd", None, vendors)
    assert not fuzzy.matched
    assert fuzzy.match_type == "fuzzy_only"
    assert len(fuzzy.candidates) >= 1


def test_po_balance_and_tolerance():
    v_id = uuid4()
    po = PORecord(
        id=uuid4(),
        po_number="PO-2026-001",
        vendor_id=v_id,
        currency="INR",
        total_amount=Decimal("100000.00"),
        status="OPEN",
        po_date=date(2026, 11, 1),
        description="Test PO",
        tolerance_amount=Decimal("100.00"),
        tolerance_percent=Decimal("1.000"),
    )
    runs = [
        RunAmountRecord(uuid4(), po.id, "APPROVE", "PENDING", Decimal("60000.00")),
        RunAmountRecord(uuid4(), po.id, "REVIEW", "PENDING", Decimal("15000.00")),  # ignored until accepted
        RunAmountRecord(uuid4(), po.id, "REJECT", "PENDING", Decimal("50000.00")),  # ignored
        RunAmountRecord(uuid4(), po.id, "APPROVE", "REJECTED", Decimal("20000.00")),  # ignored
    ]
    bal = calculate_po_balance(po, runs)
    assert bal.counted_amount == Decimal("60000.00")
    assert bal.remaining_balance == Decimal("40000.00")
    assert bal.tolerance == Decimal("1000.00")


def test_decision_truth_table():
    vendors = _sample_vendors()
    acme = vendors[0]
    pending_v = vendors[1]
    blocked_v = vendors[2]

    po_open = PORecord(
        id=uuid4(), po_number="PO-2026-001", vendor_id=acme.id, currency="INR",
        total_amount=Decimal("100000.00"), status="OPEN", po_date=date(2026, 11, 1),
        description="Open PO", tolerance_amount=Decimal("100.00"), tolerance_percent=Decimal("1.000"),
    )
    po_cancelled = PORecord(
        id=uuid4(), po_number="PO-CANC", vendor_id=acme.id, currency="INR",
        total_amount=Decimal("50000.00"), status="CANCELLED", po_date=date(2026, 11, 1),
        description="Cancelled PO", tolerance_amount=Decimal("100.00"), tolerance_percent=Decimal("1.000"),
    )
    po_closed = PORecord(
        id=uuid4(), po_number="PO-CLOS", vendor_id=acme.id, currency="INR",
        total_amount=Decimal("50000.00"), status="CLOSED", po_date=date(2026, 11, 1),
        description="Closed PO", tolerance_amount=Decimal("100.00"), tolerance_percent=Decimal("1.000"),
    )

    clean_text = (
        "Acme Services Pvt Ltd\nGSTIN: 27AABCA1234F1Z5\nInvoice No: ACM-1042\n"
        "Invoice Date: 2026-11-18\nPO Number: PO-2026-001\nCurrency: INR\n"
        "Subtotal: 42372.88\nTax Amount: 7627.12\nGrand Total: 50000.00\n"
    )
    inv = extract_canonical_invoice([PageContent(1, clean_text, "native_text")])
    fv = validate_invoice_fields(inv)
    vm = match_vendor(inv.vendor_name.value, inv.vendor_tax_id.value, vendors)
    pm = match_purchase_order(inv.normalized_po_reference, vm.vendor.id, inv.normalized_currency, inv.normalized_total_amount, [po_open], [])
    dup_none = detect_duplicates(uuid4(), "abc", vm.vendor.id, inv.normalized_invoice_number, inv.normalized_invoice_date, inv.normalized_total_amount, [])
    bal = calculate_po_balance(po_open, [])

    # 1. All checks pass -> APPROVE
    res = evaluate_decision(inv, fv, vm, pm, dup_none, bal)
    assert res.recommendation == "APPROVE"

    # 2. Definite duplicate -> REJECT
    dup_def = detect_duplicates(uuid4(), "abc", vm.vendor.id, "ACM-1042", date(2026, 11, 18), Decimal("50000.00"), [
        PriorRunSummary(uuid4(), "abc", vm.vendor.id, "ACM-1042", date(2026, 11, 18), Decimal("50000.00"), "APPROVE", "PENDING")
    ])
    assert evaluate_decision(inv, fv, vm, pm, dup_def, bal).recommendation == "REJECT"

    # 3. Potential duplicate (different invoice #, same vendor/amount/date) -> REVIEW
    dup_pot = detect_duplicates(uuid4(), "xyz", vm.vendor.id, "ACM-9999", date(2026, 11, 19), Decimal("50000.00"), [
        PriorRunSummary(uuid4(), "other", vm.vendor.id, "ACM-1042", date(2026, 11, 18), Decimal("50000.00"), "APPROVE", "PENDING")
    ])
    assert dup_pot.status == "potential"
    assert evaluate_decision(inv, fv, vm, pm, dup_pot, bal).recommendation == "REVIEW"

    # 4. Blocked vendor -> REJECT; Pending vendor -> REVIEW; Unknown -> REVIEW
    vm_blocked = match_vendor(blocked_v.legal_name, None, vendors)
    assert evaluate_decision(inv, fv, vm_blocked, pm, dup_none, bal).recommendation == "REJECT"
    vm_pending = match_vendor(pending_v.legal_name, None, vendors)
    assert evaluate_decision(inv, fv, vm_pending, pm, dup_none, bal).recommendation == "REVIEW"
    vm_unknown = match_vendor("Totally Unknown Corp", None, vendors)
    assert evaluate_decision(inv, fv, vm_unknown, pm, dup_none, bal).recommendation == "REVIEW"

    # 5. Cancelled PO -> REJECT; Closed PO -> REVIEW
    pm_canc = match_purchase_order("PO-CANC", acme.id, "INR", Decimal("50000.00"), [po_cancelled], [])
    assert evaluate_decision(inv, fv, vm, pm_canc, dup_none, calculate_po_balance(po_cancelled, [])).recommendation == "REJECT"
    pm_clos = match_purchase_order("PO-CLOS", acme.id, "INR", Decimal("50000.00"), [po_closed], [])
    assert evaluate_decision(inv, fv, vm, pm_clos, dup_none, calculate_po_balance(po_closed, [])).recommendation == "REVIEW"

    # 6. Currency mismatch -> REVIEW
    inv_usd = extract_canonical_invoice([PageContent(1, clean_text.replace("INR", "USD"), "native_text")])
    assert evaluate_decision(inv_usd, validate_invoice_fields(inv_usd), vm, pm, dup_none, bal).recommendation == "REVIEW"

    # 7. Arithmetic mismatch -> REVIEW
    inv_arith = extract_canonical_invoice([PageContent(1, clean_text.replace("7627.12", "1000.00"), "native_text")])
    assert evaluate_decision(inv_arith, validate_invoice_fields(inv_arith), vm, pm, dup_none, bal).recommendation == "REVIEW"
