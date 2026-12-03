from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_auth
from app.db.session import get_db
from app.schemas.run import PurchaseOrderSummary
from app.services.procurement_service import get_purchase_order, list_purchase_orders

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("", response_model=list[PurchaseOrderSummary])
def get_purchase_orders(_actor: str = Depends(require_auth), db: Session = Depends(get_db)):
    return list_purchase_orders(db)


@router.get("/{po_id}", response_model=PurchaseOrderSummary)
def get_purchase_order_detail(po_id: UUID, _actor: str = Depends(require_auth), db: Session = Depends(get_db)):
    po = get_purchase_order(db, po_id)
    if po is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found.")
    return po
