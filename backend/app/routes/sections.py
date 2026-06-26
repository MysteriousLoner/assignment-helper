from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import get_current_user
from app.database import get_db
from app.models import Assignment, Section, User

router = APIRouter()


class UpdateSectionContent(BaseModel):
    content: str


@router.get("/{section_id}")
async def get_section(
    section_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single section with its content and context."""
    result = await db.execute(
        select(Section).join(Assignment).where(
            Section.id == section_id,
            Assignment.user_id == user.id,
        )
    )
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    return {
        "id": str(section.id),
        "assignment_id": str(section.assignment_id),
        "title": section.title,
        "description": section.description,
        "order": section.order,
        "status": section.status,
        "content": section.content,
    }


@router.post("/{section_id}/generate")
async def generate_section(
    section_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate section content using the writing agent."""
    from app.agents.writing_agent import generate_section_content

    result = await db.execute(
        select(Section).join(Assignment).where(
            Section.id == section_id,
            Assignment.user_id == user.id,
        )
    )
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    content = await generate_section_content(section, user.id, db)

    section.content = content
    section.status = "complete"
    await db.commit()

    return {"id": str(section.id), "content": content}


@router.put("/{section_id}/content")
async def update_section_content(
    section_id: str,
    body: UpdateSectionContent,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually update section content (after user edits/feedback)."""
    result = await db.execute(
        select(Section).join(Assignment).where(
            Section.id == section_id,
            Assignment.user_id == user.id,
        )
    )
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    section.content = body.content
    await db.commit()

    return {"status": "updated"}
