from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field



class RegisterValidation(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)
    confirm_password: str


class LoginValidation(BaseModel):
    email: EmailStr
    password: str


class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"



class TicketValidation(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=5)
    priority: TicketPriority


class TicketUpdateValidation(BaseModel):
    ticket_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=100)
    description: Optional[str] = None
    priority: TicketPriority


class TicketDeleteValidation(BaseModel):
    ticket_id: int = Field(..., gt=0)




class AdminTicketUpdate(BaseModel):
    ticket_id: int = Field(..., gt=0)
    priority: TicketPriority


class TicketStatusUpdate(BaseModel):
    ticket_id: int = Field(..., gt=0)
    status: TicketStatus


class AssignAgentSchema(BaseModel):
    agent_id: int = Field(..., gt=0)




class CustomerOut(BaseModel):
    id: int
    email: EmailStr
    username: str
    created_at: datetime
