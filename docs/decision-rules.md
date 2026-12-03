# InvoiceFlow Decision Rules & Reason Codes

## Recommendation Precedence

1. `REJECT` takes precedence over `REVIEW`.
2. `REVIEW` takes precedence over `APPROVE`.
3. `APPROVE` is issued **only** when all mandatory checks pass with high confidence.
4. Invalid/corrupt/oversized files fail at upload/validation (`FAILED` run or HTTP 400/413/422), **not** as a business `REJECT`.

## Rule Evaluation Order

| Priority | Check | Outcome on Failure | Reason Code(s) |
|---:|---|---|---|
| 1 | File readable & valid PDF (<=10 MB, <=10 pages, not encrypted) | Processing error (`FAILED`) | `INVALID_FILE`, `PDF_CORRUPT`, `PDF_ENCRYPTED`, `PAGE_LIMIT_EXCEEDED` |
| 2 | Definite duplicate (same SHA-256 OR same resolved vendor + normalized invoice number on non-rejected prior run) | `REJECT` | `DUPLICATE_INVOICE` |
| 3 | Vendor status is `BLOCKED` | `REJECT` | `VENDOR_BLOCKED` |
| 4 | Required header fields present (`vendor_name`, `invoice_number`, `invoice_date`, `currency`, `total_amount > 0`) & confidence `>= 0.90` | `REVIEW` | `MISSING_CRITICAL_FIELD`, `LOW_EXTRACTION_CONFIDENCE` |
| 5 | Vendor identity resolved unambiguously (exact tax ID, normalized legal name, or normalized alias; fuzzy-only is never auto-approved) | `REVIEW` | `VENDOR_UNKNOWN`, `VENDOR_FUZZY_MATCH_ONLY` |
| 6 | Vendor status is `APPROVED` (`PENDING` requires review) | `REVIEW` | `VENDOR_PENDING` |
| 7 | PO identified unambiguously (exact normalized PO number; missing/multiple candidates route to review) | `REVIEW` | `PO_MISSING`, `PO_NOT_FOUND`, `PO_AMBIGUOUS`, `PO_INFERRED_SINGLE` |
| 8 | Invoice vendor matches PO vendor | `REVIEW` | `PO_VENDOR_MISMATCH` |
| 9 | PO status is `OPEN` (`CANCELLED` -> `REJECT`, `CLOSED` -> `REVIEW`) | `REJECT` / `REVIEW` | `PO_CANCELLED`, `PO_CLOSED` |
| 10 | Invoice currency matches PO currency | `REVIEW` | `CURRENCY_MISMATCH` |
| 11 | Arithmetic validation (`subtotal + tax + shipping - discount` within `0.01` of `total_amount` when components exist) | `REVIEW` | `ARITHMETIC_MISMATCH` |
| 12 | Potential duplicate (same vendor + same total + invoice date within 2 days, different/missing invoice number) | `REVIEW` | `POSSIBLE_DUPLICATE` |
| 13 | Remaining PO balance + tolerance (`invoice_total <= remaining_balance + max(tolerance_amount, po_total * tolerance_percent / 100)`) | `REVIEW` | `PO_BALANCE_EXCEEDED` |
| 14 | All mandatory checks pass | `APPROVE` | `VENDOR_APPROVED`, `PO_MATCHED`, `NO_DUPLICATE`, `AMOUNT_WITHIN_BALANCE` |

## Cumulative PO Balance Policy

Defined in one shared function (`calculate_po_balance`):

- `counted_amount = sum(total_amount)` for runs matched to the PO where:
  - `human_disposition == "ACCEPTED"`, OR
  - `recommendation == "APPROVE"` and `human_disposition == "PENDING"` (reserved by pending approval).
- Excluded: `REJECT`, `REVIEW` (unless human-accepted), and `human_disposition == "REJECTED"`.
- `remaining_balance = po_total - counted_amount`.
