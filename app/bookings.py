
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, or_, and_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.database import SessionLocal, get_db
from app.models import (
    User,
    Booking,
    TrainingSession,
    SportsSection,
)
from app.schemas import (
    TrainingSessionRead,
    BookingCreate,
    BookingRead,
)

from app.loyalty_service import (
    award_booking_points,
    reverse_booking_points,
)

from app.subscription_service import (
    use_subscription_visit,
    restore_subscription_visit,
)

from app.observer import (
    SportSpaceEvent,
    event_publisher,
)

router = APIRouter(
    prefix="/api",
    tags=["Bookings"]
)

LOCAL_TIMEZONE = ZoneInfo("Europe/Kyiv")


# Формуємо інформацію про заняття
def session_response(training, booked_places):
    section = training.section

    return {
        "id": training.id,
        "section_id": training.section_id,
        "section_name": section.name,
        "sport_type": section.sport_type,
        "trainer_name": section.trainer.full_name,
        "hall_name": section.hall.name,
        "session_date": training.session_date,
        "start_time": training.start_time,
        "end_time": training.end_time,
        "capacity": section.capacity,
        "booked_places": booked_places,
        "available_places": max(
            0, section.capacity - booked_places
        ),
        "price_uah": section.price_uah,
    }


# Формуємо інформацію про бронювання
def booking_response(booking):
    training = booking.training_session

    return {
        "id": booking.id,
        "training_session_id": training.id,
        "status": booking.status,
        "created_at": booking.created_at,
        "section_name": training.section.name,
        "session_date": training.session_date,
        "start_time": training.start_time,
        "end_time": training.end_time,
        "price_uah": training.section.price_uah,
    }


# Перевіряємо, чи заняття ще не почалося
def check_future_session(training):
    starts_at = datetime.combine(
        training.session_date,
        training.start_time,
        tzinfo=LOCAL_TIMEZONE,
    )

    if starts_at <= datetime.now(LOCAL_TIMEZONE):
        raise HTTPException(
            status_code=400,
            detail="This training session has already started",
        )


# 1. Перегляд розкладу
@router.get(
    "/schedule",
    response_model=list[TrainingSessionRead],
)
def get_schedule(db: Session = Depends(get_db)):

    now = datetime.now(LOCAL_TIMEZONE)

    # Рахуємо тільки підтверджені бронювання
    booked_count = (
        select(func.count(Booking.id))
        .where(
            Booking.training_session_id == TrainingSession.id,
            Booking.status == "confirmed",
        )
        .correlate(TrainingSession)
        .scalar_subquery()
    )

    statement = (
        select(
            TrainingSession,
            booked_count.label("booked_places"),
        )
        .options(
            joinedload(TrainingSession.section)
            .joinedload(SportsSection.hall),
            joinedload(TrainingSession.section)
            .joinedload(SportsSection.trainer),
        )
        .where(
            TrainingSession.section.has(
                SportsSection.is_active.is_(True)
            ),
            or_(
                TrainingSession.session_date > now.date(),
                and_(
                    TrainingSession.session_date == now.date(),
                    TrainingSession.start_time > now.time(),
                ),
            )
        )
        .order_by(
            TrainingSession.session_date,
            TrainingSession.start_time,
        )
    )

    rows = db.execute(statement).all()

    return [
        session_response(training, count)
        for training, count in rows
    ]


# 2. Створення бронювання
@router.post(
    "/bookings",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    data: BookingCreate,
    current_user: User = Depends(get_current_user),
):

    with SessionLocal() as db:
        try:
            # Блокуємо паралельні записи в SQLite
            # на час перевірки доступних місць
            db.connection().exec_driver_sql(
                "BEGIN IMMEDIATE"
            )

            training = db.get(
                TrainingSession,
                data.training_session_id,
            )

            if training is None:
                raise HTTPException(
                    status_code=404,
                    detail="Training session not found",
                )
            # Забороняємо бронювання архівованих секцій
            if not training.section.is_active:
                raise HTTPException(
                    status_code=409,
                    detail="This sports section is archived",
                )
            check_future_session(training)

            # Перевіряємо попереднє бронювання
            existing = db.scalar(
                select(Booking).where(
                    Booking.user_id == current_user.id,
                    Booking.training_session_id == training.id,
                )
            )

            if existing and existing.status == "confirmed":
                raise HTTPException(
                    status_code=409,
                    detail="You have already booked this session",
                )

            # Кількість підтверджених бронювань
            booked_places = db.scalar(
                select(func.count(Booking.id)).where(
                    Booking.training_session_id == training.id,
                    Booking.status == "confirmed",
                )
            )

            if booked_places >= training.section.capacity:
                raise HTTPException(
                    status_code=409,
                    detail="No available places",
                )

            # Повторна активація скасованого бронювання
            if existing:
                existing.status = "confirmed"
                booking = existing

            else:
                booking = Booking(
                    user_id=current_user.id,
                    training_session_id=training.id,
                    status="confirmed",
                )
                db.add(booking)

            
            # Зберігаємо бронювання в поточній транзакції
            db.flush()

            # Використовуємо одне заняття абонемента
            use_subscription_visit(db, booking)

            # Нараховуємо бонуси
            award_booking_points(
                db,
                booking,
                training.section.price_uah
            )

            # Повідомляємо про успішне бронювання
            event_publisher.notify(
                SportSpaceEvent(
                    event_type="booking_created",
                    user_id=booking.user_id,
                    subject=training.section.name,
                ),
                db,
            )

            # Зберігаємо бронювання і бонуси разом
            db.commit()
            db.refresh(booking)

            return booking_response(booking)


        except IntegrityError:
            db.rollback()

            raise HTTPException(
                status_code=409,
                detail="Booking conflict",
            ) from None


# 3. Історія бронювань користувача
@router.get(
    "/bookings/my",
    response_model=list[BookingRead],
)
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    statement = (
        select(Booking)
        .options(
            joinedload(Booking.training_session)
            .joinedload(TrainingSession.section)
        )
        .where(Booking.user_id == current_user.id)
        .order_by(Booking.created_at.desc())
    )

    bookings = db.scalars(statement).all()

    return [
        booking_response(booking)
        for booking in bookings
    ]


# 4. Скасування бронювання
@router.delete("/bookings/{booking_id}")
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
):

    with SessionLocal() as db:

        db.connection().exec_driver_sql(
            "BEGIN IMMEDIATE"
        )

        booking = db.scalar(
            select(Booking).where(
                Booking.id == booking_id,
                Booking.user_id == current_user.id,
            )
        )

        if booking is None:
            raise HTTPException(
                status_code=404,
                detail="Booking not found",
            )

        if booking.status == "cancelled":
            raise HTTPException(
                status_code=409,
                detail="Booking is already cancelled",
            )

        check_future_session(booking.training_session)

        
        
        # Повертаємо одне заняття абонемента
        restore_subscription_visit(db, booking)

        # Скасовуємо нараховані бонуси
        reverse_booking_points(db, booking)

        # Змінюємо статус бронювання
        booking.status = "cancelled"

        # Сповіщення про скасування
        event_publisher.notify(
            SportSpaceEvent(
                event_type="booking_cancelled",
                user_id=booking.user_id,
                subject=booking.training_session.section.name,
            ),
            db,
        )

        # Зберігаємо всі зміни разом
        db.commit()



        return {
            "id": booking_id,
            "status": "cancelled",
        }
