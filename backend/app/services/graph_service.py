import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GraphEdge, GraphNode


async def create_node(
    db: AsyncSession,
    assignment_id: uuid.UUID,
    node_type: str,
    label: str,
    content: str | None = None,
    section_id: uuid.UUID | None = None,
    metadata: dict | None = None,
    position_x: float | None = None,
    position_y: float | None = None,
) -> GraphNode:
    """Create a new graph node."""
    node = GraphNode(
        assignment_id=assignment_id,
        section_id=section_id,
        node_type=node_type,
        label=label,
        content=content,
        node_metadata=metadata or {},
        position_x=position_x,
        position_y=position_y,
    )
    db.add(node)
    await db.flush()
    return node


async def create_edge(
    db: AsyncSession,
    assignment_id: uuid.UUID,
    source_node_id: uuid.UUID,
    target_node_id: uuid.UUID,
    label: str | None = None,
    section_id: uuid.UUID | None = None,
) -> GraphEdge:
    """Create a new graph edge."""
    edge = GraphEdge(
        assignment_id=assignment_id,
        section_id=section_id,
        source_node_id=source_node_id,
        target_node_id=target_node_id,
        label=label,
    )
    db.add(edge)
    await db.flush()
    return edge


async def get_section_graph(db: AsyncSession, assignment_id: uuid.UUID, section_id: uuid.UUID) -> dict:
    """Get all nodes and edges for a section's subgraph."""
    nodes_result = await db.execute(
        select(GraphNode).where(
            GraphNode.assignment_id == assignment_id,
            GraphNode.section_id == section_id,
        )
    )
    edges_result = await db.execute(
        select(GraphEdge).where(
            GraphEdge.assignment_id == assignment_id,
            GraphEdge.section_id == section_id,
        )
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
            {"id": str(e.id), "source": str(e.source_node_id), "target": str(e.target_node_id), "label": e.label}
            for e in edges_result.scalars().all()
        ],
    }
