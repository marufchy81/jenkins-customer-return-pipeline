from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from datetime import datetime
from enum import Enum
import uuid


class ProductCategory(str, Enum):
    ELECTRONICS = "electronics"
    APPAREL = "apparel"
    STANDARD = "standard"
    PERISHABLE = "perishable"


class ReturnReason(str, Enum):
    DEFECTIVE = "defective"
    WRONG_ITEM = "wrong_item"
    NOT_AS_DESCRIBED = "not_as_described"
    CHANGED_MIND = "changed_mind"
    DAMAGED_IN_SHIPPING = "damaged_in_shipping"
    OTHER = "other"


class ReturnStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PROCESSING = "processing"
    COMPLETED = "completed"


# ── Request Schemas ────────────────────────────────────────────────────────────

class EligibilityCheckRequest(BaseModel):
    order_id: str = Field(..., example="ORD-20240101-001")
    product_id: str = Field(..., example="PROD-12345")
    category: ProductCategory = Field(..., example="electronics")
    purchase_date: datetime = Field(..., example="2024-01-01T00:00:00")

    @validator("purchase_date")
    def purchase_date_not_future(cls, v):
        if v > datetime.utcnow():
            raise ValueError("Purchase date cannot be in the future")
        return v


class ReturnRequest(BaseModel):
    order_id: str = Field(..., example="ORD-20240101-001")
    customer_id: str = Field(..., example="CUST-98765")
    product_id: str = Field(..., example="PROD-12345")
    category: ProductCategory
    purchase_date: datetime
    reason: ReturnReason
    description: Optional[str] = Field(None, max_length=500)
    quantity: int = Field(1, ge=1, le=100)
    order_amount: float = Field(..., gt=0, example=199.99)


# ── Response Schemas ───────────────────────────────────────────────────────────

class EligibilityResponse(BaseModel):
    order_id: str
    eligible: bool
    reason: str
    days_since_purchase: int
    return_window_days: int
    refund_method: Optional[str] = None


class ReturnResponse(BaseModel):
    return_id: str
    order_id: str
    customer_id: str
    status: ReturnStatus
    approved: bool
    message: str
    estimated_refund_amount: Optional[float] = None
    estimated_processing_days: Optional[int] = None
    created_at: datetime


class PolicyResponse(BaseModel):
    category: ProductCategory
    return_window_days: int
    conditions: list[str]
    eligible_refund_methods: list[str]
    non_returnable_conditions: list[str]


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime
    environment: str
