# InvoiceFlow Design System

Aligned with Section 24 of `Invoice_to_Decision_Build_Spec.md` and `docs/design/apple-design-SKILL.md`.

## Principles Applied
- **Calm operational workspace:** Cool off-white canvas (`#f6f7f9`), crisp white surfaces (`#ffffff`), dark graphite text (`#111827`), restrained indigo/blue primary action (`#2563eb`).
- **Immediate response:** All buttons and interactive cards acknowledge pointer-down immediately (`transform: scale(0.98)` over `90ms ease-out`).
- **Tabular numerals:** Every monetary amount, PO balance, date, confidence score, and ID uses `font-variant-numeric: tabular-nums`.
- **Semantic clarity:** Statuses (`APPROVE`, `REVIEW`, `REJECT`, `PASS`, `WARNING`, `FAIL`) always pair color with explicit text and iconography.
- **Accessibility preferences:** Supports `prefers-reduced-motion: reduce`, `prefers-reduced-transparency: reduce`, and `prefers-contrast: more` via CSS tokens in `frontend/src/styles/tokens.css`.
