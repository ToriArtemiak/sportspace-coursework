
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

from zoneinfo import ZoneInfo
from sqlalchemy.exc import IntegrityError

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


# Дані для створення нового тренування
class AdminSessionCreate(BaseModel):
    section_id: int
    session_date: date
    start_time: time
    end_time: time


# Відповідь після створення тренування
class AdminSessionRead(BaseModel):
    id: int
    section_id: int
    section_name: str
    session_date: date
    start_time: time
    end_time: time


# Створення тренування адміністратором
@router.post(
    "/sessions",
    response_model=AdminSessionRead,
    status_code=201
)
def create_admin_session(
    data: AdminSessionCreate,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    # Перевіряємо, чи існує спортивна секція
    section = db.get(SportsSection, data.section_id)

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Sports section not found"
        )

    # Час завершення повинен бути пізніше початку
    if data.start_time >= data.end_time:
        raise HTTPException(
            status_code=400,
            detail="End time must be after start time"
        )

    # Не дозволяємо створювати заняття в минулому
    kyiv_tz = ZoneInfo("Europe/Kyiv")

    session_start = datetime.combine(
        data.session_date,
        data.start_time,
        tzinfo=kyiv_tz
    )

    if session_start <= datetime.now(kyiv_tz):
        raise HTTPException(
            status_code=400,
            detail="Training session must be in the future"
        )

    # Перевіряємо, чи немає дубліката
    existing = db.scalar(
        select(TrainingSession).where(
            TrainingSession.section_id == data.section_id,
            TrainingSession.session_date == data.session_date,
            TrainingSession.start_time == data.start_time
        )
    )

    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Training session already exists"
        )

    # Створюємо нове тренування
    training = TrainingSession(
        section_id=data.section_id,
        session_date=data.session_date,
        start_time=data.start_time,
        end_time=data.end_time
    )

    db.add(training)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Training session already exists"
        )

    db.refresh(training)

    return AdminSessionRead(
        id=training.id,
        section_id=training.section_id,
        section_name=section.name,
        session_date=training.session_date,
        start_time=training.start_time,
        end_time=training.end_time
    )


# Редагування тренування адміністратором
@router.put(
    "/sessions/{session_id}",
    response_model=AdminSessionRead
)
def update_admin_session(
    session_id: int,
    data: AdminSessionCreate,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    # Знаходимо тренування
    training = db.get(TrainingSession, session_id)

    if training is None:
        raise HTTPException(
            status_code=404,
            detail="Training session not found"
        )

    # Не змінюємо заняття, до яких уже є бронювання
    existing_booking = db.scalar(
        select(Booking.id)
        .where(Booking.training_session_id == session_id)
        .limit(1)
    )

    if existing_booking is not None:
        raise HTTPException(
            status_code=409,
            detail="Cannot edit session with bookings"
        )

    # Перевіряємо спортивну секцію
    section = db.get(SportsSection, data.section_id)

    if section is None:
        raise HTTPException(
            status_code=404,
            detail="Sports section not found"
        )

    # Перевіряємо час
    if data.start_time >= data.end_time:
        raise HTTPException(
            status_code=400,
            detail="End time must be after start time"
        )

    # Перевіряємо дату
    kyiv_tz = ZoneInfo("Europe/Kyiv")

    session_start = datetime.combine(
        data.session_date,
        data.start_time,
        tzinfo=kyiv_tz
    )

    if session_start <= datetime.now(kyiv_tz):
        raise HTTPException(
            status_code=400,
            detail="Training session must be in the future"
        )

    # Не дозволяємо створити дублікат
    duplicate = db.scalar(
        select(TrainingSession).where(
            TrainingSession.section_id == data.section_id,
            TrainingSession.session_date == data.session_date,
            TrainingSession.start_time == data.start_time,
            TrainingSession.id != session_id
        )
    )

    if duplicate is not None:
        raise HTTPException(
            status_code=409,
            detail="Training session already exists"
        )

    # Оновлюємо інформацію
    training.section_id = data.section_id
    training.session_date = data.session_date
    training.start_time = data.start_time
    training.end_time = data.end_time

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Training session already exists"
        )

    db.refresh(training)

    return AdminSessionRead(
        id=training.id,
        section_id=training.section_id,
        section_name=section.name,
        session_date=training.session_date,
        start_time=training.start_time,
        end_time=training.end_time
    )


# Список тренувань, доступних для редагування
@router.get(
    "/sessions",
    response_model=list[AdminSessionRead]
)
def get_editable_sessions(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(ZoneInfo("Europe/Kyiv"))

    # Перевіряємо, чи має тренування бронювання
    has_bookings = (
        select(Booking.id)
        .where(
            Booking.training_session_id == TrainingSession.id
        )
        .exists()
    )

    # Показуємо тільки майбутні заняття без бронювань
    sessions = db.scalars(
        select(TrainingSession)
        .where(
            (
                (TrainingSession.session_date > now.date())
                |
                (
                    (TrainingSession.session_date == now.date())
                    &
                    (TrainingSession.start_time > now.time())
                )
            ),
            ~has_bookings
        )
        .order_by(
            TrainingSession.session_date,
            TrainingSession.start_time
        )
        .limit(100)
    ).all()

    return [
        AdminSessionRead(
            id=session.id,
            section_id=session.section_id,
            section_name=session.section.name,
            session_date=session.session_date,
            start_time=session.start_time,
            end_time=session.end_time
        )
        for session in sessions
    ]
