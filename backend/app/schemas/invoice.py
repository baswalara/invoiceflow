from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field


ExtractionSource = Literal["native_text", "ocr", "not_found"]


class ExtractedField(BaseModel):
    value: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    source: ExtractionSource = "not_found"
    page: Optional[int] = None
    evidence: Optional[str] = None


class ExtractedLineItem(BaseModel):
    description: str
    quantity: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None
    line_total: Optional[Decimal] = None
    tax_rate: Optional[Decimal] = None
    source_page: int = 1
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)


class CanonicalInvoice(BaseModel):
    vendor_name: ExtractedField = Field(default_factory=ExtractedField)
    vendor_tax_id: ExtractedField = Field(default_factory=ExtractedField)
    invoice_number: ExtractedField = Field(default_factory=ExtractedField)
    invoice_date: ExtractedField = Field(default_factory=ExtractedField)
    due_date: ExtractedField = Field(default_factory=ExtractedField)
    currency: ExtractedField = Field(default_factory=ExtractedField)
    po_reference: ExtractedField = Field(default_factory=ExtractedField)
    subtotal: ExtractedField = Field(default_factory=ExtractedField)
    tax_amount: ExtractedField = Field(default_factory=ExtractedField)
    shipping_amount: ExtractedField = Field(default_factory=ExtractedField)
    discount_amount: ExtractedField = Field(default_factory=ExtractedField)
    total_amount: ExtractedField = Field(default_factory=ExtractedField)
    payment_terms: ExtractedField = Field(default_factory=ExtractedField)
    line_items: list[ExtractedLineItem] = Field(default_factory=list)

    # Normalized fields
    normalized_vendor_name: Optional[str] = None
    normalized_invoice_number: Optional[str] = None
    normalized_po_reference: Optional[str] = None
    normalized_invoice_date: Optional[date] = None
    normalized_currency: Optional[str] = None
    normalized_subtotal: Optional[Decimal] = None
    normalized_tax_amount: Optional[Decimal] = None
    normalized_shipping_amount: Optional[Decimal] = None
    normalized_discount_amount: Optional[Decimal] = None
    normalized_total_amount: Optional[Decimal] = None
