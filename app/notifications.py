
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User, Notification
from app.schemas import NotificationRead


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"]
)


# Формування відповіді API
def notification_to_dict(notification):
    return {
        "id": notification.id,
        "kind": notification.kind,
        "title": notification.title,
        "message": notification.message,
        "is_read": notification.is_read,
        "created_at": notification.created_at,
    }


# Отримати власні сповіщення
@router.get(
    "",
    response_model=list[NotificationRead]
)
def get_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notifications = db.scalars(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(
            Notification.created_at.desc(),
            Notification.id.desc()
        )
    ).all()

    return [
        notification_to_dict(notification)
        for notification in notifications
    ]


# Позначити сповіщення як прочитане
@router.patch(
    "/{notification_id}/read",
    response_model=NotificationRead
)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id
        )
    )

    if notification is None:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    notification.is_read = True

    db.commit()
    db.refresh(notification)

    return notification_to_dict(notification)
