from sqlalchemy import Column, String, Text, DateTime, Enum, ForeignKey, Integer, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from database import Base

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    shipment_id = Column(UUID(as_uuid=True), ForeignKey("shipments.id"), nullable=False)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Document Info
    type = Column(Enum(
        'invoice', 'packing_list', 'commercial_invoice',
        'certificate_of_origin', 'bill_of_lading', 'house_bl',
        'master_bl', 'telex_release', 'other',
        name='document_types'
    ), nullable=False)
    
    file_name = Column(String(255))
    file_url = Column(String(500))
    file_size = Column(Integer)  # in bytes
    mime_type = Column(String(100))
    
    # Extraction Data
    extracted_data = Column(JSONB)  # Raw AI extraction
    confidence_score = Column(Float, default=0.0)
    extraction_method = Column(String(50))  # gemini_pro, ocr, etc
    needs_review = Column(Boolean, default=True)
    
    # Metadata
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    shipment = relationship("Shipment", back_populates="documents")
    uploader = relationship("User")
    extraction_job = relationship("ExtractionJob", uselist=False, back_populates="document")

class ExtractionJob(Base):
    __tablename__ = "extraction_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), unique=True)
    
    status = Column(Enum(
        'pending', 'processing', 'completed', 'failed',
        name='extraction_status'
    ), default='pending')
    
    attempts = Column(Integer, default=0)
    error_message = Column(Text)
    
    # AI Model Info
    model_used = Column(String(50))
    processing_time_ms = Column(Integer)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="extraction_job")
