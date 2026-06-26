import json
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Assignment, Profile, ResearchEntry, Section, StyleSample
from app.services.llm_service import get_llm


class WritingState(TypedDict):
    section_id: str
    user_id: str
    assignment_id: str
    style_profile: dict | None
    style_samples: list[str]
    research_context: str
    section_title: str
    section_description: str
    assignment_context: str
    draft: str
    feedback: str | None


async def generate_section_content(section: Section, user_id: str, db: AsyncSession) -> str:
    """Generate content for a section using the user's writing style as few-shot examples."""
    llm = await get_llm(user_id, db)

    # Load context
    result = await db.execute(select(Assignment).where(Assignment.id == section.assignment_id))
    assignment = result.scalar_one_or_none()

    # Load style profile
    result = await db.execute(
        select(Profile).where(Profile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    style_samples_text = ""
    if profile:
        samples_result = await db.execute(
        select(StyleSample).where(StyleSample.profile_id == profile.id)
    )
        samples = samples_result.scalars().all()
        style_samples_text = "\n\n".join(s.passage_text[:1000] for s in samples[:3])

    # Load research
    research_result = await db.execute(
        select(ResearchEntry).where(ResearchEntry.assignment_id == section.assignment_id)
    )
    research = research_result.scalars().all()
    research_text = "\n".join(f"- {r.title}: {r.content[:300]}" for r in research[:5] if r.content)

    requirements = (assignment.requirements or {}) if assignment else {}

    if style_samples_text:
        system_prompt = """You are an academic writing assistant. Write in the student's voice and style based on the examples provided. Match their:
- Vocabulary level and word choice
- Sentence structure and complexity
- Tone (formal, analytical, conversational, etc.)
- Use of evidence and examples"""
        style_section = f"""# Writing Style Examples (mimic this style)
{style_samples_text}

"""
        closing = "Write a well-structured academic section following the student's writing style."
    else:
        system_prompt = """You are an academic writing assistant. Write in a clear, natural academic style. Adapt to the subject matter and maintain a professional, scholarly tone."""
        style_section = ""
        closing = "Write a well-structured academic section in a clear, scholarly style."

    user_prompt = f"""# Assignment Context
{assignment.parsed_text[:2000] if assignment else ""}

# Requirements
{json.dumps(requirements, indent=2)}

{style_section}# Research Context
{research_text}

# Section to Write
Title: {section.title}
Description: {section.description or ""}

{closing}"""
    response = await llm.invoke(user_prompt, system=system_prompt)
    return response


async def refine_section_content(section: Section, feedback: str, user_id: str, db: AsyncSession) -> str:
    """Refine section content based on user feedback."""
    llm = await get_llm(user_id, db)

    system_prompt = "You are an academic writing assistant. Revise the following section based on the student's feedback."

    user_prompt = f"""Original section ({section.title}):
{section.content or ""}

Feedback from student:
{feedback}

Please revise the section to address this feedback while maintaining the original academic style and structure."""
    response = await llm.invoke(user_prompt, system=system_prompt)
    return response
