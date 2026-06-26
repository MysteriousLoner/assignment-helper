from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import get_current_user
from app.database import get_db
from app.models import LLMSetting, User

router = APIRouter()


class LLMSettingRequest(BaseModel):
    provider: str
    model: str
    api_key: str | None = None


@router.get("/")
async def get_llm_settings(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get the user's LLM provider settings."""
    result = await db.execute(select(LLMSetting).where(LLMSetting.user_id == user.id))
    setting = result.scalar_one_or_none()
    if not setting:
        return {"provider": "", "model": "", "has_api_key": False}
    return {
        "provider": setting.provider,
        "model": setting.model,
        "has_api_key": bool(setting.api_key_encrypted),
    }


@router.put("/")
async def update_llm_settings(
    body: LLMSettingRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save or update the user's LLM provider settings."""
    from app.services.llm_service import encrypt_api_key

    result = await db.execute(select(LLMSetting).where(LLMSetting.user_id == user.id))
    setting = result.scalar_one_or_none()
    if not setting:
        setting = LLMSetting(user_id=user.id)
        db.add(setting)

    setting.provider = body.provider
    setting.model = body.model
    if body.api_key:
        setting.api_key_encrypted = encrypt_api_key(body.api_key)
    await db.commit()

    return {"status": "saved"}
