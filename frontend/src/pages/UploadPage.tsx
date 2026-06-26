import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { Upload, FileText, Loader2, ArrowRight } from "lucide-react";

export default function UploadPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [assignment, setAssignment] = useState<any>(null);

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title || file.name);
    const res = await api.post("/assignments/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setAssignment(res.data);
    setUploading(false);
  };

  const handleAnalyze = async () => {
    if (!assignment) return;
    setAnalyzing(true);
    await api.post(`/assignments/${assignment.id}/analyze`);
    setAnalyzing(false);
    navigate(`/assignments/${assignment.id}/brainstorm`);
  };

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Upload Assignment</h1>
        <p className="text-gray-500 mt-1">Upload the assignment you need help with.</p>
      </div>

      {/* File picker */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Title (optional)</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., History Essay Week 6"
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>

        <label className="flex flex-col items-center justify-center border-2 border-dashed border-gray-300 rounded-xl p-8 cursor-pointer hover:border-indigo-400 transition-colors">
          <Upload className="w-8 h-8 text-gray-400 mb-2" />
          <span className="text-sm text-gray-600">{file ? file.name : "Click to select a PDF, DOCX, or TXT file"}</span>
          <input
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="hidden"
          />
        </label>

        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className="w-full flex items-center justify-center gap-2 bg-indigo-600 text-white py-2.5 rounded-lg font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {uploading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Upload className="w-5 h-5" />}
          {uploading ? "Uploading..." : "Upload"}
        </button>
      </div>

      {/* After upload */}
      {assignment && !analyzing && (
        <div className="bg-white rounded-2xl border border-gray-200 p-6 space-y-4">
          <div className="flex items-center gap-3">
            <FileText className="w-6 h-6 text-indigo-600" />
            <div>
              <h3 className="font-medium text-gray-900">{assignment.title}</h3>
              <p className="text-sm text-gray-500">{assignment.filename}</p>
            </div>
          </div>
          <button
            onClick={handleAnalyze}
            className="w-full flex items-center justify-center gap-2 bg-green-600 text-white py-2.5 rounded-lg font-medium hover:bg-green-700 transition-colors"
          >
            Analyze Requirements <ArrowRight className="w-5 h-5" />
          </button>
        </div>
      )}

      {analyzing && (
        <div className="bg-white rounded-2xl border border-gray-200 p-8 text-center space-y-3">
          <Loader2 className="w-8 h-8 animate-spin text-indigo-600 mx-auto" />
          <p className="text-gray-600 font-medium">Analyzing assignment requirements...</p>
          <p className="text-sm text-gray-400">Extracting key topics, constraints, and grading criteria</p>
        </div>
      )}
    </div>
  );
}
