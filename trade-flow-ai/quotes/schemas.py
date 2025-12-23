from pydantic import BaseModel, Field, computed_field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class QuoteStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"

class QuoteCreate(BaseModel):
    freight_amount_usd: float = Field(..., gt=0)
    fuel_surcharge: float = Field(0.0, ge=0)
    thc_charges: float = Field(0.0, ge=0)
    documentation_charges: float = Field(0.0, ge=0)
    other_charges: float = Field(0.0, ge=0)
    validity_date: datetime
    transit_time_days: int = Field(..., gt=0)
    free_days_at_destination: int = Field(7, ge=0)
    routing: str
    vessel_name: Optional[str] = None
    voyage_number: Optional[str] = None
    container_type: Optional[str] = None
    container_quantity: int = Field(1, ge=1)
    remarks: Optional[str] = None
    terms_and_conditions: Optional[str] = None
    
    @computed_field
    @property
    def total_amount_usd(self) -> float:
        """Calculate total amount automatically - Pydantic v2 computed field"""
        return (
            self.freight_amount_usd +
            self.fuel_surcharge +
            self.thc_charges +
            self.documentation_charges +
            self.other_charges
        )

class QuoteUpdate(BaseModel):
    status: QuoteStatus
    remarks: Optional[str] = None

class QuoteResponse(BaseModel):
    id: str
    shipment_id: str
    forwarder_id: str
    forwarder_name: str
    forwarder_company: str
    
    freight_amount_usd: float
    fuel_surcharge: float
    thc_charges: float
    documentation_charges: float
    other_charges: float
    total_amount_usd: float
    
    validity_date: datetime
    transit_time_days: int
    free_days_at_destination: int
    
    routing: str
    vessel_name: Optional[str]
    voyage_number: Optional[str]
    container_type: Optional[str]
    container_quantity: int
    
    status: QuoteStatus
    remarks: Optional[str]
    terms_and_conditions: Optional[str]
    
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
