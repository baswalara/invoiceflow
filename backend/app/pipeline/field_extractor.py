from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal, Optional

from app.pipeline.normalizer import (
    normalize_currency,
    normalize_invoice_number,
    normalize_po_reference,
    normalize_vendor_name,
    parse_date,
    parse_decimal,
)
from app.schemas.invoice import CanonicalInvoice, ExtractedField, ExtractedLineItem


@dataclass(frozen=True)
class PageContent:
    page_number: int
    text: str
    source: Literal["native_text", "ocr"]
    ocr_confidence: Optional[float] = None


_INVOICE_NO_PATTERNS = [
    re.compile(r"(?:Invoice\s*(?:No\.?|Number|#)|Bill\s*(?:No\.?|#)|Inv\s*No\.?)\s*[:#-]?\s*([A-Za-z0-9][A-Za-z0-9\-_/]{1,40})", re.IGNORECASE),
]

_INVOICE_DATE_PATTERNS = [
    re.compile(r"(?:Invoice\s*Date|Bill\s*Date|Date\s*of\s*Issue)\s*[:\-]?\s*([0-9]{4}[-/][0-9]{2}[-/][0-9]{2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{4}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4}|[A-Za-z]{3,9}\s+[0-9]{1,2},\s*[0-9]{4})", re.IGNORECASE),
    re.compile(r"(?<!Due\s)(?<!PO\s)\bDate\s*[:\-]\s*([0-9]{4}[-/][0-9]{2}[-/][0-9]{2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{4}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})", re.IGNORECASE),
]

_DUE_DATE_PATTERNS = [
    re.compile(r"(?:Due\s*Date|Payment\s*Due)\s*[:\-]?\s*([0-9]{4}[-/][0-9]{2}[-/][0-9]{2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{4}|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})", re.IGNORECASE),
]

_PO_PATTERNS = [
    re.compile(r"(?:P\.?\s*O\.?\s*(?:No\.?|Number|Ref\.?|#)?|Purchase\s*Order(?:\s*(?:No\.?|Number|Ref\.?|#))?|Order\s*Ref\.?)\s*[:#-]?\s*(PO[-_/]?[A-Za-z0-9\-_/]+)", re.IGNORECASE),
]

_TAX_ID_PATTERNS = [
    re.compile(r"(?:GSTIN|Tax\s*ID|VAT\s*(?:ID|No\.?)|TIN)\s*[:#-]?\s*([A-Z0-9\-]{6,25})", re.IGNORECASE),
]

_CURRENCY_PATTERNS = [
    re.compile(r"(?:Currency)\s*[:\-]?\s*(INR|USD|EUR|GBP|₹|Rs\.?)", re.IGNORECASE),
    re.compile(r"\b(INR|USD|EUR|GBP)\b"),
    re.compile(r"(₹|US\$|€|£)"),
]

_AMOUNT_VALUE = r"([₹€£$]?\s*(?:[0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?))"

_TOTAL_PATTERNS = [
    re.compile(rf"(?:Grand\s*Total|Invoice\s*Total|Total\s*Due|Amount\s*Due|Total\s*Payable)\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
    re.compile(rf"(?:^|\n)\s*Total\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
]

_SUBTOTAL_PATTERNS = [
    re.compile(rf"(?:Sub\s*-?\s*total|Taxable\s*Amount)\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
]

_TAX_AMOUNT_PATTERNS = [
    re.compile(rf"(?:Tax\s*Amount|GST(?:\s*\([^)]+\))?|IGST|CGST\s*\+?\s*SGST|VAT)\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
]

_SHIPPING_PATTERNS = [
    re.compile(rf"(?:Shipping|Freight|Delivery)\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
]

_DISCOUNT_PATTERNS = [
    re.compile(rf"(?:Discount)\s*[:\-]?\s*(?:INR|USD|EUR|GBP|Rs\.?)?\s*{_AMOUNT_VALUE}", re.IGNORECASE),
]

_VENDOR_LABEL_PATTERNS = [
    re.compile(r"(?:Vendor|From|Supplier|Billed\s*By)\s*[:\-]\s*(.+)", re.IGNORECASE),
]

_SKIP_TOP_LINES = re.compile(
    r"^(?:tax\s+invoice|invoice|commercial\s+invoice|bill\s+to|ship\s+to|page\s+\d+|date|invoice\s+no)",
    re.IGNORECASE,
)


def _base_confidence(page: PageContent, base: float) -> float:
    if page.source == "ocr":
        ocr_c = page.ocr_confidence if page.ocr_confidence is not None else 0.75
        return round(min(base, max(0.55, ocr_c)), 3)
    return round(base, 3)


def _find_first(pages: list[PageContent], patterns: list[re.Pattern[str]], base_conf: float) -> ExtractedField:
    for page in pages:
        for pat in patterns:
            m = pat.search(page.text)
            if m:
                val = m.group(1).strip()
                snippet = m.group(0).strip().replace("\n", " ")[:180]
                return ExtractedField(
                    value=val,
                    confidence=_base_confidence(page, base_conf),
                    source=page.source,
                    page=page.page_number,
                    evidence=snippet,
                )
    return ExtractedField()


def _extract_vendor_name(pages: list[PageContent]) -> ExtractedField:
    labeled = _find_first(pages, _VENDOR_LABEL_PATTERNS, 0.96)
    if labeled.value:
        return labeled
    if not pages:
        return ExtractedField()
    first_page = pages[0]
    lines = [ln.strip() for ln in first_page.text.splitlines() if ln.strip()]
    for line in lines[:8]:
        if _SKIP_TOP_LINES.match(line):
            continue
        if len(line) >= 3 and any(c.isalpha() for c in line):
            return ExtractedField(
                value=line[:120],
                confidence=_base_confidence(first_page, 0.93),
                source=first_page.source,
                page=first_page.page_number,
                evidence=f"Top header line: {line[:120]}",
            )
    return ExtractedField()


def _extract_line_items(pages: list[PageContent]) -> list[ExtractedLineItem]:
    items: list[ExtractedLineItem] = []
    line_re = re.compile(
        r"^\s*(?P<desc>[A-Za-z0-9][A-Za-z0-9\s\-/,()&.]{3,60}?)\s+"
        r"(?P<qty>\d+(?:\.\d+)?)\s+"
        r"(?P<unit>[₹€£$]?\s*[0-9,]+\.\d{2})\s+"
        r"(?P<total>[₹€£$]?\s*[0-9,]+\.\d{2})\s*$"
    )
    for page in pages:
        for line in page.text.splitlines():
            m = line_re.match(line)
            if not m:
                continue
            qty = parse_decimal(m.group("qty"))
            unit = parse_decimal(m.group("unit"))
            total = parse_decimal(m.group("total"))
            if total is None:
                continue
            items.append(
                ExtractedLineItem(
                    description=m.group("desc").strip(),
                    quantity=qty,
                    unit_price=unit,
                    line_total=total,
                    source_page=page.page_number,
                    confidence=_base_confidence(page, 0.90),
                )
            )
    return items


def extract_canonical_invoice(pages: list[PageContent]) -> CanonicalInvoice:
    vendor_name = _extract_vendor_name(pages)
    vendor_tax_id = _find_first(pages, _TAX_ID_PATTERNS, 0.96)
    invoice_number = _find_first(pages, _INVOICE_NO_PATTERNS, 0.97)
    invoice_date = _find_first(pages, _INVOICE_DATE_PATTERNS, 0.95)
    due_date = _find_first(pages, _DUE_DATE_PATTERNS, 0.92)
    po_reference = _find_first(pages, _PO_PATTERNS, 0.95)
    currency = _find_first(pages, _CURRENCY_PATTERNS, 0.97)
    subtotal = _find_first(pages, _SUBTOTAL_PATTERNS, 0.94)
    tax_amount = _find_first(pages, _TAX_AMOUNT_PATTERNS, 0.94)
    shipping_amount = _find_first(pages, _SHIPPING_PATTERNS, 0.92)
    discount_amount = _find_first(pages, _DISCOUNT_PATTERNS, 0.92)
    total_amount = _find_first(pages, _TOTAL_PATTERNS, 0.97)

    return CanonicalInvoice(
        vendor_name=vendor_name,
        vendor_tax_id=vendor_tax_id,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        currency=currency,
        po_reference=po_reference,
        subtotal=subtotal,
        tax_amount=tax_amount,
        shipping_amount=shipping_amount,
        discount_amount=discount_amount,
        total_amount=total_amount,
        line_items=_extract_line_items(pages),
        normalized_vendor_name=normalize_vendor_name(vendor_name.value),
        normalized_invoice_number=normalize_invoice_number(invoice_number.value),
        normalized_po_reference=normalize_po_reference(po_reference.value),
        normalized_invoice_date=parse_date(invoice_date.value),
        normalized_currency=normalize_currency(currency.value),
        normalized_subtotal=parse_decimal(subtotal.value),
        normalized_tax_amount=parse_decimal(tax_amount.value),
        normalized_shipping_amount=parse_decimal(shipping_amount.value),
        normalized_discount_amount=parse_decimal(discount_amount.value),
        normalized_total_amount=parse_decimal(total_amount.value),
    )
