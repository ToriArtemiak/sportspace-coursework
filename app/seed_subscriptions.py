
from sqlalchemy import select

from app.database import Base, engine, SessionLocal
from app.models import SubscriptionPlan


PLANS = [
    {
        "code": "start",
        "name": "Start",
        "price_uah": 1000,
        "duration_days": 30,
        "visit_limit": 4,
        "description": "4 тренування протягом 30 днів",
    },
    {
        "code": "active",
        "name": "Active",
        "price_uah": 1800,
        "duration_days": 30,
        "visit_limit": 8,
        "description": "8 тренувань протягом 30 днів",
    },
    {
        "code": "unlimited",
        "name": "Unlimited",
        "price_uah": 2800,
        "duration_days": 30,
        "visit_limit": None,
        "description": "Необмежені тренування протягом 30 днів",
    },
]


def seed_subscriptions():
    Base.metadata.create_all(bind=engine)

    created = 0

    with SessionLocal.begin() as db:
        existing_codes = set(
            db.scalars(
                select(SubscriptionPlan.code)
            ).all()
        )

        for plan_data in PLANS:
            if plan_data["code"] not in existing_codes:
                db.add(SubscriptionPlan(**plan_data))
                created += 1

    print(f"Створено нових абонементів: {created}")


if __name__ == "__main__":
    seed_subscriptions()
