
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.loyalty import get_loyalty_strategy
from app.models import (
    LoyaltyAccount,
    LoyaltyTransaction,
    Booking,
)


# Отримуємо бонусну картку користувача
def get_or_create_account(db: Session, user_id: int):
    account = db.scalar(
        select(LoyaltyAccount).where(
            LoyaltyAccount.user_id == user_id
        )
    )

    if account is None:
        account = LoyaltyAccount(
            user_id=user_id,
            tier="standard",
            points_balance=0,
        )

        db.add(account)
        db.flush()

    return account


# Скільки бонусів залишається нарахованими
# за конкретне бронювання
def get_booking_points(
    db: Session,
    account_id: int,
    booking_id: int,
):
    return db.scalar(
        select(
            func.coalesce(
                func.sum(LoyaltyTransaction.points_change),
                0
            )
        ).where(
            LoyaltyTransaction.loyalty_account_id == account_id,
            LoyaltyTransaction.booking_id == booking_id,
        )
    )


# Нарахування бонусів після бронювання
def award_booking_points(
    db: Session,
    booking: Booking,
    price_uah: int,
):
    account = get_or_create_account(
        db,
        booking.user_id
    )

    existing_points = get_booking_points(
        db,
        account.id,
        booking.id
    )

    # Захист від повторного нарахування
    if existing_points != 0:
        raise ValueError(
            "Booking already has active loyalty points"
        )

    strategy = get_loyalty_strategy(account.tier)

    points = strategy.calculate_points(price_uah)

    account.points_balance += points

    transaction = LoyaltyTransaction(
        loyalty_account_id=account.id,
        booking_id=booking.id,
        points_change=points,
        reason="earned",
    )

    db.add(transaction)
    db.flush()

    return points


# Повернення бонусів при скасуванні
def reverse_booking_points(
    db: Session,
    booking: Booking,
):
    account = get_or_create_account(
        db,
        booking.user_id
    )

    points = get_booking_points(
        db,
        account.id,
        booking.id
    )

    # Старе бронювання без бонусів
    if points == 0:
        return 0

    if points < 0:
        raise ValueError(
            "Invalid loyalty transaction history"
        )

    if account.points_balance < points:
        raise ValueError(
            "Insufficient points to reverse"
        )

    account.points_balance -= points

    transaction = LoyaltyTransaction(
        loyalty_account_id=account.id,
        booking_id=booking.id,
        points_change=-points,
        reason="reversed",
    )

    db.add(transaction)
    db.flush()

    return points
