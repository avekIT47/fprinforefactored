from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models import User


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    roles: list[str]
    region_codes: list[str]
    is_active: bool
    created_at: datetime | None = None


def user_to_schema(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        roles=user.role_names,
        region_codes=[a.region.code for a in user.region_assignments if a.region],
        is_active=user.is_active,
        created_at=user.created_at,
    )


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    roles: list[str] = []


class UserUpdate(BaseModel):
    full_name: str | None = None
    password: str | None = None
    roles: list[str] | None = None
    region_codes: list[str] | None = None
    is_active: bool | None = None
