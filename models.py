"""Pydantic models for request/response schemas"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ClockinRequest(BaseModel):
    """Request model for clock-in submission"""
    phone_number: str = Field(..., description="Worker phone number (Australian format)")
    latitude: float = Field(..., description="GPS latitude")
    longitude: float = Field(..., description="GPS longitude")
    user_agent: Optional[str] = Field(None, description="Browser user agent")


class ClockinResponse(BaseModel):
    """Response model for successful clock-in"""
    success: bool
    message: str
    visit_id: int
    worker_name: str
    client_name: str
    visited_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    error: str
    details: Optional[str] = None


class WorkerResponse(BaseModel):
    """Worker response model"""
    id: int
    name: str
    phones: list[str]
    
    model_config = ConfigDict(from_attributes=True)


class ClientResponse(BaseModel):
    """Client response model"""
    id: int
    client_id: str
    name: str
    address: Optional[str]
    
    model_config = ConfigDict(from_attributes=True)


class VisitResponse(BaseModel):
    """Visit response model"""
    id: int
    worker_name: Optional[str]
    phone_number: str
    client_name: str
    visited_at: datetime
    latitude: float
    longitude: float
    cmac_verified: bool
    
    model_config = ConfigDict(from_attributes=True)
