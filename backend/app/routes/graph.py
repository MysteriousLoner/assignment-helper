from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils import get_current_user
from app.database import get_db
from app.models import Assignment, GraphNode, GraphEdge, User

router = APIRouter()


@router.get("/assignments/{assignment_id}")
async def get_assignment_graph(
    assignment_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the top-level assignment graph (all section-level nodes + edges)."""
    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Assignment not found")

    nodes_result = await db.execute(
        select(GraphNode).where(GraphNode.assignment_id == assignment_id, GraphNode.section_id.is_(None))
    )
    edges_result = await db.execute(
        select(GraphEdge).where(GraphEdge.assignment_id == assignment_id, GraphEdge.section_id.is_(None))
    )

    return {
        "nodes": [
            {"id": str(n.id), "node_type": n.node_type, "label": n.label, "content": n.content, "metadata": n.node_metadata}
            for n in nodes_result.scalars().all()
        ],
        "edges": [
            {
                "id": str(e.id),
                "source": str(e.source_node_id),
                "target": str(e.target_node_id),
                "label": e.label,
            }
            for e in edges_result.scalars().all()
        ],
    }


@router.get("/assignments/{assignment_id}/sections/{section_id}")
async def get_section_subgraph(
    assignment_id: str,
    section_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the per-section detail subgraph."""
    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.user_id == user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Assignment not found")

    nodes_result = await db.execute(
        select(GraphNode).where(GraphNode.assignment_id == assignment_id, GraphNode.section_id == section_id)
    )
    edges_result = await db.execute(
        select(GraphEdge).where(GraphEdge.assignment_id == assignment_id, GraphEdge.section_id == section_id)
    )

    return {
        "nodes": [
            {
                "id": str(n.id),
                "node_type": n.node_type,
                "label": n.label,
                "content": n.content,
                "metadata": n.node_metadata,
                "position": {"x": n.position_x, "y": n.position_y} if n.position_x is not None else None,
            }
            for n in nodes_result.scalars().all()
        ],
        "edges": [
            {
                "id": str(e.id),
                "source": str(e.source_node_id),
                "target": str(e.target_node_id),
                "label": e.label,
            }
            for e in edges_result.scalars().all()
        ],
    }


@router.get("/nodes/{node_id}")
async def get_node_detail(
    node_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get full detail for a single graph node."""
    result = await db.execute(
        select(GraphNode).where(GraphNode.id == node_id)
    )
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    return {
        "id": str(node.id),
        "node_type": node.node_type,
        "label": node.label,
        "content": node.content,
        "metadata": node.node_metadata,
        "section_id": str(node.section_id) if node.section_id else None,
        "created_at": node.created_at.isoformat(),
    }
