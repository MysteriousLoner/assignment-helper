import { useEffect, useState, useCallback } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import ChatPanel from "../components/ChatPanel";
import NodeGraph from "../components/NodeGraph";
import { Loader2, ArrowRight, FileText, Layout } from "lucide-react";

type Phase = "loading" | "analyzing" | "questions" | "outline" | "complete";

interface Message {
  role: "user" | "agent";
  content: string;
  suggestions?: string[];
}

interface Question {
  text: string;
  suggestions: string[];
}

export default function BrainstormPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [assignment, setAssignment] = useState<any>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [agentLoading, setAgentLoading] = useState(false);
  const [sections, setSections] = useState<any[]>([]);
  const [phase, setPhase] = useState<Phase>("loading");
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<string[]>([]);
  const [currentQIndex, setCurrentQIndex] = useState(0);
  const [selectedSection, setSelectedSection] = useState<string | null>(null);
  const [showGraph, setShowGraph] = useState(false);

  // Step 1: Load assignment + resume session if brainstorming
  useEffect(() => {
    if (!id) return;
    (async () => {
      try {
        // Try resume first
        const state = (await api.get(`/assignments/${id}/brainstorm/state`)).data;
        const asmt = { ...state, id, title: (state as any).title || "Assignment" };

        if (state.status === "brainstorming" && (state as any).chat_history?.length) {
          setAssignment(asmt as any);
          setMessages((state as any).chat_history);
          if ((state as any).sections?.length > 0) {
            setSections((state as any).sections);
            setPhase("complete");
          } else {
            setPhase("questions");
            await loadQuestions();
          }
          return;
        }
      } catch {
        // No state yet — fresh load
      }

      // Fresh load
      try {
        const res = await api.get(`/assignments/${id}`);
        setAssignment(res.data);

        if (res.data.requirements) {
          showAnalysisResult(res.data.requirements);
          await loadQuestions();
        } else {
          setPhase("analyzing");
          const anaRes = await api.post(`/assignments/${id}/analyze`);
          const reqs = anaRes.data.requirements;
          setAssignment((prev: any) => ({ ...prev, requirements: reqs }));
          showAnalysisResult(reqs);
          await loadQuestions();
        }
      } catch {
        setMessages([{ role: "agent", content: "Failed to load the assignment. Please go back and try again." }]);
        setPhase("complete");
      }
    })();
  }, [id]);

  function showAnalysisResult(reqs: any) {
    const requirements = (reqs.requirements || []).map((r: string) => `- ${r}`).join("\n");
    const constraints = (reqs.constraints || []).map((c: string) => `- ${c}`).join("\n");
    const grading = (reqs.grading_criteria || []).map((g: string) => `- ${g}`).join("\n");
    const summary = reqs.summary || "I've analyzed your assignment.";
    setMessages([{
      role: "agent",
      content: `**Assignment Overview**\n\n${summary}\n\n**Requirements**\n${requirements || "None specified"}\n\n**Constraints**\n${constraints || "None specified"}\n\n**Grading Criteria**\n${grading || "None specified"}`,
    }]);
  }

  async function loadQuestions() {
    if (!id) return;
    setAgentLoading(true);
    try {
      const qRes = await api.post(`/assignments/${id}/brainstorm/questions`);
      const researchCtx = qRes.data.research_context || "";
      const qs: Question[] = qRes.data.questions || [];
      setQuestions(qs);
      setPhase("questions");

      // Show research context in chat
      if (researchCtx) {
        setMessages((prev) => [...prev, { role: "agent", content: `**Based on my research:**\n\n${researchCtx.substring(0, 800)}` }]);
      }

      // Show first question with suggestions
      if (qs.length > 0) {
        setMessages((prev) => [...prev, { role: "agent", content: `**${qs[0].text}**`, suggestions: qs[0].suggestions || [] }]);
      }
    } catch {
      setPhase("complete");
    }
    setAgentLoading(false);
  }

  // Handle user answers
  const handleSend = useCallback(
    async (message: string) => {
      if (!id) return;
      setMessages((prev) => [...prev, { role: "user", content: message }]);
      const updatedAnswers = [...answers, message];
      setAnswers(updatedAnswers);

      if (phase === "questions") {
        const nextIdx = currentQIndex + 1;
        if (nextIdx < questions.length) {
          setCurrentQIndex(nextIdx);
          const q = questions[nextIdx];
          setMessages((prev) => [...prev, { role: "agent", content: `**${q.text}**`, suggestions: q.suggestions || [] }]);
        } else {
          // Generate outline
          setPhase("outline");
          setAgentLoading(true);
          setMessages((prev) => [...prev, { role: "agent", content: "Thanks! Generating your section outline based on your answers and research..." }]);
          try {
            const res = await api.post(`/assignments/${id}/brainstorm/outline`, { answers: updatedAnswers });
            const outline = res.data.sections || [];
            setSections(outline);
            setPhase("complete");
            setMessages((prev) => [
              ...prev,
              { role: "agent", content: `**Proposed Section Outline**\n\n${outline.map((s: any, i: number) => `${i + 1}. **${s.title}**${s.description ? `: ${s.description}` : ""}`).join("\n")}\n\nType **proceed** to confirm, or tell me what to change.` },
            ]);
          } catch {
            if (assignment?.requirements?.suggested_sections) {
              const secs = assignment.requirements.suggested_sections.map((t: string, i: number) => ({ title: t, description: "", order: i }));
              setSections(secs);
              setPhase("complete");
            }
          }
          setAgentLoading(false);
        }
      } else if (phase === "outline") {
        setPhase("complete");
        setMessages((prev) => [...prev, { role: "agent", content: `**Brainstorming Complete!**\n\n${sections.length} sections ready. Click **Write Sections** to generate content, or toggle **Graph** to see the decision flow.` }]);
      }
    },
    [id, phase, questions, currentQIndex, answers, assignment, sections]
  );

  // Handle accepting a suggestion
  const handleSuggestionClick = useCallback((suggestion: string) => {
    handleSend(suggestion);
  }, [handleSend]);

  if (phase === "loading" || phase === "analyzing") {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-center space-y-3 px-4">
          <Loader2 className="w-8 h-8 animate-spin text-indigo-600 mx-auto" />
          <p className="text-gray-600 font-medium">
            {phase === "loading" ? "Loading assignment..." : "Analyzing assignment requirements..."}
          </p>
          <p className="text-sm text-gray-400">Extracting key topics, constraints, and grading criteria</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-6rem)] flex flex-col px-2 sm:px-0">
      <div className="flex items-center justify-between mb-3 sm:mb-4 flex-wrap gap-2">
        <div className="min-w-0">
          <h1 className="text-lg sm:text-xl font-bold text-gray-900 truncate">{assignment?.title || "Brainstorming"}</h1>
          <p className="text-xs sm:text-sm text-gray-500">Phase: <span className="font-medium capitalize">{phase}</span></p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setShowGraph(!showGraph)} className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs sm:text-sm font-medium text-gray-600 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 transition-colors">
            <Layout className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            <span className="hidden sm:inline">{showGraph ? "Chat" : "Graph"}</span>
          </button>
          {phase === "complete" && (
            <Link to={`/assignments/${id}/write`} className="flex items-center gap-1.5 bg-indigo-600 text-white px-3 py-1.5 sm:px-4 sm:py-2 rounded-lg text-xs sm:text-sm font-medium hover:bg-indigo-700 transition-colors">
              <span className="hidden sm:inline">Write Sections</span>
              <span className="sm:hidden">Write</span>
              <ArrowRight className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
            </Link>
          )}
        </div>
      </div>

      {/* Split pane */}
      <div className="flex-1 flex gap-3 sm:gap-4 min-h-0">
        <div className={`${showGraph ? "hidden sm:block sm:w-1/2" : "flex-1"} transition-all`}>
          <ChatPanel messages={messages} onSend={handleSend} onSuggestionClick={handleSuggestionClick} loading={agentLoading}
            placeholder={phase === "outline" ? "tell me what to change" : "Answer the AI's questions..."}
            showProceed={phase === "complete"} onProceedClick={() => navigate(`/assignments/${id}/write`)} />
        </div>
        {showGraph && (
          <div className="flex-1 sm:w-1/2">
            <NodeGraph assignmentId={id!} sectionId={selectedSection} onNodeClick={(nid) => console.log("Node:", nid)} />
          </div>
        )}
      </div>

      {/* Section tabs at bottom */}
      {phase === "complete" && sections.length > 0 && (
        <div className="mt-3 sm:mt-4 bg-white rounded-2xl border border-gray-200 p-3 sm:p-4">
          <h3 className="text-xs sm:text-sm font-semibold text-gray-700 mb-2 sm:mb-3">Sections ({sections.length})</h3>
          <div className="flex gap-1.5 sm:gap-2 flex-wrap">
            {sections.map((s, i) => (
              <button key={i} onClick={() => setSelectedSection(selectedSection === `section-${i}` ? null : `section-${i}`)} className={`flex items-center gap-1.5 px-2.5 py-1 sm:px-3 sm:py-1.5 rounded-lg text-xs sm:text-sm border transition-colors ${selectedSection === `section-${i}` ? "bg-indigo-50 border-indigo-300 text-indigo-700" : "bg-white border-gray-200 text-gray-600 hover:bg-gray-50"}`}>
                <FileText className="w-3 h-3 sm:w-3.5 sm:h-3.5" />
                <span className="truncate max-w-[120px] sm:max-w-none">{s.title}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
