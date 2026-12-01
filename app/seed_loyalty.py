
from sqlalchemy import select

from app.database import Base, engine, SessionLocal
from app.models import User, LoyaltyAccount


def initialize_loyalty():
    Base.metadata.create_all(bind=engine)

    created = 0

    with SessionLocal.begin() as db:
        users = db.scalars(
            select(User)
            .outerjoin(
                LoyaltyAccount,
                LoyaltyAccount.user_id == User.id
            )
            .where(LoyaltyAccount.id.is_(None))
        ).all()

        for user in users:
            account = LoyaltyAccount(
                user_id=user.id,
                tier="standard",
                points_balance=0
            )

            db.add(account)
            created += 1

    print(f"Створено бонусних карток: {created}")


if __name__ == "__main__":
    initialize_loyalty()
