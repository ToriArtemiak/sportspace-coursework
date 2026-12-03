
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Booking,
    UserSubscription,
    SubscriptionVisit,
)


def current_utc_time():
    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# Використання одного заняття з абонемента
def use_subscription_visit(
    db: Session,
    booking: Booking,
):
    now = current_utc_time()

    # Перевіряємо, чи заняття вже враховано
    existing = db.scalar(
        select(SubscriptionVisit).where(
            SubscriptionVisit.booking_id == booking.id,
            SubscriptionVisit.restored_at.is_(None)
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Subscription visit already used"
        )

    # Знаходимо чинний абонемент користувача
    subscription = db.scalar(
        select(UserSubscription)
        .where(
            UserSubscription.user_id == booking.user_id,
            UserSubscription.starts_at <= now,
            UserSubscription.ends_at > now,
            UserSubscription.payment_status == "simulated"
        )
        .order_by(UserSubscription.ends_at)
    )

    # Без абонемента звичайне бронювання
    # продовжує працювати як раніше
    if subscription is None:
        return False

    # Для Unlimited кількість занять не обмежена
    if subscription.remaining_visits is not None:

        if subscription.remaining_visits <= 0:
            raise HTTPException(
                status_code=409,
                detail="No subscription visits left"
            )

        subscription.remaining_visits -= 1

    # Зберігаємо використання заняття
    visit = SubscriptionVisit(
        booking_id=booking.id,
        user_subscription_id=subscription.id,
        used_at=now
    )

    db.add(visit)
    db.flush()

    return True


# Повернення заняття після скасування
def restore_subscription_visit(
    db: Session,
    booking: Booking,
):
    visit = db.scalar(
        select(SubscriptionVisit)
        .where(
            SubscriptionVisit.booking_id == booking.id,
            SubscriptionVisit.restored_at.is_(None)
        )
        .order_by(SubscriptionVisit.id.desc())
    )

    # Бронювання не використовувало абонемент
    if visit is None:
        return False

    subscription = db.get(
        UserSubscription,
        visit.user_subscription_id
    )

    if subscription is None:
        raise ValueError(
            "Subscription for visit not found"
        )

    # Повертаємо одне заняття
    if subscription.remaining_visits is not None:
        subscription.remaining_visits += 1

    # Позначаємо, що заняття повернули
    visit.restored_at = current_utc_time()

    db.flush()

    return True
