import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../services/api";
import ReactMarkdown from "react-markdown";
import { Loader2, ArrowLeft, FileText, RefreshCw, Check } from "lucide-react";

interface Section {
  id: string;
  title: string;
  description: string;
  order: number;
  status: string;
  content: string | null;
}

export default function WriterPage() {
  const { id } = useParams<{ id: string }>();
  const [assignment, setAssignment] = useState<any>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [selectedSection, setSelectedSection] = useState<Section | null>(null);
  const [generating, setGenerating] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    api.get(`/assignments/${id}`).then((res) => {
      setAssignment(res.data);
      const secs = (res.data.sections || []).sort((a: any, b: any) => a.order - b.order);
      setSections(secs);
      if (secs.length > 0) setSelectedSection(secs[0]);
      setLoading(false);
    });
  }, [id]);

  const handleGenerate = async (section: Section) => {
    setGenerating(true);
    setSelectedSection({ ...section, status: "generating" });
    try {
      const res = await api.post(`/sections/${section.id}/generate`);
      const updated = { ...section, content: res.data.content, status: "complete" };
      setSections((prev) => prev.map((s) => (s.id === section.id ? updated : s)));
      setSelectedSection(updated);
    } catch (err) {
      console.error("Generation failed", err);
    }
    setGenerating(false);
  };

  if (loading) {
    return <div className="flex items-center justify-center min-h-[60vh]"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>;
  }

  return (
    <div className="space-y-6">
      {/* Back button */}
      <Link to={`/assignments/${id}/brainstorm`} className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700">
        <ArrowLeft className="w-4 h-4" />
        Back to Brainstorming
      </Link>

      <div>
        <h1 className="text-2xl font-bold text-gray-900">{assignment?.title || "Write Assignment"}</h1>
        <p className="text-gray-500 mt-1">Generate and refine each section of your assignment.</p>
      </div>

      <div className="flex gap-6">
        {/* Section sidebar */}
        <div className="w-64 flex-shrink-0 space-y-2">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">Sections</h3>
          {sections.length === 0 ? (
            <p className="text-sm text-gray-400">No sections yet. Complete brainstorming first.</p>
          ) : (
            sections.map((s) => (
              <button
                key={s.id}
                onClick={() => setSelectedSection(s)}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                  selectedSection?.id === s.id
                    ? "bg-indigo-50 text-indigo-700 border border-indigo-200"
                    : "text-gray-600 hover:bg-gray-50 border border-transparent"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium truncate">{s.title}</span>
                  {s.status === "complete" && <Check className="w-3.5 h-3.5 text-green-500 flex-shrink-0" />}
                  {s.status === "generating" && <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-500 flex-shrink-0" />}
                </div>
              </button>
            ))
          )}
        </div>

        {/* Content area */}
        <div className="flex-1 min-w-0">
          {selectedSection ? (
            <div className="bg-white rounded-2xl border border-gray-200">
              <div className="p-6 border-b border-gray-100 flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold text-gray-900">{selectedSection.title}</h2>
                  {selectedSection.description && (
                    <p className="text-sm text-gray-500 mt-1">{selectedSection.description}</p>
                  )}
                </div>
                {!selectedSection.content && (
                  <button
                    onClick={() => handleGenerate(selectedSection)}
                    disabled={generating}
                    className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
                  >
                    {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                    Generate
                  </button>
                )}
                {selectedSection.content && (
                  <button
                    onClick={() => handleGenerate(selectedSection)}
                    disabled={generating}
                    className="flex items-center gap-2 text-sm text-gray-500 hover:text-indigo-600 transition-colors"
                  >
                    <RefreshCw className="w-4 h-4" />
                    Regenerate
                  </button>
                )}
              </div>
              <div className="p-6">
                {selectedSection.content ? (
                  <div className="prose prose-sm max-w-none">
                    <ReactMarkdown>{selectedSection.content}</ReactMarkdown>
                  </div>
                ) : (
                  <div className="text-center py-12 text-gray-400">
                    <FileText className="w-10 h-10 mx-auto mb-3 text-gray-300" />
                    <p>Click "Generate" to write this section using your writing style.</p>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-gray-200 p-12 text-center text-gray-400">
              <FileText className="w-10 h-10 mx-auto mb-3 text-gray-300" />
              <p>Select a section from the sidebar to begin writing.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
