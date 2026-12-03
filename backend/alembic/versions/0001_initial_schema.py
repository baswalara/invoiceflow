"""Initial InvoiceFlow schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-03

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "vendors",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("vendor_code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("legal_name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("aliases", json_type, nullable=False),
        sa.Column("tax_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("allowed_currencies", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_vendors_normalized_name", "vendors", ["normalized_name"])

    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("po_number", sa.String(length=64), nullable=False, unique=True),
        sa.Column("vendor_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vendors.id"), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("total_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("po_date", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("tolerance_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("tolerance_percent", sa.Numeric(6, 3), nullable=False),
        sa.Column("line_items", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_purchase_orders_po_number", "purchase_orders", ["po_number"])

    op.create_table(
        "invoice_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("processing_status", sa.String(length=32), nullable=False),
        sa.Column("recommendation", sa.String(length=32), nullable=True),
        sa.Column("recommendation_summary", sa.Text(), nullable=True),
        sa.Column("reason_codes", json_type, nullable=False),
        sa.Column("decision_checks", json_type, nullable=False),
        sa.Column("extracted_data", json_type, nullable=True),
        sa.Column("extraction_method", sa.String(length=32), nullable=True),
        sa.Column("matched_vendor_id", sa.Uuid(as_uuid=True), sa.ForeignKey("vendors.id"), nullable=True),
        sa.Column("matched_po_id", sa.Uuid(as_uuid=True), sa.ForeignKey("purchase_orders.id"), nullable=True),
        sa.Column("human_disposition", sa.String(length=32), nullable=False),
        sa.Column("human_review_note", sa.Text(), nullable=True),
        sa.Column("human_reviewed_by", sa.String(length=128), nullable=True),
        sa.Column("human_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processing_duration_ms", sa.BigInteger(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_invoice_runs_created_at_desc", "invoice_runs", [sa.text("created_at DESC")])
    op.create_index("ix_invoice_runs_recommendation", "invoice_runs", ["recommendation"])
    op.create_index("ix_invoice_runs_processing_status", "invoice_runs", ["processing_status"])
    op.create_index("ix_invoice_runs_file_sha256", "invoice_runs", ["file_sha256"])
    op.create_index("ix_invoice_runs_matched_vendor_id", "invoice_runs", ["matched_vendor_id"])
    op.create_index("ix_invoice_runs_matched_po_id", "invoice_runs", ["matched_po_id"])

    op.create_table(
        "run_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("run_id", sa.Uuid(as_uuid=True), sa.ForeignKey("invoice_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("stage_code", sa.String(length=64), nullable=False),
        sa.Column("stage_name", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_run_events_run_id_created_at", "run_events", ["run_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_run_events_run_id_created_at", table_name="run_events")
    op.drop_table("run_events")
    op.drop_index("ix_invoice_runs_matched_po_id", table_name="invoice_runs")
    op.drop_index("ix_invoice_runs_matched_vendor_id", table_name="invoice_runs")
    op.drop_index("ix_invoice_runs_file_sha256", table_name="invoice_runs")
    op.drop_index("ix_invoice_runs_processing_status", table_name="invoice_runs")
    op.drop_index("ix_invoice_runs_recommendation", table_name="invoice_runs")
    op.drop_index("ix_invoice_runs_created_at_desc", table_name="invoice_runs")
    op.drop_table("invoice_runs")
    op.drop_index("ix_purchase_orders_po_number", table_name="purchase_orders")
    op.drop_table("purchase_orders")
    op.drop_index("ix_vendors_normalized_name", table_name="vendors")
    op.drop_table("vendors")
