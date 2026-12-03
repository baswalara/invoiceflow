# InvoiceFlow — Invoice Processing from PDF to Decision

AI-assisted Accounts Payable (AP) automation product built for **PS-1: Invoice processing — from PDF to decision**.

## What It Does
1. **PDF Intake & Validation:** Accepts `.pdf` uploads up to 10 MB / 10 pages, validates `%PDF-` signature, computes SHA-256, and stores original files in a private Supabase Storage bucket (`invoice-documents`).
2. **Text Extraction & OCR Fallback:** Uses PyMuPDF for native PDF text and falls back to Tesseract OCR (`pytesseract`) on scanned/image pages.
3. **Canonical Extraction & Validation:** Extracts header fields with confidence & evidence snippets, normalizes amounts using `Decimal`, and cross-checks `subtotal + tax + shipping - discount = total`.
4. **Procurement Matching & Cumulative PO Balance:** Matches vendors (exact Tax ID, legal name, aliases, and RapidFuzz suggestions), matches POs, detects exact/potential duplicates, and computes remaining PO balance across split invoices using a shared policy (`SELECT ... FOR UPDATE` inside the decision transaction).
5. **Deterministic Decision Engine:** Issues `APPROVE`, `REVIEW`, or `REJECT` with machine-readable reason codes, individual checks, and a separate immutable human-disposition audit trail.

## Local Development

### 1. Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Optional for local OCR testing on Ubuntu:
# sudo apt install -y tesseract-ocr tesseract-ocr-eng
python ../scripts/seed_demo_data.py
python ../scripts/generate_demo_invoices.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Default local demo password (from `.env.example`): `invoiceflow-demo-2026`.

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Running Tests
```bash
# Backend unit + integration tests
cd backend && PYTHONPATH=. .venv/bin/pytest -v

# Frontend build + Vitest
cd frontend && npm run build && npm test
```

## Zero-Cost Deployment Runbook (Supabase + Render)

1. **Supabase:**
   - Create a Free project in Supabase (closest region to Render Singapore).
   - Copy the **Session pooler** PostgreSQL connection string (`postgresql+psycopg://postgres.<PROJECT_REF>:<PASSWORD>@<POOLER_HOST>:5432/postgres?sslmode=require`).
   - Create a **Private** Storage bucket named `invoice-documents` (MIME `application/pdf`, max 10 MB).
   - Note your `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`.
2. **GitHub:**
   - Push this `invoiceflow/` repository to GitHub (`.gitignore` excludes `.env`, `.venv/`, `node_modules/`, and `dist/`).
3. **Render Backend (Docker Web Service):**
   - Connect your GitHub repo (`Runtime: Docker`, `Dockerfile Path: ./Dockerfile`, `Health Check Path: /health`, `Plan: Free`).
   - Set environment variables: `ENVIRONMENT=production`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET=invoice-documents`, `FRONTEND_ORIGIN`, `DEMO_PASSWORD`, `SESSION_SECRET`.
   - On startup, `Dockerfile` runs `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers`.
   - Seed vendors and POs once from your local machine against production `DATABASE_URL`:
     ```bash
     cd backend
     export DATABASE_URL='postgresql+psycopg://...'
     .venv/bin/python ../scripts/seed_demo_data.py
     ```
4. **Render Frontend (Static Site):**
   - Create a Static Site (`Root Directory: frontend`, `Build Command: npm ci && npm run build`, `Publish Directory: dist`).
   - Set `VITE_API_BASE_URL` to your deployed backend URL (no trailing slash).
   - Add Rewrite rule: `/*` -> `/index.html`.
   - Update `FRONTEND_ORIGIN` on the Render backend to your exact Static Site URL and redeploy the backend.

## Demo Fixtures (`scripts/demo_invoices/`)
- `01_happy_path_acme.pdf`: Native PDF -> `APPROVE` (₹50,000 against `PO-2026-001`).
- `02_scanned_northstar.pdf`: Rasterized scanned PDF -> `OCR` fallback (`PO-2026-002`).
- `03_duplicate_acme.pdf`: Regenerated duplicate of `ACM-1042` -> `REJECT` (`DUPLICATE_INVOICE`).
- `04a_split_po_part1.pdf`: Second invoice on `PO-2026-001` (₹40,000) -> `APPROVE`.
- `04b_split_po_over_balance.pdf`: Third invoice on `PO-2026-001` (₹20,000) -> `REVIEW` (`PO_BALANCE_EXCEEDED`).
- `05_missing_po_bluepeak.pdf`: Missing PO reference -> `REVIEW` (`PO_INFERRED_SINGLE`).
- `06_blocked_redstone.pdf`: Blocked vendor -> `REJECT` (`VENDOR_BLOCKED`).
