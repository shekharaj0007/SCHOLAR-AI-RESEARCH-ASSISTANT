import { useState, useEffect } from "react";
import {
  Upload,
  X,
  Search,
  BookOpen,
  FileText,
  Compass,
  FlaskConical,
  Library,
} from "lucide-react";
import axios from "axios";
import { API_BASE } from "../config";

const NAV = [
  { id: "library", label: "Library", icon: Library },
  { id: "discover", label: "Discover", icon: Compass },
  { id: "lab", label: "Research Lab", icon: FlaskConical },
];

export default function Sidebar({
  papers,
  activeId,
  view,
  onViewChange,
  onSelect,
  onDelete,
  onUploadClick,
}) {
  const [query, setQuery] = useState("");
  const [online, setOnline] = useState(true);
  const [apiKeyOk, setApiKeyOk] = useState(true);
  const [apiKeyMsg, setApiKeyMsg] = useState("");
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    axios
      .get(`${API_BASE}/health`)
      .then((r) => {
        setOnline(true);
        setDemoMode(!!r.data.demo_mode);
        setApiKeyOk(r.data.api_key_valid !== false || r.data.demo_mode);
        setApiKeyMsg(r.data.api_key_message || "");
      })
      .catch(() => setOnline(false));
  }, []);

  const filtered = papers.filter((p) =>
    p.filename.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="brand-row">
          <div className="brand-icon">
            <BookOpen size={20} />
          </div>
          <div>
            <p className="brand-mark">Scholar</p>
            <p className="brand-sub">Research Scientist Assistant</p>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            className={`nav-item ${view === id ? "active" : ""}`}
            onClick={() => onViewChange(id)}
          >
            <Icon size={16} />
            {label}
          </button>
        ))}
      </nav>

      {view === "library" && (
        <>
          <div className="search-wrap">
            <Search size={14} />
            <input
              className="search-input"
              placeholder="Search papers…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>

          <button className="upload-trigger" onClick={onUploadClick}>
            <Upload size={15} />
            Upload PDF
          </button>

          <div className="shelf">
            {papers.length === 0 && (
              <div className="shelf-empty">
                <div className="shelf-empty-icon">
                  <FileText size={22} />
                </div>
                Your library is empty. Upload or import a paper to get started.
              </div>
            )}

            {papers.length > 0 && filtered.length === 0 && (
              <p className="shelf-empty">No papers match "{query}"</p>
            )}

            {filtered.map((p) => (
              <div
                key={p.id}
                className={`index-card ${p.id === activeId ? "active" : ""}`}
                onClick={() => onSelect(p.id)}
              >
                <p className="index-card-title">{p.filename}</p>
                <div className="index-card-meta">
                  <span className="meta-badge">{p.page_count} pages</span>
                  {p.source === "arxiv" && <span className="meta-badge">arXiv</span>}
                  <span className={`meta-badge ${p.has_summary ? "ready" : ""}`}>
                    {p.has_summary ? "Summarized" : "New"}
                  </span>
                  {p.is_indexed && <span className="meta-badge ready">Indexed</span>}
                </div>
                <button
                  className="delete-btn"
                  title="Remove paper"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(p.id);
                  }}
                >
                  <X size={13} />
                </button>
              </div>
            ))}
          </div>
        </>
      )}

      {view !== "library" && (
        <div className="sidebar-info">
          {view === "discover" && (
            <p>Search arXiv & Semantic Scholar, then import papers into your library.</p>
          )}
          {view === "lab" && (
            <p>Run gap analysis, generate hypotheses with critic review, and synthesize literature.</p>
          )}
        </div>
      )}

      <div className="sidebar-footer">
        <span className={`status-dot ${online && apiKeyOk ? "" : "offline"}`} />
        {!online
          ? "Backend offline — start the server"
          : demoMode
            ? "Demo mode — local placeholders"
            : !apiKeyOk
              ? apiKeyMsg || "Invalid API key — edit backend/.env"
              : "Backend connected"}
      </div>
    </aside>
  );
}
