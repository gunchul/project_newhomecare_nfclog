"""Database models using SQLAlchemy ORM"""
from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, DECIMAL, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Worker(Base):
    """Worker model"""
    __tablename__ = "workers"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    phones = relationship("WorkerPhone", back_populates="worker", cascade="all, delete-orphan")
    visits = relationship("Visit", back_populates="worker")


class WorkerPhone(Base):
    """Worker phone number model"""
    __tablename__ = "worker_phones"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="CASCADE"), nullable=False, index=True)
    phone_number = Column(String(20), unique=True, nullable=False, index=True)
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    worker = relationship("Worker", back_populates="phones")


class Client(Base):
    """Client model"""
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    address = Column(Text)
    contact_phone = Column(String(20))
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    nfc_tags = relationship("NFCTag", back_populates="client", cascade="all, delete-orphan")
    visits = relationship("Visit", back_populates="client")


class NFCTag(Base):
    """NFC Tag model (NTAG 424 DNA)"""
    __tablename__ = "nfc_tags"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    tag_uid = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    picc_data = Column(String(255))
    aes_key = Column(String(64), nullable=False)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = relationship("Client", back_populates="nfc_tags")


class Visit(Base):
    """Visit/Clock-in record model"""
    __tablename__ = "visits"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    worker_id = Column(Integer, ForeignKey("workers.id", ondelete="SET NULL"), index=True)
    phone_number = Column(String(20), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    tag_uid = Column(String(64), nullable=False, index=True)
    visited_at = Column(DateTime, default=datetime.utcnow, index=True)
    latitude = Column(DECIMAL(10, 8), nullable=False)
    longitude = Column(DECIMAL(11, 8), nullable=False)
    user_agent = Column(Text)
    cmac_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    worker = relationship("Worker", back_populates="visits")
    client = relationship("Client", back_populates="visits")
