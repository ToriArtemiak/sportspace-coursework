
from abc import ABC, abstractmethod


# Спільний інтерфейс тексту повідомлення
class NotificationText(ABC):

    @abstractmethod
    def render(self) -> str:
        pass


# Базовий текст
class PlainNotificationText(NotificationText):

    def __init__(self, message: str):
        self.message = message

    def render(self) -> str:
        return self.message


# Базовий Decorator
class NotificationTextDecorator(NotificationText):

    def __init__(self, wrapped: NotificationText):
        self.wrapped = wrapped

    def render(self) -> str:
        return self.wrapped.render()


# Додає підказку до повідомлення
class HelpfulHintDecorator(NotificationTextDecorator):

    def __init__(
        self,
        wrapped: NotificationText,
        hint: str,
    ):
        super().__init__(wrapped)
        self.hint = hint

    def render(self) -> str:
        return f"{self.wrapped.render()}\n{self.hint}"
