#!/usr/bin/env python3
"""Idempotent seed script for InvoiceFlow demo vendors and purchase orders."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.models import PurchaseOrder, Vendor  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.pipeline.normalizer import normalize_vendor_name  # noqa: E402

DEMO_VENDORS = [
    {
        "vendor_code": "VEN-001",
        "legal_name": "Acme Services Pvt Ltd",
        "aliases": ["Acme Services", "Acme Services India"],
        "tax_id": "27AABCA1234F1Z5",
        "status": "APPROVED",
        "allowed_currencies": ["INR"],
    },
    {
        "vendor_code": "VEN-002",
        "legal_name": "Northstar Office Supplies",
        "aliases": ["Northstar Supplies", "Northstar Office"],
        "tax_id": "29AAACN5678K1Z2",
        "status": "APPROVED",
        "allowed_currencies": ["INR"],
    },
    {
        "vendor_code": "VEN-003",
        "legal_name": "BluePeak Technologies",
        "aliases": ["BluePeak Tech", "BluePeak Pvt Ltd"],
        "tax_id": "27AABCB9012M1Z8",
        "status": "APPROVED",
        "allowed_currencies": ["INR"],
    },
    {
        "vendor_code": "VEN-004",
        "legal_name": "Greenline Consulting",
        "aliases": ["Greenline Advisory"],
        "tax_id": "07AAACG3456P1Z1",
        "status": "PENDING",
        "allowed_currencies": ["INR"],
    },
    {
        "vendor_code": "VEN-005",
        "legal_name": "Redstone Trading",
        "aliases": ["Redstone Enterprises"],
        "tax_id": "24AAACR7890L1Z9",
        "status": "BLOCKED",
        "allowed_currencies": ["INR"],
    },
]

DEMO_POS = [
    {
        "po_number": "PO-2026-001",
        "vendor_code": "VEN-001",
        "currency": "INR",
        "total_amount": Decimal("100000.00"),
        "status": "OPEN",
        "po_date": date(2026, 11, 1),
        "description": "Annual cloud implementation & support retainer",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
    {
        "po_number": "PO-2026-002",
        "vendor_code": "VEN-002",
        "currency": "INR",
        "total_amount": Decimal("45000.00"),
        "status": "OPEN",
        "po_date": date(2026, 11, 5),
        "description": "Q4 office stationery & ergonomic supplies",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
    {
        "po_number": "PO-2026-003",
        "vendor_code": "VEN-003",
        "currency": "INR",
        "total_amount": Decimal("80000.00"),
        "status": "OPEN",
        "po_date": date(2026, 11, 10),
        "description": "Security audit & API integration package",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
    {
        "po_number": "PO-2026-004",
        "vendor_code": "VEN-004",
        "currency": "INR",
        "total_amount": Decimal("60000.00"),
        "status": "OPEN",
        "po_date": date(2026, 11, 12),
        "description": "Finance process consulting engagement",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
    {
        "po_number": "PO-2026-005",
        "vendor_code": "VEN-001",
        "currency": "INR",
        "total_amount": Decimal("25000.00"),
        "status": "CLOSED",
        "po_date": date(2026, 9, 15),
        "description": "Completed Q3 onboarding workshop",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
    {
        "po_number": "PO-2026-006",
        "vendor_code": "VEN-005",
        "currency": "INR",
        "total_amount": Decimal("30000.00"),
        "status": "OPEN",
        "po_date": date(2026, 10, 20),
        "description": "Hardware procurement (vendor subsequently blocked)",
        "tolerance_amount": Decimal("100.00"),
        "tolerance_percent": Decimal("1.000"),
    },
]


def seed() -> tuple[int, int]:
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    vendor_count = 0
    po_count = 0
    try:
        vendor_map: dict[str, Vendor] = {}
        for v_data in DEMO_VENDORS:
            existing = db.execute(select(Vendor).where(Vendor.vendor_code == v_data["vendor_code"])).scalars().first()
            norm = normalize_vendor_name(v_data["legal_name"]) or v_data["legal_name"].lower()
            if existing is None:
                v = Vendor(
                    vendor_code=v_data["vendor_code"],
                    legal_name=v_data["legal_name"],
                    normalized_name=norm,
                    aliases=v_data["aliases"],
                    tax_id=v_data["tax_id"],
                    status=v_data["status"],
                    allowed_currencies=v_data["allowed_currencies"],
                )
                db.add(v)
                db.flush()
                vendor_map[v_data["vendor_code"]] = v
                vendor_count += 1
            else:
                existing.legal_name = v_data["legal_name"]
                existing.normalized_name = norm
                existing.aliases = v_data["aliases"]
                existing.tax_id = v_data["tax_id"]
                existing.status = v_data["status"]
                existing.allowed_currencies = v_data["allowed_currencies"]
                vendor_map[v_data["vendor_code"]] = existing

        for po_data in DEMO_POS:
            existing_po = (
                db.execute(select(PurchaseOrder).where(PurchaseOrder.po_number == po_data["po_number"]))
                .scalars()
                .first()
            )
            vendor = vendor_map[po_data["vendor_code"]]
            if existing_po is None:
                po = PurchaseOrder(
                    po_number=po_data["po_number"],
                    vendor_id=vendor.id,
                    currency=po_data["currency"],
                    total_amount=po_data["total_amount"],
                    status=po_data["status"],
                    po_date=po_data["po_date"],
                    description=po_data["description"],
                    tolerance_amount=po_data["tolerance_amount"],
                    tolerance_percent=po_data["tolerance_percent"],
                    line_items=[],
                )
                db.add(po)
                po_count += 1
            else:
                existing_po.vendor_id = vendor.id
                existing_po.currency = po_data["currency"]
                existing_po.total_amount = po_data["total_amount"]
                existing_po.status = po_data["status"]
                existing_po.po_date = po_data["po_date"]
                existing_po.description = po_data["description"]
                existing_po.tolerance_amount = po_data["tolerance_amount"]
                existing_po.tolerance_percent = po_data["tolerance_percent"]

        db.commit()
        return vendor_count, po_count
    finally:
        db.close()


if __name__ == "__main__":
    v_added, p_added = seed()
    print(f"Seeded demo data successfully (new vendors: {v_added}, new POs: {p_added}).")
