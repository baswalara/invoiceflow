# InvoiceFlow Architecture

## Overview

InvoiceFlow turns an uploaded vendor invoice PDF into an explainable Accounts Payable recommendation (`APPROVE`, `REVIEW`, or `REJECT`) with full stage-by-stage observability and an immutable audit trail.

## System Topology

```mermaid
flowchart TD
    U[AP Operator] --> FE[React + Vite + TypeScript UI]
    FE -->|HTTPS + Session Cookie| API[FastAPI Backend]
    API --> AUTH[Demo Password Auth]
    API --> STORE[Supabase Private Storage: invoice-documents]
    API --> DB[(Supabase PostgreSQL)]
    API --> BG[FastAPI BackgroundTasks]

    BG --> V[1. File Validation]
    V --> P[2. Persist Original PDF + SHA-256]
    P --> N[3. PyMuPDF Native Text Extraction]
    N --> C{Sufficient Native Text?}
    C -->|Yes| E[5. Canonical Field Extraction]
    C -->|No| O[4. Tesseract OCR Fallback]
    O --> E
    E --> NRM[6. Normalization + Arithmetic Validation]
    NRM --> VM[7. Vendor Master Matching]
    VM --> PM[8. Purchase Order Matching]
    PM --> DUP[9. Duplicate Detection]
    DUP --> REC[10. PO Balance & Tolerance Reconciliation]
    REC --> DEC[11. Deterministic Decision Engine]
    DEC --> DB
    BG -->|Append-only stage events| DB
    FE -->|Poll GET /api/v1/runs/{run_id}| API
```

## Persistence & Storage Rules

1. **No ephemeral local storage:** Uploaded PDFs are validated in memory/temp, uploaded to the private Supabase Storage bucket `invoice-documents` at `runs/<run-uuid>/<safe-filename>.pdf`, and local temp files are deleted in `finally` blocks after processing.
2. **Database-backed polling:** `POST /api/v1/runs` returns `202 Accepted` with `run_id` and `QUEUED` status. The frontend polls `GET /api/v1/runs/{run_id}` every 1.5s until `COMPLETED`, `FAILED`, or `INTERRUPTED`.
3. **Startup recovery:** Stale `RUNNING` runs found on startup are marked `INTERRUPTED` so operators can safely retry them via `POST /api/v1/runs/{run_id}/retry`.
4. **Concurrency & financial safety:** All monetary math uses Python `Decimal` and PostgreSQL `NUMERIC(14,2)`. Before persisting an `APPROVE` recommendation, the PO row is locked (`SELECT ... FOR UPDATE`) and remaining balance is recomputed inside the transaction.
5. **Human vs. System separation:** Automated `recommendation` is immutable. Reviewer actions (`ACCEPTED`, `REJECTED`, `OVERRIDDEN`) update `human_disposition`, record a `human_review_note`, and append an audit event to `run_events`.
