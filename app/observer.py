
from abc import ABC, abstractmethod
from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.models import Notification


# Подія, яка відбулася в системі
@dataclass(frozen=True)
class SportSpaceEvent:
    event_type: str
    user_id: int
    subject: str


# Спільний інтерфейс спостерігачів
class EventObserver(ABC):

    @abstractmethod
    def update(
        self,
        event: SportSpaceEvent,
        db: Session,
    ) -> None:
        pass


# Спостерігач, що створює сповіщення
class NotificationObserver(EventObserver):

    def update(
        self,
        event: SportSpaceEvent,
        db: Session,
    ) -> None:

        messages = {
            "booking_created": (
                "Бронювання підтверджено",
                f"Ви забронювали тренування «{event.subject}».",
            ),

            "booking_cancelled": (
                "Бронювання скасовано",
                f"Ви скасували тренування «{event.subject}».",
            ),

            "subscription_purchased": (
                "Абонемент активовано",
                f"Ваш абонемент «{event.subject}» активовано.",
            ),
        }

        # Обробляємо тільки підтримувані події
        if event.event_type not in messages:
            return

        title, message = messages[event.event_type]

        notification = Notification(
            user_id=event.user_id,
            kind=event.event_type,
            title=title,
            message=message,
            is_read=False,
        )

        # Додаємо повідомлення до транзакції
        # commit виконує основна функція
        db.add(notification)


# Клас, який повідомляє спостерігачів
class EventPublisher:

    def __init__(self):
        self._observers = []

    def subscribe(self, observer: EventObserver):
        self._observers.append(observer)

    def notify(
        self,
        event: SportSpaceEvent,
        db: Session,
    ):
        for observer in self._observers:
            observer.update(event, db)


# Створюємо видавця подій
event_publisher = EventPublisher()

# Підписуємо спостерігача
event_publisher.subscribe(NotificationObserver())
