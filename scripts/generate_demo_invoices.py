#!/usr/bin/env python3
"""Generate synthetic demo and test fixture PDFs for InvoiceFlow."""
from __future__ import annotations

import io
from pathlib import Path

import fitz
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _draw_invoice_pdf(
    output_path: Path,
    *,
    vendor_name: str,
    tax_id: str | None,
    invoice_number: str | None,
    invoice_date: str | None,
    po_reference: str | None,
    currency: str,
    subtotal: str | None,
    tax_amount: str | None,
    total_amount: str | None,
    line_items: list[tuple[str, str, str, str]],
    note: str | None = None,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=A4)
    _, height = A4

    y = height - 55
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, y, vendor_name)
    y -= 20
    c.setFont("Helvetica", 10)
    if tax_id:
        c.drawString(50, y, f"GSTIN: {tax_id}")
        y -= 15
    c.drawString(50, y, "TAX INVOICE")
    y -= 25

    c.setFont("Helvetica", 11)
    if invoice_number:
        c.drawString(50, y, f"Invoice No: {invoice_number}")
        y -= 18
    if invoice_date:
        c.drawString(50, y, f"Invoice Date: {invoice_date}")
        y -= 18
    if po_reference:
        c.drawString(50, y, f"PO Number: {po_reference}")
        y -= 18
    c.drawString(50, y, f"Currency: {currency}")
    y -= 28

    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "Description                     Qty    Unit Price     Line Total")
    y -= 16
    c.setFont("Helvetica", 10)
    for desc, qty, unit_p, line_t in line_items:
        c.drawString(50, y, f"{desc:<30} {qty:>4}    {unit_p:>10}    {line_t:>10}")
        y -= 16

    y -= 16
    c.setFont("Helvetica", 11)
    if subtotal is not None:
        c.drawString(50, y, f"Subtotal: {currency} {subtotal}")
        y -= 18
    if tax_amount is not None:
        c.drawString(50, y, f"Tax Amount: {currency} {tax_amount}")
        y -= 18
    if total_amount is not None:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, f"Grand Total: {currency} {total_amount}")
        y -= 22

    if note:
        c.setFont("Helvetica", 9)
        c.drawString(50, y, note)

    c.showPage()
    c.save()


def _rasterize_pdf_to_scanned(source_pdf: Path, dest_pdf: Path, dpi: int = 160) -> None:
    doc = fitz.open(str(source_pdf))
    out = fitz.open()
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi)
            img_bytes = pix.tobytes("png")
            rect = page.rect
            new_page = out.new_page(width=rect.width, height=rect.height)
            new_page.insert_image(rect, stream=img_bytes)
        out.save(str(dest_pdf))
    finally:
        doc.close()
        out.close()


def generate_all(target_dirs: list[Path]) -> None:
    for out_dir in target_dirs:
        out_dir.mkdir(parents=True, exist_ok=True)

        # 1. Happy path native PDF
        _draw_invoice_pdf(
            out_dir / "01_happy_path_acme.pdf",
            vendor_name="Acme Services Pvt Ltd",
            tax_id="27AABCA1234F1Z5",
            invoice_number="ACM-1042",
            invoice_date="2026-11-18",
            po_reference="PO-2026-001",
            currency="INR",
            subtotal="42,372.88",
            tax_amount="7,627.12",
            total_amount="50,000.00",
            line_items=[("Cloud Implementation Phase 1", "1", "42,372.88", "42,372.88")],
        )

        # 2. Scanned PDF requiring OCR (Northstar Office Supplies)
        tmp_native = out_dir / "_tmp_northstar_native.pdf"
        _draw_invoice_pdf(
            tmp_native,
            vendor_name="Northstar Office Supplies",
            tax_id="29AAACN5678K1Z2",
            invoice_number="NOS-8812",
            invoice_date="2026-11-20",
            po_reference="PO-2026-002",
            currency="INR",
            subtotal="20,000.00",
            tax_amount="2,500.00",
            total_amount="22,500.00",
            line_items=[("Ergonomic Desk Kits", "5", "4,000.00", "20,000.00")],
        )
        _rasterize_pdf_to_scanned(tmp_native, out_dir / "02_scanned_northstar.pdf")
        tmp_native.unlink(missing_ok=True)

        # 3. Duplicate invoice (different PDF bytes/timestamp, same vendor + ACM-1042)
        _draw_invoice_pdf(
            out_dir / "03_duplicate_acme.pdf",
            vendor_name="Acme Services Pvt Ltd",
            tax_id="27AABCA1234F1Z5",
            invoice_number="ACM-1042",
            invoice_date="2026-11-18",
            po_reference="PO-2026-001",
            currency="INR",
            subtotal="42,372.88",
            tax_amount="7,627.12",
            total_amount="50,000.00",
            line_items=[("Cloud Implementation Phase 1", "1", "42,372.88", "42,372.88")],
            note="Re-exported copy",
        )

        # 4a. Split PO invoice (fits remaining 50,000 on PO-2026-001)
        _draw_invoice_pdf(
            out_dir / "04a_split_po_part1.pdf",
            vendor_name="Acme Services Pvt Ltd",
            tax_id="27AABCA1234F1Z5",
            invoice_number="ACM-2001",
            invoice_date="2026-11-22",
            po_reference="PO-2026-001",
            currency="INR",
            subtotal="33,898.31",
            tax_amount="6,101.69",
            total_amount="40,000.00",
            line_items=[("Cloud Implementation Phase 2", "1", "33,898.31", "33,898.31")],
        )

        # 4b. Split PO over-balance invoice (remaining 10,000 -> 20,000 exceeds balance + tolerance)
        _draw_invoice_pdf(
            out_dir / "04b_split_po_over_balance.pdf",
            vendor_name="Acme Services Pvt Ltd",
            tax_id="27AABCA1234F1Z5",
            invoice_number="ACM-2002",
            invoice_date="2026-11-25",
            po_reference="PO-2026-001",
            currency="INR",
            subtotal="16,949.15",
            tax_amount="3,050.85",
            total_amount="20,000.00",
            line_items=[("Additional Support Hours", "1", "16,949.15", "16,949.15")],
        )

        # 5. Missing PO reference (BluePeak Technologies -> REVIEW)
        _draw_invoice_pdf(
            out_dir / "05_missing_po_bluepeak.pdf",
            vendor_name="BluePeak Technologies",
            tax_id="27AABCB9012M1Z8",
            invoice_number="BPT-5501",
            invoice_date="2026-11-21",
            po_reference=None,
            currency="INR",
            subtotal="29,661.02",
            tax_amount="5,338.98",
            total_amount="35,000.00",
            line_items=[("Security Audit Milestone", "1", "29,661.02", "29,661.02")],
        )

        # 6. Blocked vendor (Redstone Trading -> REJECT)
        _draw_invoice_pdf(
            out_dir / "06_blocked_redstone.pdf",
            vendor_name="Redstone Trading",
            tax_id="24AAACR7890L1Z9",
            invoice_number="RST-9001",
            invoice_date="2026-11-19",
            po_reference="PO-2026-006",
            currency="INR",
            subtotal="10,000.00",
            tax_amount="0.00",
            total_amount="10,000.00",
            line_items=[("Hardware Delivery", "1", "10,000.00", "10,000.00")],
        )


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    targets = [root / "scripts" / "demo_invoices", root / "backend" / "tests" / "fixtures"]
    generate_all(targets)
    print("Generated synthetic demo and test fixture PDFs.")
