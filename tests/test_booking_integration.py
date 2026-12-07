
import sqlite3
import tempfile
import unittest
import uuid

from contextlib import closing
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import (
    User,
    Booking,
    TrainingSession,
    SubscriptionPlan,
    UserSubscription,
    LoyaltyAccount,
)

from app.loyalty_service import (
    award_booking_points,
    reverse_booking_points,
)

from app.subscription_service import (
    use_subscription_visit,
    restore_subscription_visit,
)


class TestBookingIntegration(unittest.TestCase):

    def setUp(self):
        # Створюємо тимчасову папку
        self.temp_dir = tempfile.TemporaryDirectory()

        original_db = (
            Path(__file__).resolve().parents[1]
            / "sportspace.db"
        )

        self.assertTrue(
            original_db.exists(),
            "Не знайдено sportspace.db"
        )

        test_db = (
            Path(self.temp_dir.name) / "test_sportspace.db"
        )

        # Копіюємо базу, не змінюючи оригінал
        with closing(
            sqlite3.connect(
                f"file:{original_db.as_posix()}?mode=ro",
                uri=True
            )
        ) as source:
            with closing(sqlite3.connect(test_db)) as target:
                source.backup(target)

        self.engine = create_engine(
            f"sqlite:///{test_db}"
        )

        self.db = Session(self.engine)

        # Створюємо окремого тестового користувача
        user = User(
            full_name="Тестовий користувач",
            email=f"test-{uuid.uuid4().hex}@example.com",
            password_hash="not-a-real-password-hash",
            role="client",
        )

        self.db.add(user)
        self.db.flush()
        self.user = user

        # Беремо наявне тренування
        training = self.db.scalar(
            select(TrainingSession).limit(1)
        )

        self.assertIsNotNone(
            training,
            "У базі немає тренувань"
        )

        # Створюємо тестове бронювання
        booking = Booking(
            user_id=user.id,
            training_session_id=training.id,
            status="confirmed",
        )

        self.db.add(booking)
        self.db.flush()
        self.booking = booking

        # Знаходимо тариф Active
        plan = self.db.scalar(
            select(SubscriptionPlan).where(
                SubscriptionPlan.code == "active"
            )
        )

        self.assertIsNotNone(
            plan,
            "У базі немає абонемента Active"
        )

        now = datetime.now(timezone.utc).replace(
            tzinfo=None
        )

        # Створюємо тестовий активний абонемент
        subscription = UserSubscription(
            user_id=user.id,
            plan_id=plan.id,
            starts_at=now - timedelta(days=1),
            ends_at=now + timedelta(days=29),
            remaining_visits=8,
            price_paid_uah=1800,
            payment_status="simulated",
        )

        self.db.add(subscription)
        self.db.flush()
        self.subscription = subscription


    def tearDown(self):
        # Закриваємо тестову базу
        self.db.rollback()
        self.db.close()
        self.engine.dispose()
        self.temp_dir.cleanup()


    # Тест 1: бонуси нараховуються
    def test_loyalty_points_awarded(self):
        points = award_booking_points(
            self.db,
            self.booking,
            300
        )

        self.assertEqual(points, 15)

        account = self.db.scalar(
            select(LoyaltyAccount).where(
                LoyaltyAccount.user_id == self.user.id
            )
        )

        self.assertEqual(account.points_balance, 15)


    # Тест 2: бонуси повертаються при скасуванні
    def test_loyalty_points_reversed(self):
        award_booking_points(
            self.db,
            self.booking,
            300
        )

        reversed_points = reverse_booking_points(
            self.db,
            self.booking
        )

        self.assertEqual(reversed_points, 15)

        account = self.db.scalar(
            select(LoyaltyAccount).where(
                LoyaltyAccount.user_id == self.user.id
            )
        )

        self.assertEqual(account.points_balance, 0)


    # Тест 3: відвідування списується і повертається
    def test_subscription_visit_restored(self):
        used = use_subscription_visit(
            self.db,
            self.booking
        )

        self.assertTrue(used)
        self.assertEqual(
            self.subscription.remaining_visits,
            7
        )

        restored = restore_subscription_visit(
            self.db,
            self.booking
        )

        self.assertTrue(restored)
        self.assertEqual(
            self.subscription.remaining_visits,
            8
        )

        # Повторне повернення неможливе
        self.assertFalse(
            restore_subscription_visit(
                self.db,
                self.booking
            )
        )


    # Тест 4: забороняємо перевищувати ліміт
    def test_subscription_no_visits_left(self):
        self.subscription.remaining_visits = 0

        with self.assertRaises(HTTPException) as error:
            use_subscription_visit(
                self.db,
                self.booking
            )

        self.assertEqual(
            error.exception.status_code,
            409
        )


if __name__ == "__main__":
    unittest.main()
