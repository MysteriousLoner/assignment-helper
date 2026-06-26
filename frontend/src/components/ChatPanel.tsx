import { useState, useRef, useEffect, useCallback } from "react";
import { Send, Bot, User, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";

interface Message {
  role: "user" | "agent";
  content: string;
  suggestions?: string[];
}

interface ChatPanelProps {
  messages: Message[];
  onSend: (message: string) => void;
  onSuggestionClick?: (suggestion: string) => void;
  loading?: boolean;
  placeholder?: string;
  showProceed?: boolean;
  onProceedClick?: () => void;
}

// Custom link component to open in new tab
function LinkRenderer({ href, children }: { href?: string; children?: React.ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className="text-indigo-600 underline hover:text-indigo-800">
      {children}
    </a>
  );
}

const renderers = {
  a: LinkRenderer,
};

export default function ChatPanel({ messages, onSend, onSuggestionClick, loading, placeholder, showProceed, onProceedClick }: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [inputHovered, setInputHovered] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    onSend(input.trim());
    setInput("");
  };

  return (
    <div className="flex flex-col h-full bg-white rounded-2xl border border-gray-200 overflow-hidden">
      <div className="flex-1 overflow-y-auto p-3 sm:p-4 space-y-3 sm:space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-400 py-12">
            <Bot className="w-10 h-10 mx-auto mb-3 text-gray-300" />
            <p className="text-sm">{placeholder || "Chat with the AI assistant"}</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}>
            {msg.role === "agent" && (
              <div className="w-8 h-8 bg-indigo-100 rounded-lg flex items-center justify-center flex-shrink-0">
                <Bot className="w-4 h-4 text-indigo-600" />
              </div>
            )}
            <div
              className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-2.5 text-sm break-words whitespace-pre-wrap overflow-hidden ${
                msg.role === "user"
                  ? "bg-indigo-600 text-white rounded-br-md"
                  : "bg-gray-100 text-gray-800 rounded-bl-md"
              }`}
            >
              {msg.role === "agent" ? (
                <div className="prose prose-sm max-w-none [&_p]:my-1 [&_pre]:overflow-x-auto">
                  <ReactMarkdown components={renderers}>{msg.content}</ReactMarkdown>
                </div>
              ) : (
                msg.content
              )}
              {msg.suggestions && msg.suggestions.length > 0 && onSuggestionClick && (
                <div className="mt-3 pt-2 border-t border-gray-200">
                  <p className="text-[10px] uppercase tracking-wider text-gray-400 font-medium mb-1.5">Suggested directions</p>
                  <div className="flex flex-wrap gap-1.5">
                    {msg.suggestions.map((s, si) => (
                      <button
                        key={si}
                        onClick={() => onSuggestionClick(s)}
                        className="px-2.5 py-1 text-xs bg-gray-50 text-gray-700 rounded-full border border-gray-200 hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-700 transition-colors cursor-pointer"
                      >
                        {s.length > 120 ? s.slice(0, 120) + "…" : s}
                      </button>
                    ))}
                  </div>
                  <p
                    onMouseEnter={() => setInputHovered(true)}
                    onMouseLeave={() => setInputHovered(false)}
                    className="text-[10px] text-gray-400 text-center mt-2 cursor-default"
                  >
                    or type your own take in the chat interface below
                  </p>
                </div>
              )}
            </div>
            {msg.role === "user" && (
              <div className="w-8 h-8 bg-gray-200 rounded-lg flex items-center justify-center flex-shrink-0">
                <User className="w-4 h-4 text-gray-600" />
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 bg-indigo-100 rounded-lg flex items-center justify-center">
              <Bot className="w-4 h-4 text-indigo-600" />
            </div>
            <div className="bg-gray-100 rounded-2xl rounded-bl-md px-4 py-2.5">
              <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
      <form onSubmit={handleSubmit} className="border-t border-gray-200 p-4 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={placeholder || "Type your message..."}
          disabled={loading}
          className={`flex-1 px-3 py-2 border rounded-lg focus:ring-2 focus:ring-indigo-500 outline-none text-sm disabled:opacity-50 transition-all ${
            inputHovered ? "border-indigo-400 ring-2 ring-indigo-200" : "border-gray-300 focus:border-indigo-500"
          }`}
        />
        {showProceed && (
          <button
            type="button"
            onClick={() => onProceedClick?.()}
            disabled={loading}
            className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Proceed
          </button>
        )}
        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
