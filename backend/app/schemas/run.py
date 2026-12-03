from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RunEventResponse(BaseModel):
    id: UUID
    stage_code: str
    stage_name: str
    status: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    completed_at: Optional[datetime] = None


class VendorSummary(BaseModel):
    id: UUID
    vendor_code: str
    legal_name: str
    aliases: list[str]
    tax_id_masked: Optional[str] = None
    status: str
    allowed_currencies: list[str]


class PurchaseOrderSummary(BaseModel):
    id: UUID
    po_number: str
    vendor_id: UUID
    vendor_code: Optional[str] = None
    vendor_name: Optional[str] = None
    currency: str
    total_amount: Decimal
    counted_billed_amount: Decimal
    remaining_balance: Decimal
    status: str
    po_date: date
    description: str
    tolerance_amount: Decimal
    tolerance_percent: Decimal


class RunCreatedResponse(BaseModel):
    run_id: UUID
    processing_status: str
    message: str


class RunDetailResponse(BaseModel):
    id: UUID
    original_filename: str
    file_sha256: str
    file_size_bytes: int
    page_count: Optional[int] = None
    processing_status: str
    recommendation: Optional[str] = None
    recommendation_summary: Optional[str] = None
    reason_codes: list[str] = Field(default_factory=list)
    decision_checks: list[dict[str, Any]] = Field(default_factory=list)
    extracted_data: Optional[dict[str, Any]] = None
    extraction_method: Optional[str] = None
    matched_vendor: Optional[VendorSummary] = None
    matched_po: Optional[PurchaseOrderSummary] = None
    po_comparison: Optional[dict[str, Any]] = None
    human_disposition: str
    human_review_note: Optional[str] = None
    human_reviewed_by: Optional[str] = None
    human_reviewed_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    processing_duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    document_download_url: Optional[str] = None
    events: list[RunEventResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class RunListItem(BaseModel):
    id: UUID
    original_filename: str
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    currency: Optional[str] = None
    total_amount: Optional[str] = None
    matched_po_number: Optional[str] = None
    recommendation: Optional[str] = None
    human_disposition: str
    processing_status: str
    created_at: datetime


class RunListResponse(BaseModel):
    items: list[RunListItem]
    total: int
    page: int
    page_size: int


class HumanReviewRequest(BaseModel):
    action: str = Field(pattern="^(ACCEPTED|REJECTED|OVERRIDDEN)$")
    note: Optional[str] = None
    override_recommendation: Optional[str] = Field(default=None, pattern="^(APPROVE|REVIEW|REJECT)$")
