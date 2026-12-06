
import unittest
from unittest.mock import Mock

from app.observer import (
    SportSpaceEvent,
    NotificationObserver,
    EventPublisher,
)


class TestObserver(unittest.TestCase):

    def setUp(self):
        self.db = Mock()
        self.observer = NotificationObserver()

    # Сповіщення про бронювання
    def test_booking_notification(self):
        event = SportSpaceEvent(
            event_type="booking_created",
            user_id=1,
            subject="Вечірня йога",
        )

        self.observer.update(event, self.db)

        self.db.add.assert_called_once()

        notification = self.db.add.call_args.args[0]

        self.assertEqual(
            notification.kind,
            "booking_created"
        )

        self.assertEqual(notification.user_id, 1)

        self.assertIn(
            "Вечірня йога",
            notification.message
        )

    # Сповіщення про скасування
    def test_cancellation_notification(self):
        event = SportSpaceEvent(
            event_type="booking_cancelled",
            user_id=1,
            subject="Ранкова йога",
        )

        self.observer.update(event, self.db)

        notification = self.db.add.call_args.args[0]

        self.assertEqual(
            notification.kind,
            "booking_cancelled"
        )

    # Сповіщення про абонемент
    def test_subscription_notification(self):
        event = SportSpaceEvent(
            event_type="subscription_purchased",
            user_id=2,
            subject="Active",
        )

        self.observer.update(event, self.db)

        notification = self.db.add.call_args.args[0]

        self.assertIn("Active", notification.message)

    # Невідома подія не створює сповіщення
    def test_unknown_event(self):
        event = SportSpaceEvent(
            event_type="unknown",
            user_id=1,
            subject="Test",
        )

        self.observer.update(event, self.db)

        self.db.add.assert_not_called()

    # Publisher повідомляє спостерігача
    def test_publisher_notifies_observer(self):
        publisher = EventPublisher()
        observer = Mock()

        publisher.subscribe(observer)

        event = SportSpaceEvent(
            event_type="booking_created",
            user_id=1,
            subject="Йога",
        )

        publisher.notify(event, self.db)

        observer.update.assert_called_once_with(
            event,
            self.db
        )


if __name__ == "__main__":
    unittest.main()
