from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.session import get_db
from app.schemas.run import VendorSummary
from app.services.procurement_service import get_vendor, list_vendors

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.get("", response_model=list[VendorSummary])
def get_vendors(_actor: str = Depends(require_auth), db: Session = Depends(get_db)):
    return list_vendors(db)


@router.get("/{vendor_id}", response_model=VendorSummary)
def get_vendor_detail(vendor_id: UUID, _actor: str = Depends(require_auth), db: Session = Depends(get_db)):
    vendor = get_vendor(db, vendor_id)
    if vendor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found.")
    return vendor
