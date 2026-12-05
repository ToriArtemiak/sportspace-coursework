
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import get_db
from app.models import (
    User,
    SportsSection,
    TrainingSession,
    Booking,
)


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"]
)


# Перевірка прав адміністратора
def get_admin_user(
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return current_user


# Схема статистики
class AdminStats(BaseModel):
    total_users: int
    total_sections: int
    total_sessions: int
    confirmed_bookings: int
    cancelled_bookings: int


# Схема бронювання для адміністратора
class AdminBookingRead(BaseModel):
    id: int
    client_name: str
    client_email: str
    section_name: str
    session_date: date
    start_time: time
    end_time: time
    status: str
    created_at: datetime


# Загальна статистика SportSpace
@router.get(
    "/stats",
    response_model=AdminStats
)
def get_admin_stats(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    total_users = db.scalar(
        select(func.count()).select_from(User)
    )

    total_sections = db.scalar(
        select(func.count()).select_from(SportsSection)
    )

    total_sessions = db.scalar(
        select(func.count()).select_from(TrainingSession)
    )

    confirmed_bookings = db.scalar(
        select(func.count())
        .select_from(Booking)
        .where(Booking.status == "confirmed")
    )

    cancelled_bookings = db.scalar(
        select(func.count())
        .select_from(Booking)
        .where(Booking.status == "cancelled")
    )

    return AdminStats(
        total_users=total_users,
        total_sections=total_sections,
        total_sessions=total_sessions,
        confirmed_bookings=confirmed_bookings,
        cancelled_bookings=cancelled_bookings,
    )


# Перегляд бронювань усіх користувачів
@router.get(
    "/bookings",
    response_model=list[AdminBookingRead]
)
def get_all_bookings(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    bookings = db.scalars(
        select(Booking)
        .options(
            joinedload(Booking.user),
            joinedload(
                Booking.training_session
            ).joinedload(TrainingSession.section)
        )
        .order_by(Booking.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        AdminBookingRead(
            id=booking.id,
            client_name=booking.user.full_name,
            client_email=booking.user.email,
            section_name=booking.training_session.section.name,
            session_date=booking.training_session.session_date,
            start_time=booking.training_session.start_time,
            end_time=booking.training_session.end_time,
            status=booking.status,
            created_at=booking.created_at,
        )
        for booking in bookings
    ]
