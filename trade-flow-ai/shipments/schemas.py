from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum

class Incoterm(str, Enum):
    FOB = "FOB"
    CIF = "CIF"
    CFR = "CFR"
    EXW = "EXW"
    DAP = "DAP"
    DDP = "DDP"

class CargoType(str, Enum):
    FCL = "FCL"
    LCL = "LCL"
    AIR = "AIR"
    BREAKBULK = "BREAKBULK"

class ShipmentStatus(str, Enum):
    DRAFT = "draft"
    PENDING_QUOTE = "pending_quote"
    QUOTED = "quoted"
    BOOKED = "booked"
    IN_TRANSIT = "in_transit"
    ARRIVED = "arrived"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class ShipmentCreate(BaseModel):
    # Buyer Info
    buyer_email: str
    buyer_name: str
    buyer_company: Optional[str]
    
    # Route
    origin_port: str = Field(..., min_length=3)
    destination_port: str = Field(..., min_length=3)
    incoterm: Incoterm
    cargo_type: CargoType
    container_type: Optional[str] = None  # 20GP, 40HC, etc
    container_qty: int = Field(1, ge=1)
    
    # Goods
    goods_description: str = Field(..., min_length=10)
    hs_code: Optional[str] = None
    gross_weight_kg: float = Field(..., gt=0)
    net_weight_kg: float = Field(..., gt=0)
    volume_cbm: float = Field(..., gt=0)
    total_packages: int = Field(..., gt=0)
    package_type: str
    
    # Timeline
    preferred_etd: datetime
    preferred_eta: Optional[datetime] = None
    
    # Financial
    declared_value_usd: float = Field(..., gt=0)
    insurance_required: bool = False
    
    # Additional
    special_instructions: Optional[str] = None

class ShipmentUpdate(BaseModel):
    status: Optional[ShipmentStatus] = None
    actual_etd: Optional[datetime] = None
    actual_eta: Optional[datetime] = None
    hs_code: Optional[str] = None
    special_instructions: Optional[str] = None

class ShipmentResponse(BaseModel):
    id: str
    shipment_number: str
    supplier_id: str
    buyer_id: Optional[str]
    
    origin_port: str
    destination_port: str
    incoterm: Incoterm
    cargo_type: CargoType
    container_type: Optional[str]
    container_qty: Optional[int]
    
    goods_description: str
    hs_code: Optional[str]
    gross_weight_kg: float
    net_weight_kg: float
    volume_cbm: float
    total_packages: int
    package_type: str
    
    status: ShipmentStatus
    declared_value_usd: float
    insurance_required: bool
    
    preferred_etd: datetime
    preferred_eta: Optional[datetime]
    actual_etd: Optional[datetime]
    actual_eta: Optional[datetime]
    
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
