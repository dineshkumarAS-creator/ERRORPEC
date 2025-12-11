from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
import os
import uuid
import tempfile

from database import get_db
from auth.dependencies import require_forwarder
from auth.models import User
from shipments.models import Shipment
from quotes.models import Quote
from tracking.models import TrackingEvent
from forwarder.schemas import QuoteCreate, QuoteResponse, TrackingUpdate
from utils.storage import upload_to_supabase

router = APIRouter()

@router.get("/shipments/pending", response_model=List[dict])
async def get_pending_shipments(
    current_user: User = Depends(require_forwarder),
    db: Session = Depends(get_db)
):
    """
    Get shipments waiting for quotes (Forwarder only)
    """
    shipments = db.query(Shipment).filter(
        Shipment.status.in_(["pending_quote", "draft"])
    ).all()
    
    result = []
    for shipment in shipments:
        # Check if forwarder already quoted
        existing_quote = db.query(Quote).filter(
            Quote.shipment_id == shipment.id,
            Quote.forwarder_id == current_user.id
        ).first()
        
        if not existing_quote:
            result.append({
                "id": str(shipment.id),
                "shipment_number": shipment.shipment_number,
                "origin_port": shipment.origin_port,
                "destination_port": shipment.destination_port,
                "cargo_type": shipment.cargo_type,
                "gross_weight_kg": shipment.gross_weight_kg,
                "volume_cbm": shipment.volume_cbm,
                "preferred_etd": shipment.preferred_etd,
                "status": shipment.status,
                "created_at": shipment.created_at,
                "has_documents": len(shipment.documents) > 0
            })
    
    return result

@router.post("/shipments/{shipment_id}/quote", response_model=QuoteResponse)
async def create_quote(
    shipment_id: str,
    quote_data: QuoteCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_forwarder),
    db: Session = Depends(get_db)
):
    """
    Submit quote for a shipment (Forwarder only)
    """
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    if shipment.status not in ["pending_quote", "draft"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shipment not accepting quotes"
        )
    
    # Check for existing quote from this forwarder
    existing_quote = db.query(Quote).filter(
        Quote.shipment_id == shipment_id,
        Quote.forwarder_id == current_user.id
    ).first()
    
    if existing_quote:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted a quote for this shipment"
        )
    
    # Create quote
    quote = Quote(
        shipment_id=shipment_id,
        forwarder_id=current_user.id,
        freight_amount_usd=quote_data.freight_amount_usd,
        validity_date=quote_data.validity_date,
        transit_time_days=quote_data.transit_time_days,
        routing=quote_data.routing,
        remarks=quote_data.remarks,
        status="pending"
    )
    
    db.add(quote)
    
    # Update shipment status if first quote
    if shipment.status == "draft":
        shipment.status = "pending_quote"
    
    db.commit()
    db.refresh(quote)
    
    # Notify supplier
    background_tasks.add_task(
        notify_supplier_new_quote,
        str(shipment.supplier_id),
        str(quote.id)
    )
    
    return quote

@router.post("/shipments/{shipment_id}/status")
async def update_shipment_status(
    shipment_id: str,
    status_update: TrackingUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_forwarder),
    db: Session = Depends(get_db)
):
    """
    Update shipment status and create tracking event (Forwarder only)
    """
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    # Check if forwarder is handling this shipment
    quote = db.query(Quote).filter(
        Quote.shipment_id == shipment_id,
        Quote.forwarder_id == current_user.id,
        Quote.status == "accepted"
    ).first()
    
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the assigned forwarder for this shipment"
        )
    
    # Update shipment status
    if status_update.status:
        shipment.status = status_update.status
    
    # Create tracking event
    tracking_event = TrackingEvent(
        shipment_id=shipment_id,
        status=status_update.status or shipment.status,
        location=status_update.location,
        description=status_update.description,
        estimated_datetime=status_update.estimated_datetime
    )
    
    db.add(tracking_event)
    db.commit()
    db.refresh(tracking_event)
    
    # Notify supplier and buyer
    background_tasks.add_task(
        notify_status_update,
        str(shipment.supplier_id),
        str(shipment.buyer_id),
        status_update.status,
        status_update.description
    )
    
    return {
        "message": "Status updated successfully",
        "shipment_status": shipment.status,
        "tracking_event": {
            "id": str(tracking_event.id),
            "status": tracking_event.status,
            "location": tracking_event.location,
            "description": tracking_event.description,
            "timestamp": tracking_event.timestamp
        }
    }

@router.post("/shipments/{shipment_id}/bl")
async def upload_bill_of_lading(
    shipment_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_forwarder),
    db: Session = Depends(get_db),
    file: UploadFile = File(...)
):
    """
    Upload Bill of Lading (Forwarder only)
    """
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found"
        )
    
    # Check if forwarder is handling this shipment
    quote = db.query(Quote).filter(
        Quote.shipment_id == shipment_id,
        Quote.forwarder_id == current_user.id,
        Quote.status == "accepted"
    ).first()
    
    if not quote:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the assigned forwarder for this shipment"
        )
    
    # Upload BL document
    temp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4()}_{file.filename}")
    with open(temp_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    storage_path = f"shipments/{shipment_id}/bl/{file.filename}"
    file_url = upload_to_supabase(temp_path, storage_path, file.content_type)
    
    # Create document record
    from documents.models import Document
    document = Document(
        shipment_id=shipment_id,
        uploaded_by=current_user.id,
        type="bill_of_lading",
        file_name=file.filename,
        file_url=file_url,
        file_size=len(content),
        mime_type=file.content_type
    )
    
    db.add(document)
    
    # Update shipment status
    shipment.status = "booked"
    
    # Create tracking event
    tracking_event = TrackingEvent(
        shipment_id=shipment_id,
        status="booked",
        location=shipment.origin_port,
        description="Bill of Lading issued, shipment booked with carrier",
        documents=[file_url]
    )
    
    db.add(tracking_event)
    db.commit()
    
    # Clean up and notify
    background_tasks.add_task(os.remove, temp_path)
    background_tasks.add_task(
        notify_bl_uploaded,
        str(shipment.supplier_id),
        str(shipment.buyer_id),
        file_url
    )
    
    return {
        "message": "Bill of Lading uploaded successfully",
        "shipment_status": shipment.status,
        "document_url": file_url,
        "document_id": str(document.id)
    }

async def notify_supplier_new_quote(supplier_id: str, quote_id: str):
    # Implement notification logic
    print(f"New quote {quote_id} for supplier {supplier_id}")

async def notify_status_update(supplier_id: str, buyer_id: str, status: str, description: str):
    # Implement notification logic
    print(f"Status update: {status} - {description}")

async def notify_bl_uploaded(supplier_id: str, buyer_id: str, bl_url: str):
    # Implement notification logic
    print(f"BL uploaded: {bl_url}")
