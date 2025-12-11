from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid

from database import get_db
from auth.dependencies import require_supplier, require_buyer, get_current_user
from shipments.models import Shipment
from shipments.schemas import ShipmentCreate, ShipmentUpdate, ShipmentResponse
from shipments.service import ShipmentService
from auth.models import User

router = APIRouter()

@router.post("/", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
async def create_shipment(
    shipment_data: ShipmentCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_supplier),
    db: Session = Depends(get_db)
):
    """
    Create a new shipment (Supplier only)
    """
    service = ShipmentService(db)
    
    # Check if buyer exists
    buyer = db.query(User).filter(
        User.email == shipment_data.buyer_email,
        User.role == "buyer"
    ).first()
    
    if not buyer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Buyer not found. Please ensure buyer is registered."
        )
    
    # Create shipment
    shipment = service.create_shipment(
        supplier_id=current_user.id,
        buyer_id=buyer.id,
        shipment_data=shipment_data
    )
    
    # Notify buyer (background task)
    background_tasks.add_task(notify_buyer, buyer.email, shipment.shipment_number)
    
    return shipment

@router.get("/my", response_model=List[ShipmentResponse])
async def get_my_shipments(
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Get shipments based on user role
    """
    service = ShipmentService(db)
    
    if current_user.role == "supplier":
        shipments = service.get_supplier_shipments(current_user.id, status_filter)
    elif current_user.role == "buyer":
        shipments = service.get_buyer_shipments(current_user.id, status_filter)
    else:
        shipments = []
    
    return shipments

@router.get("/{shipment_id}", response_model=ShipmentResponse)
async def get_shipment(
    shipment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get specific shipment details
    """
    service = ShipmentService(db)
    shipment = service.get_shipment_by_id(shipment_id)
    
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    # Check permissions
    if current_user.role == "supplier" and str(shipment.supplier_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this shipment"
        )
    
    if current_user.role == "buyer" and str(shipment.buyer_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this shipment"
        )
    
    return shipment

@router.put("/{shipment_id}", response_model=ShipmentResponse)
async def update_shipment(
    shipment_id: str,
    update_data: ShipmentUpdate,
    current_user: User = Depends(require_supplier),
    db: Session = Depends(get_db)
):
    """
    Update shipment (Supplier only)
    """
    service = ShipmentService(db)
    shipment = service.get_shipment_by_id(shipment_id)
    
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    # Check ownership
    if str(shipment.supplier_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this shipment"
        )
    
    updated_shipment = service.update_shipment(shipment_id, update_data)
    return updated_shipment

@router.post("/{shipment_id}/submit-for-quote")
async def submit_for_quote(
    shipment_id: str,
    current_user: User = Depends(require_supplier),
    db: Session = Depends(get_db)
):
    """
    Submit shipment for forwarder quotes
    """
    service = ShipmentService(db)
    shipment = service.get_shipment_by_id(shipment_id)
    
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    if str(shipment.supplier_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )
    
    if shipment.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shipment already submitted for quotes"
        )
    
    shipment.status = "pending_quote"
    db.commit()
    db.refresh(shipment)
    
    return {
        "message": "Shipment submitted for quotes",
        "shipment_id": shipment_id,
        "status": shipment.status
    }

async def notify_buyer(buyer_email: str, shipment_number: str):
    # Implement email notification
    print(f"Notification sent to {buyer_email} for shipment {shipment_number}")
