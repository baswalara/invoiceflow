from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


RecommendationType = Literal["APPROVE", "REVIEW", "REJECT"]
CheckStatus = Literal["PASS", "WARNING", "FAIL", "NOT_CHECKED"]
HumanDispositionType = Literal["PENDING", "ACCEPTED", "REJECTED", "OVERRIDDEN"]


class DecisionCheck(BaseModel):
    code: str
    label: str
    status: CheckStatus
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class POComparison(BaseModel):
    po_id: Optional[UUID] = None
    po_number: Optional[str] = None
    po_status: Optional[str] = None
    currency: Optional[str] = None
    po_total: Optional[Decimal] = None
    previously_counted: Optional[Decimal] = None
    remaining_before: Optional[Decimal] = None
    invoice_total: Optional[Decimal] = None
    tolerance: Optional[Decimal] = None
    remaining_after: Optional[Decimal] = None


class DecisionOutput(BaseModel):
    recommendation: RecommendationType
    summary: str
    reason_codes: list[str] = Field(default_factory=list)
    checks: list[DecisionCheck] = Field(default_factory=list)
    matched_vendor_id: Optional[UUID] = None
    matched_po_id: Optional[UUID] = None
    po_comparison: Optional[POComparison] = None
    extraction_confidence: dict[str, float] = Field(default_factory=dict)
    human_disposition: HumanDispositionType = "PENDING"
