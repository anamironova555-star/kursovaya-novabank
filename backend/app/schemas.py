from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict

# --- Auth & Users ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=64)
    full_name: str = Field(..., min_length=3, max_length=150)
    phone: str = Field(..., min_length=10, max_length=20)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    phone: str
    role: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

# --- Accounts ---
class AccountCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=100)
    currency_code: str = Field(default="RUB", pattern="^(RUB|USD|EUR)$")
    initial_deposit: Decimal = Field(default=Decimal("1000.00"), ge=0, le=1000000)

class AccountUpdate(BaseModel):
    title: str = Field(..., min_length=2, max_length=100)

class AccountStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(active|blocked|closed)$")

class AccountOut(BaseModel):
    id: int
    account_number: str
    user_id: int
    currency_code: str
    title: str
    balance: Decimal
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Transactions ---
class TransferCreate(BaseModel):
    from_account_id: int
    to_account_number: str = Field(..., min_length=10, max_length=20)
    amount: Decimal = Field(..., gt=0, le=10000000)
    description: Optional[str] = Field(default="Перевод средств", max_length=255)

class TransactionOut(BaseModel):
    id: int
    from_account_id: Optional[int]
    to_account_id: Optional[int]
    amount: Decimal
    description: Optional[str]
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

# --- Support Tickets ---
class TicketCreate(BaseModel):
    subject: str = Field(..., min_length=3, max_length=150)
    message: str = Field(..., min_length=5, max_length=2000)

class TicketUpdate(BaseModel):
    subject: Optional[str] = Field(None, min_length=3, max_length=150)
    message: Optional[str] = Field(None, min_length=5, max_length=2000)

class TicketAdminReply(BaseModel):
    status: str = Field(..., pattern="^(open|in_progress|resolved|rejected)$")
    admin_reply: str = Field(..., min_length=2, max_length=2000)

class TicketOut(BaseModel):
    id: int
    user_id: int
    assigned_admin_id: Optional[int]
    subject: str
    message: str
    admin_reply: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
