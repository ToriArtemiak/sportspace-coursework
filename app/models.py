
from sqlalchemy import String, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from datetime import date, time, datetime, timezone
from sqlalchemy import Date, Time, DateTime, UniqueConstraint


# Спортивний центр
class SportsCenter(Base):
    __tablename__ = "sports_centers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    address: Mapped[str] = mapped_column(String(180), nullable=False)

    halls: Mapped[list["SportsHall"]] = relationship(
        back_populates="center"
    )


# Спортивний зал
class SportsHall(Base):
    __tablename__ = "sports_halls"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)

    sport_center_id: Mapped[int] = mapped_column(
        ForeignKey("sports_centers.id"),
        nullable=False
    )

    center: Mapped["SportsCenter"] = relationship(
        back_populates="halls"
    )

    sections: Mapped[list["SportsSection"]] = relationship(
        back_populates="hall"
    )

    __table_args__ = (
        CheckConstraint("capacity > 0", name="hall_capacity_positive"),
    )


# Тренер
class Trainer(Base):
    __tablename__ = "trainers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    specialization: Mapped[str] = mapped_column(
        String(80), nullable=False
    )
    experience_years: Mapped[int] = mapped_column(default=0)

    sections: Mapped[list["SportsSection"]] = relationship(
        back_populates="trainer"
    )

    __table_args__ = (
        CheckConstraint(
            "experience_years >= 0",
            name="trainer_experience_nonnegative"
        ),
    )


# Спортивна секція
class SportsSection(Base):
    __tablename__ = "sports_sections"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sport_type: Mapped[str] = mapped_column(String(50), nullable=False)
    level: Mapped[str] = mapped_column(String(30), nullable=False)
    min_age: Mapped[int] = mapped_column(default=6)
    max_age: Mapped[int] = mapped_column(default=80)
    capacity: Mapped[int] = mapped_column(nullable=False)
    price_uah: Mapped[int] = mapped_column(nullable=False)

    # Активна секція чи архівована
    is_active: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        server_default="1"
    )

    hall_id: Mapped[int] = mapped_column(
        ForeignKey("sports_halls.id"),
        nullable=False
    )

    trainer_id: Mapped[int] = mapped_column(
        ForeignKey("trainers.id"),
        nullable=False
    )

    hall: Mapped["SportsHall"] = relationship(
        back_populates="sections"
    )

    trainer: Mapped["Trainer"] = relationship(
        back_populates="sections"
    )

    sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="section"
    )

    __table_args__ = (
        CheckConstraint("capacity > 0", name="section_capacity_positive"),
        CheckConstraint("min_age >= 0", name="section_min_age_valid"),
        CheckConstraint("max_age >= min_age", name="section_age_range_valid"),
        CheckConstraint("price_uah >= 0", name="section_price_nonnegative"),
    )


# Користувач системи
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(254),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default="client",
        nullable=False
    )

    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="user"
    )

    loyalty_account: Mapped["LoyaltyAccount"] = relationship(
    back_populates="user",
    uselist=False
    )

    profile: Mapped["UserProfile"] = relationship(
    back_populates="user",
    uselist=False
    )


# Конкретне тренування в розкладі
class TrainingSession(Base):
    __tablename__ = "training_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    section_id: Mapped[int] = mapped_column(
        ForeignKey("sports_sections.id"),
        nullable=False,
        index=True
    )

    session_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    section: Mapped["SportsSection"] = relationship(
        back_populates="sessions"
    )

    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="training_session"
    )

    __table_args__ = (
        CheckConstraint(
            "end_time > start_time",
            name="session_valid_time"
        ),
        UniqueConstraint(
            "section_id",
            "session_date",
            "start_time",
            name="unique_section_session"
        ),
    )


# Бронювання користувача
class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    training_session_id: Mapped[int] = mapped_column(
        ForeignKey("training_sessions.id"),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="confirmed"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(
            timezone.utc
        ).replace(tzinfo=None),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="bookings"
    )

    training_session: Mapped["TrainingSession"] = relationship(
        back_populates="bookings"
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "training_session_id",
            name="unique_user_booking"
        ),
        CheckConstraint(
            "status IN ('confirmed', 'cancelled')",
            name="booking_valid_status"
        ),
    )


# Бонусна картка користувача
class LoyaltyAccount(Base):
    __tablename__ = "loyalty_accounts"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    tier: Mapped[str] = mapped_column(
        String(20),
        default="standard",
        nullable=False
    )

    points_balance: Mapped[int] = mapped_column(
        default=0,
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="loyalty_account"
    )

    __table_args__ = (
        CheckConstraint(
            "tier IN ('standard', 'premium', 'corporate')",
            name="loyalty_valid_tier"
        ),
        CheckConstraint(
            "points_balance >= 0",
            name="loyalty_positive_balance"
        ),
    )


# Історія бонусних операцій
class LoyaltyTransaction(Base):
    __tablename__ = "loyalty_transactions"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    loyalty_account_id: Mapped[int] = mapped_column(
        ForeignKey("loyalty_accounts.id"),
        nullable=False,
        index=True
    )

    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id"),
        nullable=False,
        index=True
    )

    points_change: Mapped[int] = mapped_column(
        nullable=False
    )

    reason: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(
            timezone.utc
        ).replace(tzinfo=None)
    )

    __table_args__ = (
        CheckConstraint(
            "reason IN ('earned', 'reversed')",
            name="loyalty_reason_valid"
        ),
        CheckConstraint(
            "(reason = 'earned' AND points_change >= 0) "
            "OR (reason = 'reversed' AND points_change <= 0)",
            name="loyalty_points_sign_valid"
        ),
    )


# Абонементи SportSpace
class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    code: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(80),
        nullable=False
    )

    price_uah: Mapped[int] = mapped_column(
        nullable=False
    )

    duration_days: Mapped[int] = mapped_column(
        default=30,
        nullable=False
    )

    # None означає необмежену кількість занять
    visit_limit: Mapped[int | None] = mapped_column(
        nullable=True
    )

    description: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "price_uah >= 0",
            name="subscription_price_nonnegative"
        ),
        CheckConstraint(
            "duration_days > 0",
            name="subscription_duration_positive"
        ),
        CheckConstraint(
            "visit_limit IS NULL OR visit_limit > 0",
            name="subscription_visit_limit_positive"
        ),
    )


# Придбаний користувачем абонемент
class UserSubscription(Base):
    __tablename__ = "user_subscriptions"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    plan_id: Mapped[int] = mapped_column(
        ForeignKey("subscription_plans.id"),
        nullable=False
    )

    starts_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    ends_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    # None означає Unlimited
    remaining_visits: Mapped[int | None] = mapped_column(
        nullable=True
    )

    price_paid_uah: Mapped[int] = mapped_column(
        nullable=False
    )

    # Лише демонстраційна оплата
    payment_status: Mapped[str] = mapped_column(
        String(30),
        default="simulated",
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "price_paid_uah >= 0",
            name="user_subscription_price_positive"
        ),
        CheckConstraint(
            "remaining_visits IS NULL OR remaining_visits >= 0",
            name="user_subscription_visits_nonnegative"
        ),
    )


# Облік використання абонементів
class SubscriptionVisit(Base):
    __tablename__ = "subscription_visits"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id"),
        nullable=False,
        index=True
    )

    user_subscription_id: Mapped[int] = mapped_column(
        ForeignKey("user_subscriptions.id"),
        nullable=False,
        index=True
    )

    used_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    # Заповнюється після скасування бронювання
    restored_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )


# Сповіщення користувачів SportSpace
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    kind: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    message: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    is_read: Mapped[bool] = mapped_column(
        default=False,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(
            timezone.utc
        ).replace(tzinfo=None),
        nullable=False
    )


# Додаткова інформація профілю користувача
class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    # Контактний номер телефону
    phone: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    # Шлях до фотографії профілю
    photo_path: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    # Спортивні вподобання
    sports_preferences: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    # Зв'язок із користувачем
    user: Mapped["User"] = relationship(
        back_populates="profile"
    )
