
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SubscriptionPlan
from app.schemas import SubscriptionPlanRead


from datetime import datetime, timedelta, timezone

from app.auth import get_current_user
from app.models import User, UserSubscription
from app.schemas import (
    SubscriptionPurchaseRequest,
    UserSubscriptionRead,
)

from app.observer import (
    SportSpaceEvent,
    event_publisher,
)

# Маршрути для роботи з абонементами
router = APIRouter(
    prefix="/api/subscriptions",
    tags=["Subscriptions"]
)


# Перетворення даних із бази на відповідь API
def plan_to_dict(plan: SubscriptionPlan):
    return {
        "id": plan.id,
        "code": plan.code,
        "name": plan.name,
        "price_uah": plan.price_uah,
        "duration_days": plan.duration_days,
        "visit_limit": plan.visit_limit,
        "description": plan.description,
        "is_active": plan.is_active,
    }


# Отримання всіх доступних абонементів
@router.get(
    "/plans",
    response_model=list[SubscriptionPlanRead]
)
def get_subscription_plans(
    db: Session = Depends(get_db)
):
    plans = db.scalars(
        select(SubscriptionPlan)
        .where(SubscriptionPlan.is_active.is_(True))
        .order_by(SubscriptionPlan.price_uah)
    ).all()

    return [plan_to_dict(plan) for plan in plans]


# Отримання конкретного абонементу
@router.get(
    "/plans/{code}",
    response_model=SubscriptionPlanRead
)
def get_subscription_plan(
    code: str,
    db: Session = Depends(get_db)
):
    plan = db.scalar(
        select(SubscriptionPlan).where(
            SubscriptionPlan.code == code,
            SubscriptionPlan.is_active.is_(True)
        )
    )

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found"
        )

    return plan_to_dict(plan)


# Перетворення придбаного абонемента на відповідь API
def subscription_to_dict(subscription, plan):
    return {
        "id": subscription.id,
        "plan_code": plan.code,
        "plan_name": plan.name,
        "starts_at": subscription.starts_at,
        "ends_at": subscription.ends_at,
        "remaining_visits": subscription.remaining_visits,
        "price_paid_uah": subscription.price_paid_uah,
        "payment_status": subscription.payment_status,
    }


# Придбання абонемента (імітація оплати)
@router.post(
    "/purchase",
    response_model=UserSubscriptionRead,
    status_code=201
)
def purchase_subscription(
    data: SubscriptionPurchaseRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Знаходимо обраний тариф
    plan = db.scalar(
        select(SubscriptionPlan).where(
            SubscriptionPlan.code == data.code,
            SubscriptionPlan.is_active.is_(True)
        )
    )

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="Subscription plan not found"
        )

    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    # Перевіряємо, чи вже є активний абонемент
    existing = db.scalar(
        select(UserSubscription).where(
            UserSubscription.user_id == current_user.id,
            UserSubscription.ends_at > now
        )
    )

    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="You already have an active subscription"
        )

    # Створюємо придбаний абонемент
    subscription = UserSubscription(
        user_id=current_user.id,
        plan_id=plan.id,
        starts_at=now,
        ends_at=now + timedelta(
            days=plan.duration_days
        ),
        remaining_visits=plan.visit_limit,
        price_paid_uah=plan.price_uah,
        payment_status="simulated",
    )

    db.add(subscription)

    # Створюємо сповіщення про придбання
    event_publisher.notify(
        SportSpaceEvent(
            event_type="subscription_purchased",
            user_id=current_user.id,
            subject=plan.name,
        ),
        db,
    )

    db.commit()
    db.refresh(subscription)

    return subscription_to_dict(subscription, plan)


# Перегляд активного абонемента користувача
@router.get(
    "/my/active",
    response_model=UserSubscriptionRead | None
)
def get_my_active_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    subscription = db.scalar(
        select(UserSubscription)
        .where(
            UserSubscription.user_id == current_user.id,
            UserSubscription.ends_at > now
        )
        .order_by(UserSubscription.ends_at.desc())
    )

    if subscription is None:
        return None

    plan = db.get(
        SubscriptionPlan,
        subscription.plan_id
    )

    return subscription_to_dict(subscription, plan)
