from sqlalchemy import Column, String, Text, Float, Integer, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from database import Base

class Shipment(Base):
    __tablename__ = "shipments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    shipment_number = Column(String(50), unique=True, index=True)
    supplier_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Basic Info
    origin_port = Column(String(100))
    destination_port = Column(String(100))
    incoterm = Column(Enum('FOB', 'CIF', 'CFR', 'EXW', 'DAP', 'DDP', name='incoterms'))
    cargo_type = Column(Enum('FCL', 'LCL', 'AIR', 'BREAKBULK', name='cargo_types'))
    container_type = Column(String(20))  # 20GP, 40HC, etc
    container_qty = Column(Integer, default=1)
    
    # Goods Details
    goods_description = Column(Text)
    hs_code = Column(String(20))
    gross_weight_kg = Column(Float)
    net_weight_kg = Column(Float)
    volume_cbm = Column(Float)
    total_packages = Column(Integer)
    package_type = Column(String(50))  # Cartons, Pallets, etc
    
    # Timeline
    preferred_etd = Column(DateTime(timezone=True))
    preferred_eta = Column(DateTime(timezone=True))
    actual_etd = Column(DateTime(timezone=True))
    actual_eta = Column(DateTime(timezone=True))
    
    # Status
    status = Column(Enum(
        'draft', 'pending_quote', 'quoted', 'booked', 
        'in_transit', 'arrived', 'delivered', 'cancelled',
        name='shipment_status'
    ), default='draft')
    
    # Financial
    declared_value_usd = Column(Float)
    insurance_required = Column(Boolean, default=False)
    
    # Relationships
    supplier = relationship("User", foreign_keys=[supplier_id])
    buyer = relationship("User", foreign_keys=[buyer_id])
    documents = relationship("Document", back_populates="shipment", cascade="all, delete-orphan")
    quotes = relationship("Quote", back_populates="shipment", cascade="all, delete-orphan")
    tracking_events = relationship("TrackingEvent", back_populates="shipment", cascade="all, delete-orphan")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Metadata
    metadata_ = Column("metadata", JSONB, default=dict)
