
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.loyalty import get_loyalty_strategy
from app.schemas import LoyaltyAccountRead
from app.models import (
    User,
    LoyaltyAccount,
    LoyaltyTransaction,
    Booking,
    TrainingSession,
    SportsSection,
)
from app.schemas import LoyaltyAccountRead, LoyaltyTransactionRead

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


# Історія бонусних операцій користувача
@router.get(
    "/me/history",
    response_model=list[LoyaltyTransactionRead]
)
def get_my_loyalty_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Знаходимо бонусну картку користувача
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

    # Отримуємо бонусні операції та дані тренувань
    rows = db.execute(
        select(
            LoyaltyTransaction,
            SportsSection.name,
            TrainingSession.session_date,
        )
        .join(
            Booking,
            Booking.id == LoyaltyTransaction.booking_id
        )
        .join(
            TrainingSession,
            TrainingSession.id == Booking.training_session_id
        )
        .join(
            SportsSection,
            SportsSection.id == TrainingSession.section_id
        )
        .where(
            LoyaltyTransaction.loyalty_account_id == account.id
        )
        .order_by(
            LoyaltyTransaction.created_at.desc(),
            LoyaltyTransaction.id.desc()
        )
    ).all()

    # Формуємо відповідь для сайту
    return [
        {
            "id": transaction.id,
            "booking_id": transaction.booking_id,
            "points_change": transaction.points_change,
            "reason": transaction.reason,
            "created_at": transaction.created_at,
            "section_name": section_name,
            "session_date": session_date,
        }
        for transaction, section_name, session_date in rows
    ]
