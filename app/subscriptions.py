
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SubscriptionPlan
from app.schemas import SubscriptionPlanRead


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
