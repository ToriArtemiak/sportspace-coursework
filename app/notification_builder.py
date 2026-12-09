
from app.models import Notification


# Builder — покрокове створення сповіщення
class NotificationBuilder:

    def __init__(self):
        self._user_id = None
        self._kind = None
        self._title = None
        self._message = None

    def for_user(self, user_id: int):
        self._user_id = user_id
        return self

    def with_kind(self, kind: str):
        self._kind = kind
        return self

    def with_title(self, title: str):
        self._title = title
        return self

    def with_message(self, message: str):
        self._message = message
        return self

    def build(self) -> Notification:
        if (
            self._user_id is None
            or self._kind is None
            or self._title is None
            or self._message is None
        ):
            raise ValueError("Notification is incomplete")

        return Notification(
            user_id=self._user_id,
            kind=self._kind,
            title=self._title,
            message=self._message,
            is_read=False,
        )
