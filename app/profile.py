
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User, UserProfile


router = APIRouter(
    prefix="/api/profile",
    tags=["Profile"],
)


# Дані для відображення профілю
class ProfileRead(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str | None
    photo_path: str | None
    sports_preferences: str | None


# Дані, які користувач може змінювати
class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    sports_preferences: str | None = Field(
        default=None,
        max_length=500
    )


def profile_response(user: User):
    profile = user.profile

    return ProfileRead(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=profile.phone if profile else None,
        photo_path=profile.photo_path if profile else None,
        sports_preferences=(
            profile.sports_preferences if profile else None
        ),
    )


# Отримання свого профілю
@router.get("/me", response_model=ProfileRead)
def get_profile(
    current_user: User = Depends(get_current_user),
):
    return profile_response(current_user)


# Редагування свого профілю
@router.patch("/me", response_model=ProfileRead)
def update_profile(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fields = data.model_fields_set

    if "full_name" in fields:
        if not data.full_name or not data.full_name.strip():
            raise HTTPException(
                status_code=422,
                detail="Name cannot be empty",
            )

        current_user.full_name = data.full_name.strip()

    if "email" in fields:
        if data.email is None:
            raise HTTPException(
                status_code=422,
                detail="Email cannot be empty",
            )

        new_email = str(data.email).strip().lower()

        existing = db.scalar(
            select(User.id).where(
                User.email == new_email,
                User.id != current_user.id,
            )
        )

        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail="Email already registered",
            )

        current_user.email = new_email

    extra_fields = {"phone", "sports_preferences"}

    if fields & extra_fields:
        profile = current_user.profile

        if profile is None:
            profile = UserProfile(user=current_user)
            db.add(profile)

        if "phone" in fields:
            profile.phone = (
                data.phone.strip() or None
                if data.phone is not None
                else None
            )

        if "sports_preferences" in fields:
            profile.sports_preferences = (
                data.sports_preferences.strip() or None
                if data.sports_preferences is not None
                else None
            )

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not save profile",
        ) from None

    db.refresh(current_user)

    return profile_response(current_user)


# Завантаження фотографії профілю
@router.post("/me/photo", response_model=ProfileRead)
async def upload_profile_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Максимальний розмір фотографії — 2 МБ
    max_size = 2 * 1024 * 1024

    # Зчитуємо файл з обмеженням розміру
    try:
        content = await file.read(max_size + 1)
    finally:
        await file.close()

    if len(content) > max_size:
        raise HTTPException(
            status_code=413,
            detail="Максимальний розмір фото — 2 МБ",
        )

    # Перевіряємо формат за вмістом файлу
    if content.startswith(b"\xff\xd8\xff"):
        extension = ".jpg"

    elif content.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = ".png"

    elif (
        content.startswith(b"RIFF")
        and content[8:12] == b"WEBP"
    ):
        extension = ".webp"

    else:
        raise HTTPException(
            status_code=415,
            detail="Дозволено лише JPG, PNG або WEBP",
        )

    # Папка для фотографій користувачів
    upload_dir = (
        Path(__file__).resolve().parent
        / "static"
        / "uploads"
        / "profiles"
    )

    upload_dir.mkdir(parents=True, exist_ok=True)

    # Генеруємо унікальне ім'я
    filename = (
        f"user_{current_user.id}_"
        f"{uuid4().hex}{extension}"
    )

    file_path = upload_dir / filename

    # Зберігаємо файл
    file_path.write_bytes(content)

    # Створюємо профіль, якщо його ще немає
    profile = current_user.profile

    if profile is None:
        profile = UserProfile(user=current_user)
        db.add(profile)

    # Зберігаємо шлях до фото в базі даних
    profile.photo_path = (
        f"/static/uploads/profiles/{filename}"
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise

    db.refresh(current_user)

    return profile_response(current_user)
