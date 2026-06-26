from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import get_current_user
from app.database import get_db
from app.models import Profile, User

router = APIRouter()


@router.get("/")
async def list_profiles(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """List all writing style profiles for the current user."""
    result = await db.execute(
        select(Profile).options(selectinload(Profile.style_samples)).where(Profile.user_id == user.id)
    )
    profiles = result.scalars().all()
    return [{"id": str(p.id), "name": p.name, "created_at": p.created_at.isoformat(), "sample_count": len(p.style_samples)} for p in profiles]


@router.post("/upload")
async def upload_profile_sample(
    file: UploadFile = File(...),
    profile_name: str = "Default",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a past assignment to build or add to a writing style profile."""
    from app.services.parser_service import parse_file
    from app.services.style_service import extract_style
    from app.models import Profile, StyleSample

    text = await parse_file(file)

    result = await db.execute(
        select(Profile).options(selectinload(Profile.style_samples)).where(Profile.user_id == user.id, Profile.name == profile_name)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        profile = Profile(user_id=user.id, name=profile_name)
        db.add(profile)
        await db.flush()

    sample = StyleSample(profile_id=profile.id, source_filename=file.filename or "unknown", passage_text=text[:2000], passage_index=0)
    db.add(sample)
    await db.commit()
    await db.refresh(profile)
    await db.refresh(profile, ["style_samples"])

    extract_style(profile)

    return {"profile_id": str(profile.id), "name": profile.name, "samples": len(profile.style_samples)}


@router.delete("/{profile_id}")
async def delete_profile(profile_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Delete a profile and all its samples."""
    from sqlalchemy import select
    from app.models import Profile

    result = await db.execute(select(Profile).where(Profile.id == profile_id, Profile.user_id == user.id))
    profile = result.scalar_one_or_none()
    if not profile:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Profile not found")

    await db.delete(profile)
    await db.commit()
    return {"status": "deleted"}
