from typing import Optional
from pydantic import BaseModel, Field

class AssetPurchase(BaseModel):
    """How much to buy: `quantity` units (1 if nothing is given), or for coins, shares and funds a dollar
    `amount`, or `max` (all your cash). Fractions only where FRACTIONAL (asset_routes)."""
    asset_id: str
    # allow_inf_nan: JSON's Infinity would pass gt=0 and then break the money maths.
    quantity: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
    amount: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
    max: bool = False
    # The most you agreed to pay in all: a deal that ended meanwhile is refused, never charged at full price.
    max_price: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
