import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { FileText, Plus, Brain, Loader2 } from "lucide-react";

interface Assignment {
  id: string;
  title: string;
  status: string;
  section_count: number;
  created_at: string;
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/assignments/").then((res) => {
      setAssignments(res.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const statusColor = (status: string) => {
    switch (status) {
      case "brainstorming": return "text-blue-600 bg-blue-50";
      case "analyzed": return "text-green-600 bg-green-50";
      case "uploaded": return "text-gray-600 bg-gray-100";
      default: return "text-gray-600 bg-gray-100";
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-500 mt-1">Welcome back, {user?.display_name || user?.email}</p>
        </div>
        <Link
          to="/upload"
          className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2.5 rounded-lg font-medium hover:bg-indigo-700 transition-colors"
        >
          <Plus className="w-5 h-5" />
          New Assignment
        </Link>
      </div>

      {/* Assignments */}
      <div>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Your Assignments</h2>
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
          </div>
        ) : assignments.length === 0 ? (
          <div className="bg-white rounded-2xl border border-gray-200 p-12 text-center">
            <FileText className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No assignments yet</h3>
            <p className="text-gray-500 mb-6">Upload your first assignment to get started with AI-powered brainstorming and writing.</p>
            <Link to="/upload" className="inline-flex items-center gap-2 bg-indigo-600 text-white px-4 py-2.5 rounded-lg font-medium hover:bg-indigo-700 transition-colors">
              <Plus className="w-5 h-5" />
              Upload Assignment
            </Link>
          </div>
        ) : (
          <div className="grid gap-4">
            {assignments.map((a) => (
              <div
                key={a.id}
                className="bg-white rounded-2xl border border-gray-200 p-5 hover:shadow-md transition-shadow flex items-center justify-between"
              >
                <Link to={`/assignments/${a.id}/brainstorm`} className="flex items-center gap-4 flex-1 min-w-0">
                  <div className="w-10 h-10 bg-indigo-50 rounded-lg flex items-center justify-center flex-shrink-0">
                    <FileText className="w-5 h-5 text-indigo-600" />
                  </div>
                  <div className="min-w-0">
                    <h3 className="font-medium text-gray-900 truncate">{a.title}</h3>
                    <p className="text-sm text-gray-500">
                      {a.status === "brainstorming" ? "In progress" : a.section_count > 0 ? `${a.section_count} sections` : "Not yet analyzed"} · {new Date(a.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </Link>
                <div className="flex items-center gap-2 flex-shrink-0 ml-3">
                  <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${statusColor(a.status)}`}>
                    {a.status}
                  </span>
                  {a.status === "brainstorming" && (
                    <Link to={`/assignments/${a.id}/brainstorm`} className="text-xs font-medium text-indigo-600 hover:underline whitespace-nowrap">
                      Continue →
                    </Link>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
