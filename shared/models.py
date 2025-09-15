# shared/models.py
from sqlalchemy import Column, Integer, String, Float, JSON, DateTime, ForeignKey
from sqlalchemy.sql import func
from .db import Base

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String, unique=True, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="INR")
    sender = Column(String)
    metadata = Column(JSON, default={})
    status = Column(String, default="received")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class SplitSuggestion(Base):
    __tablename__ = "split_suggestions"
    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id"))
    suggestion = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class DistributionRecord(Base):
    __tablename__ = "distributions"
    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id"))
    recipient = Column(String)
    amount = Column(Float)
    status = Column(String, default="pending")
    tx_reference = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
