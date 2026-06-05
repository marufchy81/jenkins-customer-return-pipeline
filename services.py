"""
Return Policy Business Logic
Centralises all return-window, eligibility, and refund calculations.
"""

from datetime import datetime, timedelta
from typing import Tuple
import uuid
import logging

from app.schemas import (
    ProductCategory,
    ReturnReason,
    ReturnStatus,
    EligibilityCheckRequest,
    EligibilityResponse,
    ReturnRequest,
    ReturnResponse,
    PolicyResponse,
)
from app.config import settings

logger = logging.getLogger(__name__)

# ── Policy definitions ─────────────────────────────────────────────────────────

POLICY_DATA: dict[ProductCategory, dict] = {
    ProductCategory.STANDARD: {
        "return_window_days": settings.STANDARD_RETURN_WINDOW,
        "conditions": [
            "Item must be in original, unused condition",
            "Original packaging required",
            "Receipt or proof of purchase required",
        ],
        "eligible_refund_methods": ["original_payment_method", "store_credit"],
        "non_returnable_conditions": [
            "Items showing signs of use or damage caused by customer",
            "Items returned after the return window",
        ],
    },
    ProductCategory.ELECTRONICS: {
        "return_window_days": settings.ELECTRONICS_RETURN_WINDOW,
        "conditions": [
            "All accessories and original packaging must be included",
            "Software must be unopened / unregistered",
            "Device must be factory-reset before return",
        ],
        "eligible_refund_methods": ["original_payment_method", "store_credit"],
        "non_returnable_conditions": [
            "Activated or registered software",
            "Items with physical damage caused by customer",
            "Items returned after the 15-day window",
        ],
    },
    ProductCategory.APPAREL: {
        "return_window_days": settings.APPAREL_RETURN_WINDOW,
        "conditions": [
            "Items must be unworn and unwashed",
            "Original tags must be attached",
            "Footwear must be returned in original box",
        ],
        "eligible_refund_methods": ["original_payment_method", "store_credit", "exchange"],
        "non_returnable_conditions": [
            "Worn, washed, or altered items",
            "Swimwear and undergarments (hygiene policy)",
            "Items returned after 60 days",
        ],
    },
    ProductCategory.PERISHABLE: {
        "return_window_days": 0,
        "conditions": [],
        "eligible_refund_methods": [],
        "non_returnable_conditions": [
            "All perishable items are final sale",
            "Contact support for defective/damaged perishable items",
        ],
    },
}

# Restocking fee by category (percentage of order amount)
RESTOCKING_FEES: dict[ProductCategory, float] = {
    ProductCategory.STANDARD: 0.0,
    ProductCategory.ELECTRONICS: 0.15,
    ProductCategory.APPAREL: 0.0,
    ProductCategory.PERISHABLE: 1.0,  # no refund
}

# Reasons that waive restocking fees
WAIVED_FEE_REASONS = {ReturnReason.DEFECTIVE, ReturnReason.DAMAGED_IN_SHIPPING, ReturnReason.WRONG_ITEM}


# ── Service functions ──────────────────────────────────────────────────────────

def get_policy(category: ProductCategory) -> PolicyResponse:
    """Return the policy document for a given product category."""
    data = POLICY_DATA[category]
    return PolicyResponse(
        category=category,
        return_window_days=data["return_window_days"],
        conditions=data["conditions"],
        eligible_refund_methods=data["eligible_refund_methods"],
        non_returnable_conditions=data["non_returnable_conditions"],
    )


def check_eligibility(req: EligibilityCheckRequest) -> EligibilityResponse:
    """Determine if an order is eligible for a return."""
    days_since = (datetime.utcnow() - req.purchase_date.replace(tzinfo=None)).days
    window = POLICY_DATA[req.category]["return_window_days"]

    if req.category == ProductCategory.PERISHABLE:
        return EligibilityResponse(
            order_id=req.order_id,
            eligible=False,
            reason="Perishable items are non-returnable. Contact support for damaged goods.",
            days_since_purchase=days_since,
            return_window_days=0,
        )

    if days_since > window:
        return EligibilityResponse(
            order_id=req.order_id,
            eligible=False,
            reason=f"Return window of {window} days has expired ({days_since} days since purchase).",
            days_since_purchase=days_since,
            return_window_days=window,
        )

    refund_methods = POLICY_DATA[req.category]["eligible_refund_methods"]
    return EligibilityResponse(
        order_id=req.order_id,
        eligible=True,
        reason=f"Order is within the {window}-day return window.",
        days_since_purchase=days_since,
        return_window_days=window,
        refund_method=", ".join(refund_methods),
    )


def process_return(req: ReturnRequest) -> ReturnResponse:
    """Process a return request and compute refund details."""
    return_id = f"RET-{uuid.uuid4().hex[:10].upper()}"
    now = datetime.utcnow()

    days_since = (now - req.purchase_date.replace(tzinfo=None)).days
    window = POLICY_DATA[req.category]["return_window_days"]

    # Eligibility gate
    if req.category == ProductCategory.PERISHABLE:
        logger.warning(f"Rejected return {return_id}: perishable item")
        return ReturnResponse(
            return_id=return_id,
            order_id=req.order_id,
            customer_id=req.customer_id,
            status=ReturnStatus.REJECTED,
            approved=False,
            message="Perishable items are not eligible for returns. Please contact customer support.",
            created_at=now,
        )

    if days_since > window:
        logger.warning(f"Rejected return {return_id}: outside return window ({days_since}d > {window}d)")
        return ReturnResponse(
            return_id=return_id,
            order_id=req.order_id,
            customer_id=req.customer_id,
            status=ReturnStatus.REJECTED,
            approved=False,
            message=f"Return window of {window} days has expired. Your order was placed {days_since} days ago.",
            created_at=now,
        )

    # Compute refund
    restocking_fee_pct = 0.0 if req.reason in WAIVED_FEE_REASONS else RESTOCKING_FEES[req.category]
    gross_refund = req.order_amount * req.quantity
    net_refund = gross_refund * (1 - restocking_fee_pct)

    logger.info(
        f"Approved return {return_id} | order={req.order_id} | "
        f"category={req.category} | refund={net_refund:.2f}"
    )

    return ReturnResponse(
        return_id=return_id,
        order_id=req.order_id,
        customer_id=req.customer_id,
        status=ReturnStatus.APPROVED,
        approved=True,
        message=(
            f"Return approved. "
            + (f"A {int(restocking_fee_pct * 100)}% restocking fee applies. " if restocking_fee_pct else "")
            + f"Refund of ${net_refund:.2f} will be processed within {settings.REFUND_PROCESSING_DAYS} business days."
        ),
        estimated_refund_amount=round(net_refund, 2),
        estimated_processing_days=settings.REFUND_PROCESSING_DAYS,
        created_at=now,
    )
