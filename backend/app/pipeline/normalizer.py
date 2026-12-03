from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Optional


_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)
_WS_RE = re.compile(r"\s+")
_SEP_RE = re.compile(r"[-_/\\]+")

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d-%b-%Y",
)

_CURRENCY_MAP = {
    "INR": "INR",
    "₹": "INR",
    "RS": "INR",
    "RS.": "INR",
    "INR.": "INR",
    "USD": "USD",
    "US$": "USD",
    "EUR": "EUR",
    "€": "EUR",
    "GBP": "GBP",
    "£": "GBP",
}


def normalize_vendor_name(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    text = unicodedata.normalize("NFKC", name).lower()
    text = _PUNCT_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text).strip()
    return text or None


def normalize_invoice_number(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    text = unicodedata.normalize("NFKC", raw).strip().upper()
    text = _WS_RE.sub("", text)
    text = _SEP_RE.sub("-", text)
    text = text.strip("-")
    return text or None


def normalize_po_reference(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    text = unicodedata.normalize("NFKC", raw).strip().upper()
    text = re.sub(r"^(?:P\.?\s*O\.?\s*(?:NO\.?|NUMBER|REF\.?|#)?[:\s-]+)(?=PO)", "", text)
    text = _WS_RE.sub("", text)
    text = _SEP_RE.sub("-", text)
    text = text.strip("-")
    return text or None


def parse_date(raw: Optional[str]) -> Optional[date]:
    if not raw:
        return None
    cleaned = unicodedata.normalize("NFKC", raw).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def normalize_currency(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    cleaned = unicodedata.normalize("NFKC", raw).strip().upper()
    if cleaned in _CURRENCY_MAP:
        return _CURRENCY_MAP[cleaned]
    if len(cleaned) == 3 and cleaned.isalpha():
        return cleaned
    return None


def parse_decimal(raw: Optional[str]) -> Optional[Decimal]:
    if not raw:
        return None
    text = unicodedata.normalize("NFKC", raw).strip()
    text = re.sub(r"[₹€£$]|INR|USD|EUR|GBP|RS\.?", "", text, flags=re.IGNORECASE).strip()
    text = text.replace(",", "").replace(" ", "")
    if not text:
        return None
    try:
        val = Decimal(text)
    except InvalidOperation:
        return None
    if not val.is_finite():
        return None
    return val.quantize(Decimal("0.01"))
