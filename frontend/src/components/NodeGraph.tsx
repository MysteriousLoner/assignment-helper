import { useEffect, useState, useCallback, useMemo } from "react";
import ReactFlow, {
  Node,
  Edge,
  Controls,
  Background,
  MiniMap,
  useNodesState,
  useEdgesState,
  NodeTypes,
  Handle,
  Position,
  NodeProps,
} from "reactflow";
import "reactflow/dist/style.css";
import { api } from "../services/api";
import { Loader2, FileText, Search, HelpCircle, MessageSquare, FileOutput, Milestone } from "lucide-react";

// Custom node components
function ResearchNode({ data }: NodeProps) {
  return (
    <div className="bg-blue-50 border-2 border-blue-300 rounded-xl px-4 py-2 shadow-sm min-w-[160px]">
      <Handle type="target" position={Position.Top} />
      <div className="flex items-center gap-2 text-blue-700 text-xs font-medium mb-1">
        <Search className="w-3 h-3" />
        Research Finding
      </div>
      <div className="text-sm font-medium text-gray-900">{data.label}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

function DecisionNode({ data }: NodeProps) {
  return (
    <div className="bg-amber-50 border-2 border-amber-300 rounded-xl px-4 py-2 shadow-sm min-w-[160px]">
      <Handle type="target" position={Position.Top} />
      <div className="flex items-center gap-2 text-amber-700 text-xs font-medium mb-1">
        <HelpCircle className="w-3 h-3" />
        User Decision
      </div>
      <div className="text-sm font-medium text-gray-900">{data.label}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

function SectionNode({ data }: NodeProps) {
  return (
    <div className="bg-green-50 border-2 border-green-400 rounded-xl px-4 py-3 shadow-sm min-w-[180px]">
      <Handle type="target" position={Position.Top} />
      <div className="flex items-center gap-2 text-green-700 text-xs font-medium mb-1">
        <Milestone className="w-3 h-3" />
        Section
      </div>
      <div className="text-sm font-semibold text-gray-900">{data.label}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

function DraftNode({ data }: NodeProps) {
  return (
    <div className="bg-purple-50 border-2 border-purple-300 rounded-xl px-4 py-2 shadow-sm min-w-[160px]">
      <Handle type="target" position={Position.Top} />
      <div className="flex items-center gap-2 text-purple-700 text-xs font-medium mb-1">
        <FileOutput className="w-3 h-3" />
        Generated Draft
      </div>
      <div className="text-sm font-medium text-gray-900">{data.label}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}

const nodeTypes: NodeTypes = {
  research_finding: ResearchNode,
  user_decision: DecisionNode,
  agent_question: DecisionNode,
  user_answer: DecisionNode,
  generated_draft: DraftNode,
  section_milestone: SectionNode,
  default: SectionNode,
};

interface NodeGraphProps {
  assignmentId: string;
  sectionId?: string | null;
  onNodeClick?: (nodeId: string) => void;
}

export default function NodeGraph({ assignmentId, sectionId, onNodeClick }: NodeGraphProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    const endpoint = sectionId
      ? `/graph/assignments/${assignmentId}/sections/${sectionId}`
      : `/graph/assignments/${assignmentId}`;

    api.get(endpoint).then((res) => {
      const flowNodes: Node[] = res.data.nodes.map((n: any, i: number) => ({
        id: n.id,
        type: n.node_type,
        position: n.position || { x: 200 * (i % 3), y: 150 * Math.floor(i / 3) },
        data: { label: n.label, content: n.content || "", metadata: n.metadata },
      }));

      const flowEdges: Edge[] = res.data.edges.map((e: any) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.label || "",
        animated: true,
        style: { stroke: "#94a3b8" },
      }));

      setNodes(flowNodes);
      setEdges(flowEdges);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [assignmentId, sectionId, setNodes, setEdges]);

  const onNodeClickHandler = useCallback(
    (_: React.MouseEvent, node: Node) => {
      onNodeClick?.(node.id);
    },
    [onNodeClick]
  );

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full bg-white rounded-2xl border border-gray-200">
        <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
      </div>
    );
  }

  return (
    <div className="h-full bg-white rounded-2xl border border-gray-200">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={onNodeClickHandler}
        nodeTypes={nodeTypes}
        fitView
        attributionPosition="bottom-left"
      >
        <Controls />
        <MiniMap
          nodeStrokeColor="#6366f1"
          nodeColor="#eef2ff"
          nodeBorderRadius={8}
        />
        <Background color="#f1f5f9" gap={16} />
      </ReactFlow>
    </div>
  );
}
