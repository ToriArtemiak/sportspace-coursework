
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.loyalty import get_loyalty_strategy
from app.models import User, LoyaltyAccount
from app.schemas import LoyaltyAccountRead


router = APIRouter(
    prefix="/api/loyalty",
    tags=["Loyalty"]
)


@router.get("/me", response_model=LoyaltyAccountRead)
def get_my_loyalty(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    account = db.scalar(
        select(LoyaltyAccount).where(
            LoyaltyAccount.user_id == current_user.id
        )
    )

    if account is None:
        raise HTTPException(
            status_code=404,
            detail="Loyalty account not found"
        )

    strategy = get_loyalty_strategy(account.tier)

    return {
        "tier": account.tier,
        "points_balance": account.points_balance,
        "bonus_percent": strategy.calculate_points(100),
        "includes_pool": strategy.includes_pool()
    }
