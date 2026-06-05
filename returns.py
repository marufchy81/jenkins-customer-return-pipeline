from fastapi import APIRouter
from app.schemas import (
    EligibilityCheckRequest,
    EligibilityResponse,
    ReturnRequest,
    ReturnResponse,
)
from app import services

router = APIRouter()


@router.post(
    "/eligibility",
    response_model=EligibilityResponse,
    summary="Check Return Eligibility",
)
async def check_eligibility(req: EligibilityCheckRequest):
    """
    Check whether an order is within its return window before submitting a formal request.

    Returns eligibility status, days remaining, and available refund methods.
    """
    return services.check_eligibility(req)


@router.post(
    "/request",
    response_model=ReturnResponse,
    status_code=201,
    summary="Submit Return Request",
)
async def submit_return(req: ReturnRequest):
    """
    Submit a new return request for processing.

    The service will:
    1. Validate return eligibility based on category and purchase date
    2. Apply any applicable restocking fees
    3. Calculate the estimated refund amount
    4. Return an approval or rejection with full details
    """
    return services.process_return(req)
