from __future__ import annotations

import os
from pathlib import Path
import sys
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = BACKEND_DIR.parent / "scripts"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_invoiceflow.db"
    storage_dir = tmp_path / "storage"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_file}"
    os.environ["LOCAL_STORAGE_DIR"] = str(storage_dir)
    os.environ["DEMO_PASSWORD"] = "test-secret-pw"
    os.environ["SESSION_SECRET"] = "test-session-secret-32-bytes-minimum!!"
    os.environ["SUPABASE_URL"] = ""
    os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""

    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.db.base import Base
    from app.db.session import SessionLocal, create_db_engine
    import app.db.session as session_mod

    test_engine = create_db_engine(os.environ["DATABASE_URL"])
    session_mod.engine = test_engine
    session_mod.SessionLocal.configure(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    import seed_demo_data
    seed_demo_data.engine = test_engine
    seed_demo_data.SessionLocal.configure(bind=test_engine)
    seed_demo_data.seed()

    from app.main import app
    with TestClient(app) as tc:
        login_res = tc.post("/api/v1/auth/login", json={"password": "test-secret-pw"})
        assert login_res.status_code == 200
        yield tc


def test_full_end_to_end_flows(client: TestClient):
    fixtures = BACKEND_DIR / "tests" / "fixtures"

    # 1. Health & reference data
    assert client.get("/health").json()["status"] == "ok"
    assert len(client.get("/api/v1/vendors").json()) == 5
    assert len(client.get("/api/v1/purchase-orders").json()) == 6

    # 2. Happy path native PDF -> APPROVE (reserves 50,000 on PO-2026-001)
    with open(fixtures / "01_happy_path_acme.pdf", "rb") as f:
        r1 = client.post("/api/v1/runs", files={"file": ("01_happy_path_acme.pdf", f, "application/pdf")})
    assert r1.status_code == 202
    run1_id = r1.json()["run_id"]
    d1 = client.get(f"/api/v1/runs/{run1_id}").json()
    assert d1["processing_status"] == "COMPLETED"
    assert d1["recommendation"] == "APPROVE"
    assert d1["extraction_method"] == "NATIVE_TEXT"
    assert len(d1["events"]) >= 8

    # Document download endpoint returns real PDF bytes
    doc_res = client.get(f"/api/v1/runs/{run1_id}/document")
    assert doc_res.status_code == 200
    assert doc_res.content.startswith(b"%PDF-")

    # 3. Duplicate regenerated PDF -> REJECT (DUPLICATE_INVOICE)
    with open(fixtures / "03_duplicate_acme.pdf", "rb") as f:
        r_dup = client.post("/api/v1/runs", files={"file": ("03_duplicate_acme.pdf", f, "application/pdf")})
    d_dup = client.get(f"/api/v1/runs/{r_dup.json()['run_id']}").json()
    assert d_dup["recommendation"] == "REJECT"
    assert "DUPLICATE_INVOICE" in d_dup["reason_codes"]

    # 4. Split PO part 1 (40,000 fits remaining 50,000) -> APPROVE
    with open(fixtures / "04a_split_po_part1.pdf", "rb") as f:
        r_split1 = client.post("/api/v1/runs", files={"file": ("04a_split_po_part1.pdf", f, "application/pdf")})
    d_split1 = client.get(f"/api/v1/runs/{r_split1.json()['run_id']}").json()
    assert d_split1["recommendation"] == "APPROVE"

    # 5. Split PO over-balance (20,000 exceeds remaining 10,000 + 1,000 tol) -> REVIEW
    with open(fixtures / "04b_split_po_over_balance.pdf", "rb") as f:
        r_split2 = client.post("/api/v1/runs", files={"file": ("04b_split_po_over_balance.pdf", f, "application/pdf")})
    d_split2 = client.get(f"/api/v1/runs/{r_split2.json()['run_id']}").json()
    assert d_split2["recommendation"] == "REVIEW"
    assert "PO_BALANCE_EXCEEDED" in d_split2["reason_codes"]

    # 6. Missing PO -> REVIEW (inferred single candidate) + Human override requires note
    with open(fixtures / "05_missing_po_bluepeak.pdf", "rb") as f:
        r_miss = client.post("/api/v1/runs", files={"file": ("05_missing_po_bluepeak.pdf", f, "application/pdf")})
    miss_id = r_miss.json()["run_id"]
    d_miss = client.get(f"/api/v1/runs/{miss_id}").json()
    assert d_miss["recommendation"] == "REVIEW"
    assert "PO_INFERRED_SINGLE" in d_miss["reason_codes"]

    bad_rev = client.post(f"/api/v1/runs/{miss_id}/review", json={"action": "OVERRIDDEN", "note": ""})
    assert bad_rev.status_code == 422

    ok_rev = client.post(
        f"/api/v1/runs/{miss_id}/review",
        json={"action": "ACCEPTED", "note": "Confirmed PO-2026-003 with procurement."},
    )
    assert ok_rev.status_code == 200
    assert ok_rev.json()["recommendation"] == "REVIEW"  # immutable system recommendation
    assert ok_rev.json()["human_disposition"] == "ACCEPTED"

    # 7. Blocked vendor -> REJECT
    with open(fixtures / "06_blocked_redstone.pdf", "rb") as f:
        r_blk = client.post("/api/v1/runs", files={"file": ("06_blocked_redstone.pdf", f, "application/pdf")})
    d_blk = client.get(f"/api/v1/runs/{r_blk.json()['run_id']}").json()
    assert d_blk["recommendation"] == "REJECT"
    assert "VENDOR_BLOCKED" in d_blk["reason_codes"]

    # 8. Scanned PDF triggers OCR fallback
    with patch("app.pipeline.ocr_engine.pytesseract.image_to_data") as mock_data, \
         patch("app.pipeline.ocr_engine.pytesseract.image_to_string") as mock_str:
        mock_data.return_value = {"text": ["Northstar", "NOS-8812"], "conf": ["96", "94"]}
        mock_str.return_value = (
            "Northstar Office Supplies\nGSTIN: 29AAACN5678K1Z2\nInvoice No: NOS-8812\n"
            "Invoice Date: 2026-11-20\nPO Number: PO-2026-002\nCurrency: INR\n"
            "Subtotal: 20000.00\nTax Amount: 2500.00\nGrand Total: 22500.00"
        )
        with open(fixtures / "02_scanned_northstar.pdf", "rb") as f:
            r_ocr = client.post("/api/v1/runs", files={"file": ("02_scanned_northstar.pdf", f, "application/pdf")})
        d_ocr = client.get(f"/api/v1/runs/{r_ocr.json()['run_id']}").json()
        assert d_ocr["extraction_method"] == "OCR"
        assert d_ocr["recommendation"] == "APPROVE"

    # 9. Dashboard reflects persisted aggregates
    dash = client.get("/api/v1/dashboard/summary").json()
    assert dash["total_runs"] == 7
    assert dash["completed_runs"] == 7
    assert "INR" in dash["totals_by_currency"]
