import { useEffect, useState, useCallback } from "react";
import { api } from "../services/api";
import { User, Upload, Trash2, BookOpen, BarChart3 } from "lucide-react";

interface Profile {
  id: string;
  name: string;
  created_at: string;
  sample_count: number;
}

export default function ProfilePage() {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [uploading, setUploading] = useState(false);

  const loadProfiles = useCallback(async () => {
    const res = await api.get("/profiles");
    setProfiles(res.data);
  }, []);

  useEffect(() => { loadProfiles(); }, [loadProfiles]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);
    formData.append("profile_name", "Default");
    await api.post("/profiles/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setUploading(false);
    loadProfiles();
  };

  const handleDelete = async (id: string) => {
    await api.delete(`/profiles/${id}`);
    loadProfiles();
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Writing Profile</h1>
        <p className="text-gray-500 mt-1">Upload your past assignments so the AI can learn your writing style.</p>
      </div>

      {/* Upload */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Upload Past Assignment</h2>
        <label className="flex flex-col items-center justify-center border-2 border-dashed border-gray-300 rounded-xl p-8 cursor-pointer hover:border-indigo-400 transition-colors">
          <Upload className="w-8 h-8 text-gray-400 mb-2" />
          <span className="text-sm text-gray-600">{uploading ? "Uploading..." : "Click to upload a PDF or DOCX"}</span>
          <input type="file" accept=".pdf,.docx,.txt" onChange={handleUpload} className="hidden" disabled={uploading} />
        </label>
      </div>

      {/* Profiles list */}
      <div>
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Style Profiles</h2>
        {profiles.length === 0 ? (
          <div className="bg-white rounded-2xl border border-gray-200 p-12 text-center">
            <BookOpen className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">No profiles yet. Upload a past assignment to create one.</p>
          </div>
        ) : (
          <div className="space-y-3">
            {profiles.map((p) => (
              <div key={p.id} className="bg-white rounded-2xl border border-gray-200 p-5 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="w-10 h-10 bg-indigo-50 rounded-lg flex items-center justify-center">
                    <BarChart3 className="w-5 h-5 text-indigo-600" />
                  </div>
                  <div>
                    <h3 className="font-medium text-gray-900">{p.name}</h3>
                    <p className="text-sm text-gray-500">{p.sample_count} samples · {new Date(p.created_at).toLocaleDateString()}</p>
                  </div>
                </div>
                <button onClick={() => handleDelete(p.id)} className="p-2 text-gray-400 hover:text-red-500 transition-colors">
                  <Trash2 className="w-5 h-5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
