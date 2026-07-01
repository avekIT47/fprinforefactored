"""Обратная связь посетителей -> очередь модерации."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.models import ModerationItem, Region

router = APIRouter(prefix="/feedback", tags=["feedback"])


class FeedbackIn(BaseModel):
    message: str = Field(min_length=5, max_length=4000)
    region_code: str | None = None
    email: EmailStr | None = None


@router.post("", dependencies=[Depends(rate_limit("feedback", 5, 60))], status_code=201)
async def submit_feedback(body: FeedbackIn, db: AsyncSession = Depends(get_db)) -> dict:
    region_id = None
    region_name = None
    if body.region_code:
        region = (
            await db.execute(select(Region).where(Region.code == body.region_code.upper()))
        ).scalar_one_or_none()
        if region:
            region_id = region.id
            region_name = region.name
    db.add(
        ModerationItem(
            entity_type="feedback",
            entity_id=region_id,
            action="report_error",
            payload={"message": body.message, "region": region_name, "region_code": body.region_code},
            author_email=body.email,
        )
    )
    await db.commit()
    return {"ok": True}
