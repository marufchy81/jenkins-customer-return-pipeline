from fastapi import APIRouter, Path
from app.schemas import PolicyResponse, ProductCategory
from app import services

router = APIRouter()


@router.get(
    "/{category}",
    response_model=PolicyResponse,
    summary="Get Return Policy by Category",
)
async def get_policy(
    category: ProductCategory = Path(..., description="Product category"),
):
    """
    Retrieve the full return policy for a given product category.

    - **standard**: General merchandise (30-day window)
    - **electronics**: Electronics & gadgets (15-day window)
    - **apparel**: Clothing & footwear (60-day window)
    - **perishable**: Food & consumables (non-returnable)
    """
    return services.get_policy(category)


@router.get(
    "/",
    summary="List All Policies",
    response_model=list[PolicyResponse],
)
async def list_policies():
    """Return policies for all product categories."""
    return [services.get_policy(cat) for cat in ProductCategory]
