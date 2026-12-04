
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from datetime import date, time, datetime


class SportsCenterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    city: str
    address: str


class SportsHallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    sport_center_id: int
    center: SportsCenterRead


class TrainerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    specialization: str
    experience_years: int


class SportsSectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sport_type: str
    level: str
    min_age: int
    max_age: int
    capacity: int
    price_uah: int

    hall: SportsHallRead
    trainer: TrainerRead


# Дані, які вводить користувач
class UserCreate(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=120
    )

    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )


# Дані, які сервер повертає користувачу
class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


# Інформація про тренування в розкладі
class TrainingSessionRead(BaseModel):
    id: int
    section_id: int
    section_name: str
    sport_type: str
    trainer_name: str
    hall_name: str
    session_date: date
    start_time: time
    end_time: time
    capacity: int
    booked_places: int
    available_places: int
    price_uah: int


# Дані для створення бронювання
class BookingCreate(BaseModel):
    training_session_id: int = Field(gt=0)


# Інформація про бронювання користувача
class BookingRead(BaseModel):
    id: int
    training_session_id: int
    status: str
    created_at: datetime
    section_name: str
    session_date: date
    start_time: time
    end_time: time
    price_uah: int


class LoyaltyAccountRead(BaseModel):
    tier: str
    points_balance: int
    bonus_percent: int
    includes_pool: bool


# Інформація про одну бонусну операцію
class LoyaltyTransactionRead(BaseModel):
    id: int
    booking_id: int
    points_change: int
    reason: str
    created_at: datetime
    section_name: str
    session_date: date


# Дані абонементу, які повертає API
class SubscriptionPlanRead(BaseModel):
    id: int
    code: str
    name: str
    price_uah: int
    duration_days: int
    visit_limit: int | None
    description: str
    is_active: bool


# Запит на придбання абонемента
class SubscriptionPurchaseRequest(BaseModel):
    code: str


# Дані придбаного абонемента
class UserSubscriptionRead(BaseModel):
    id: int
    plan_code: str
    plan_name: str
    starts_at: datetime
    ends_at: datetime
    remaining_visits: int | None
    price_paid_uah: int
    payment_status: str


# Відповідь API зі сповіщенням
class NotificationRead(BaseModel):
    id: int
    kind: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
