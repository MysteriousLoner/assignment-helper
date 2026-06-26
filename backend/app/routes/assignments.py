import json

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import get_current_user
from app.database import get_db
from app.models import Assignment, ChatMessage, ResearchEntry, Section, User
from app.services.llm_service import get_llm

router = APIRouter()


def _parse_json_response(raw: str) -> dict:
    """Strip markdown fences and parse JSON from LLM response."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1] if "\n" in cleaned else cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("\n", 1)[0] if "\n" in cleaned else cleaned[:-3]
    return json.loads(cleaned)


class BrainstormAnswerRequest(BaseModel):
    answers: list[str]


@router.get("/")
async def list_assignments(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """List all assignments for the current user."""
    result = await db.execute(
        select(Assignment).options(selectinload(Assignment.sections)).where(Assignment.user_id == user.id).order_by(Assignment.created_at.desc())
    )
    assignments = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "title": a.title,
            "status": a.status,
            "section_count": len(a.sections),
            "created_at": a.created_at.isoformat(),
        }
        for a in assignments
    ]


@router.post("/upload")
async def upload_assignment(
    file: UploadFile = File(...),
    title: str = Form("Untitled"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a new assignment file."""
    from app.services.parser_service import parse_file, save_upload

    file_path = await save_upload(file, user.id)
    text = await parse_file(file)

    assignment = Assignment(
        user_id=user.id,
        title=title or file.filename or "Untitled",
        filename=file.filename or "unknown",
        file_path=file_path,
        parsed_text=text,
        status="uploaded",
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)

    return {
        "id": str(assignment.id),
        "title": assignment.title,
        "filename": assignment.filename,
        "status": assignment.status,
    }


@router.get("/{assignment_id}")
async def get_assignment(assignment_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get assignment details including parsed text and sections."""
    result = await db.execute(
        select(Assignment).options(selectinload(Assignment.sections)).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    return {
        "id": str(assignment.id),
        "title": assignment.title,
        "filename": assignment.filename,
        "status": assignment.status,
        "parsed_text": assignment.parsed_text,
        "requirements": assignment.requirements,
        "sections": [
            {"id": str(s.id), "title": s.title, "order": s.order, "status": s.status}
            for s in sorted(assignment.sections, key=lambda s: s.order)
        ],
        "created_at": assignment.created_at.isoformat(),
    }


@router.post("/{assignment_id}/analyze")
async def analyze_assignment(
    assignment_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Extract requirements, constraints, and grading criteria from the assignment."""
    from app.services.llm_service import get_llm

    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    llm = await get_llm(user.id, db)
    prompt = f"""Analyze this university assignment and extract structured requirements. Return ONLY a JSON object with no other text, no markdown, no code fences.

Format:
{{"summary": "one-paragraph summary of the assignment", "requirements": ["requirement 1", "requirement 2"], "constraints": ["word count: X", "format: APA"), "grading_criteria": ["criterion 1", "criterion 2"], "topics": ["topic 1", "topic 2"], "suggested_sections": ["Section 1", "Section 2"]}}

Assignment text:
{assignment.parsed_text}
"""
    response = await llm.invoke(prompt)
    try:
        requirements = _parse_json_response(response)
    except (json.JSONDecodeError, AttributeError):
        requirements = {"summary": response[:500], "requirements": [], "constraints": [], "grading_criteria": [], "topics": [], "suggested_sections": []}

    assignment.requirements = requirements
    assignment.status = "analyzed"
    await db.commit()

    return {"id": str(assignment.id), "requirements": requirements}


@router.post("/{assignment_id}/brainstorm/questions")
async def brainstorm_questions(
    assignment_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate clarifying questions with research context and AI-suggested draft answers."""
    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    llm = await get_llm(user.id, db)
    reqs = assignment.requirements or {}

    # Web research — convert topics to natural-language Tavily queries
    from app.services.research_service import search_web, build_search_queries
    research_text = ""
    topics = reqs.get("topics", [])
    queries = await build_search_queries(topics, reqs.get("summary", ""))
    for query in queries:
        results = await search_web(query)
        for r in results[:2]:
            entry = ResearchEntry(assignment_id=assignment.id, query=query, title=r.get("title"), url=r.get("url"), content=r.get("content"))
            db.add(entry)
        if results:
            for r in results[:3]:
                title = r.get("title", "")
                url = r.get("url", "")
                content = r.get("content", "")[:250]
                if url:
                    research_text += f"🔗 [{title}]({url})\n{content}\n\n"
                else:
                    research_text += f"**{title}**\n{content}\n\n"

    # Save agent message with research context
    research_msg = ChatMessage(assignment_id=assignment.id, role="agent", content=f"**Research Context**\n\n{research_text}")
    db.add(research_msg)

    # Generate questions with suggested answers
    prompt = f"""You are an academic assistant helping a student complete their assignment. The student is in charge — you present findings and ask what they want you to explore next.

Generate 3 questions that let the student direct your research and analysis. Use formats like:
- "How would you like me to approach [topic]?"
- "Which aspect should I dive deeper into: [option A] or [option B]?"
- "What angle should I take when analyzing [topic]?"
- "Should I focus on [approach A] or [approach B] for this section?"

For each question, provide 2-3 raw factual insights or data points as suggestions (no first-person speech). The student can click to accept a suggestion or type their own direction.

Return JSON:
{{"questions": [{{"text": "How would you like me to...?", "suggestions": ["Fact 1", "Fact 2"]}}]}}

Research: {research_text[:600]}
Assignment: {reqs.get('summary', '')}
Topics: {json.dumps(topics)}"""
    response = await llm.invoke(prompt)
    try:
        data = _parse_json_response(response)
    except (json.JSONDecodeError, AttributeError):
        data = {"questions": [{"text": "How would you like me to approach this topic?", "suggestions": []}]}

    # Save agent message with questions
    questions_block = "**Research-backed Questions**\n\n" + "\n\n".join(
        f"**{q['text']}**" for q in data["questions"]
    )
    q_msg = ChatMessage(assignment_id=assignment.id, role="agent", content=questions_block)
    db.add(q_msg)

    assignment.status = "brainstorming"
    await db.commit()

    return {"research_context": research_text[:1000], "questions": data["questions"]}


@router.post("/{assignment_id}/brainstorm/outline")
async def brainstorm_outline(
    assignment_id: str,
    body: BrainstormAnswerRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a section outline based on student's answers."""
    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    llm = await get_llm(user.id, db)
    reqs = assignment.requirements or {}

    # Save user's answers as chat messages
    for i, a in enumerate(body.answers):
        msg = ChatMessage(assignment_id=assignment.id, role="user", content=a)
        db.add(msg)

    answers_text = "\n".join(f"Answer {i+1}: {a}" for i, a in enumerate(body.answers))

    # Load research
    research_result = await db.execute(select(ResearchEntry).where(ResearchEntry.assignment_id == assignment.id))
    research_all = research_result.scalars().all()
    research_context = "\n".join(r.content[:300] for r in research_all[:5] if r.content)

    prompt = f"""Based on the assignment requirements, research, and student's answers, propose a structured section outline.
Return JSON: {{"sections": [{{"title": "...", "description": "..."}}]}}

Research: {research_context[:800]}
Assignment: {reqs.get('summary', '')}

Student's answers: {answers_text}

Return 4-8 sections."""
    response = await llm.invoke(prompt)
    try:
        outline = _parse_json_response(response)
    except (json.JSONDecodeError, AttributeError):
        outline = {"sections": [{"title": "Introduction", "description": ""}, {"title": "Body", "description": ""}, {"title": "Conclusion", "description": ""}]}

    sections = outline.get("sections", [])

    # Create sections in DB + graph nodes for the mindmap
    prev_node_id = None
    for i, sec in enumerate(sections):
        section = Section(assignment_id=assignment.id, title=sec["title"], description=sec.get("description", ""), order=i)
        db.add(section)
        await db.flush()

        # Create a graph node for each section
        from app.models import GraphNode, GraphEdge
        node = GraphNode(assignment_id=assignment.id, section_id=section.id, node_type="section_milestone", label=sec["title"], content=sec.get("description", ""), position_x=250.0 * i, position_y=100.0)
        db.add(node)
        await db.flush()

        if prev_node_id:
            edge = GraphEdge(assignment_id=assignment.id, source_node_id=prev_node_id, target_node_id=node.id, label="")
            db.add(edge)
        prev_node_id = node.id

    # Save agent outline message
    outline_block = "**Proposed Section Outline**\n\n" + "\n".join(f"{i+1}. **{s['title']}**" for i, s in enumerate(sections))
    agent_msg = ChatMessage(assignment_id=assignment.id, role="agent", content=outline_block)
    db.add(agent_msg)

    assignment.status = "brainstorming"
    await db.commit()

    return {"sections": sections, "chat_history": await _get_chat_history(db, assignment.id)}


@router.get("/{assignment_id}/brainstorm/state")
async def get_brainstorm_state(
    assignment_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current brainstorming state for session resumption."""
    result = await db.execute(
        select(Assignment).options(selectinload(Assignment.sections)).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    chat = await _get_chat_history(db, assignment_id)
    return {
        "status": assignment.status,
        "requirements": assignment.requirements,
        "sections": [{"id": str(s.id), "title": s.title, "order": s.order, "status": s.status} for s in sorted(assignment.sections, key=lambda s: s.order)],
        "chat_history": chat,
    }


async def _get_chat_history(db: AsyncSession, assignment_id: str) -> list[dict]:
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.assignment_id == assignment_id).order_by(ChatMessage.created_at)
    )
    return [{"role": m.role, "content": m.content} for m in result.scalars().all()]
