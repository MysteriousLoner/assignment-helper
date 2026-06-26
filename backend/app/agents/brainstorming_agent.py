import json
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Assignment, ResearchEntry, Section
from app.services.graph_service import create_edge, create_node
from app.services.llm_service import get_llm
from app.services.research_service import search_web


class BrainstormingState(TypedDict):
    assignment_id: str
    user_id: str
    assignment_text: str
    requirements: dict
    research_notes: list[dict]
    questions_to_user: list[str]
    user_answers: list[str]
    sections_outline: list[dict]
    all_decisions_log: list[dict]
    current_step: str


async def run_brainstorming(assignment: Assignment, user_id: uuid.UUID, db: AsyncSession):
    """Execute the brainstorming workflow. Returns (questions, decisions, requirements, sections_outline)."""
    llm = await get_llm(user_id, db)

    async def parse_requirements(state: BrainstormingState) -> dict:
        prompt = f"""Analyze this university assignment and extract key requirements.
Return JSON: {{"summary": "...", "requirements": [...], "topics": [...], "suggested_sections": [...]}}

Assignment: {state['assignment_text']}"""
        response = await llm.invoke(prompt)
        try:
            reqs = json.loads(response)
        except (json.JSONDecodeError, AttributeError):
            reqs = {"summary": "", "requirements": [], "topics": [], "suggested_sections": []}
        decision = {"step": "parse_requirements", "action": "Extracted requirements", "result": reqs}
        return {"requirements": reqs, "all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "parse_requirements"}

    async def research_topic(state: BrainstormingState) -> dict:
        topics = state["requirements"].get("topics", [])
        research_notes = []
        for topic in topics[:3]:
            results = await search_web(topic)
            for r in results:
                entry = ResearchEntry(assignment_id=state["assignment_id"], query=topic, title=r.get("title"), url=r.get("url"), content=r.get("content"))
                db.add(entry)
            research_notes.extend(results)
        decision = {"step": "research_topic", "action": f"Searched {len(topics)} topics", "result": {"found": len(research_notes)}}
        return {"research_notes": research_notes, "all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "research_topic"}

    async def generate_questions(state: BrainstormingState) -> dict:
        research_context = "\n".join(r.get("content", "")[:500] for r in state["research_notes"][:3])
        prompt = f"""Based on this assignment and the research, generate 3-5 clarifying questions.
These should help understand the student's approach, philosophy, and perspective.

Assignment summary: {state['requirements'].get('summary', '')}
Research context: {research_context}

Return a JSON list of questions."""
        response = await llm.invoke(prompt)
        try:
            questions = json.loads(response)
        except (json.JSONDecodeError, AttributeError):
            questions = ["What is your initial approach?", "Which aspects interest you most?", "Do you have sources to include?"]
        decision = {"step": "generate_questions", "action": "Generated questions", "result": {"count": len(questions)}}
        return {"questions_to_user": questions, "all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "generate_questions"}

    async def process_feedback(state: BrainstormingState) -> dict:
        context = f"Assignment: {state['requirements'].get('summary', '')}\n"
        for q, a in zip(state["questions_to_user"], state["user_answers"]):
            context += f"Q: {q}\nA: {a}\n"
        prompt = f"""Based on the student's answers, propose a section outline.
Return JSON: {{"sections": [{{"title": "...", "description": "..."}}]}}

Context: {context}"""
        response = await llm.invoke(prompt)
        try:
            outline = json.loads(response)
        except (json.JSONDecodeError, AttributeError):
            outline = {"sections": [{"title": "Introduction", "description": ""}, {"title": "Body", "description": ""}, {"title": "Conclusion", "description": ""}]}
        decision = {"step": "process_feedback", "action": "Generated outline", "result": outline}
        return {"sections_outline": outline.get("sections", []), "all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "process_feedback"}

    async def build_graph(state: BrainstormingState) -> dict:
        aid = uuid.UUID(state["assignment_id"])
        section_nodes = []
        prev_id = None
        for i, sec in enumerate(state["sections_outline"]):
            node = await create_node(db=db, assignment_id=aid, node_type="section_milestone", label=sec["title"], content=sec.get("description", ""), position_x=200.0 * i, position_y=100.0)
            section_nodes.append(node)
            if prev_id:
                await create_edge(db=db, assignment_id=aid, source_node_id=prev_id, target_node_id=node.id, label="next section")
            prev_id = node.id
        for sec_node, sec in zip(section_nodes, state["sections_outline"]):
            section = Section(assignment_id=aid, title=sec["title"], description=sec.get("description", ""), order=state["sections_outline"].index(sec))
            db.add(section)
            await db.flush()
            sec_node.section_id = section.id
            for j, dec in enumerate(state["all_decisions_log"]):
                content = json.dumps(dec.get("result", {}))
                dnode = await create_node(db=db, assignment_id=aid, section_id=section.id, node_type="research_finding", label=dec["step"], content=content, position_x=200.0 * j, position_y=300.0)
                await create_edge(db=db, assignment_id=aid, source_node_id=sec_node.id, target_node_id=dnode.id, label="informs", section_id=section.id)
        await db.commit()
        decision = {"step": "build_graph", "action": "Built graphs", "result": {"sections": len(section_nodes)}}
        return {"all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "build_graph"}

    workflow = StateGraph(BrainstormingState)
    workflow.add_node("parse_requirements", parse_requirements)
    workflow.add_node("research_topic", research_topic)
    workflow.add_node("generate_questions", generate_questions)
    workflow.add_node("process_feedback", process_feedback)
    workflow.add_node("build_graph", build_graph)
    workflow.set_entry_point("parse_requirements")
    workflow.add_edge("parse_requirements", "research_topic")
    workflow.add_edge("research_topic", "generate_questions")
    workflow.add_edge("generate_questions", "process_feedback")
    workflow.add_edge("process_feedback", "build_graph")
    workflow.add_edge("build_graph", END)

    app = workflow.compile(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": str(assignment.id)}}

    state = BrainstormingState(
        assignment_id=str(assignment.id), user_id=str(user_id), assignment_text=assignment.parsed_text or "",
        requirements={}, research_notes=[], questions_to_user=[], user_answers=[],
        sections_outline=[], all_decisions_log=[], current_step="start",
    )
    result = await app.ainvoke(state, config)
    return result.get("questions_to_user", []), result.get("all_decisions_log", []), result.get("requirements", {}), result.get("sections_outline", [])


async def continue_brainstorming(assignment_id: str, user_answers: list[str], user_id: uuid.UUID, db: AsyncSession):
    """Continue brainstorming with user answers."""
    result = await db.execute(select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user_id))
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise ValueError("Assignment not found")
    llm = await get_llm(user_id, db)

    async def process_feedback(state: BrainstormingState) -> dict:
        context = f"Assignment: {state['requirements'].get('summary', '')}\n"
        for q, a in zip(state["questions_to_user"], state["user_answers"]):
            context += f"Q: {q}\nA: {a}\n"
        prompt = f"""Based on the student's answers, propose a section outline.
Return JSON: {{"sections": [{{"title": "...", "description": "..."}}]}}

Context: {context}"""
        response = await llm.invoke(prompt)
        try:
            outline = json.loads(response)
        except (json.JSONDecodeError, AttributeError):
            outline = {"sections": [{"title": "Introduction", "description": ""}, {"title": "Body", "description": ""}, {"title": "Conclusion", "description": ""}]}
        decision = {"step": "process_feedback", "action": "Generated outline", "result": outline}
        return {"sections_outline": outline.get("sections", []), "all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "process_feedback"}

    async def build_graph(state: BrainstormingState) -> dict:
        aid = uuid.UUID(state["assignment_id"])
        section_nodes = []
        prev_id = None
        for i, sec in enumerate(state["sections_outline"]):
            node = await create_node(db=db, assignment_id=aid, node_type="section_milestone", label=sec["title"], content=sec.get("description", ""), position_x=200.0 * i, position_y=100.0)
            section_nodes.append(node)
            if prev_id:
                await create_edge(db=db, assignment_id=aid, source_node_id=prev_id, target_node_id=node.id, label="next section")
            prev_id = node.id
        for sec_node, sec in zip(section_nodes, state["sections_outline"]):
            section = Section(assignment_id=aid, title=sec["title"], description=sec.get("description", ""), order=state["sections_outline"].index(sec))
            db.add(section)
            await db.flush()
            sec_node.section_id = section.id
        await db.commit()
        decision = {"step": "build_graph", "action": "Built graphs", "result": {"sections": len(section_nodes)}}
        return {"all_decisions_log": state["all_decisions_log"] + [decision], "current_step": "build_graph"}

    workflow = StateGraph(BrainstormingState)
    workflow.add_node("process_feedback", process_feedback)
    workflow.add_node("build_graph", build_graph)
    workflow.set_entry_point("process_feedback")
    workflow.add_edge("process_feedback", "build_graph")
    workflow.add_edge("build_graph", END)

    app = workflow.compile(checkpointer=MemorySaver())
    state = BrainstormingState(
        assignment_id=str(assignment.id), user_id=str(user_id), assignment_text=assignment.parsed_text or "",
        requirements=assignment.requirements or {}, research_notes=[], questions_to_user=[], user_answers=user_answers,
        sections_outline=[], all_decisions_log=[], current_step="process_feedback",
    )
    result = await app.ainvoke(state, {"configurable": {"thread_id": str(assignment_id)}})
    assignment.status = "brainstorming"
    await db.commit()
    return result.get("sections_outline", []), result.get("all_decisions_log", [])
