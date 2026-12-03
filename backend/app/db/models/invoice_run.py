from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, JSONType


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InvoiceRun(Base):
    __tablename__ = "invoice_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="QUEUED")
    recommendation: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    recommendation_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason_codes: Mapped[list[str]] = mapped_column(JSONType, nullable=False, default=list)
    decision_checks: Mapped[list[dict]] = mapped_column(JSONType, nullable=False, default=list)
    extracted_data: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    extraction_method: Mapped[str | None] = mapped_column(String(32), nullable=True)
    matched_vendor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vendors.id"), index=True, nullable=True
    )
    matched_po_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("purchase_orders.id"), index=True, nullable=True
    )
    human_disposition: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    human_review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    human_reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    human_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_duration_ms: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_invoice_runs_created_at_desc", created_at.desc()),
    )
