import { useState, useEffect, useRef, useCallback } from "react";
import {
  FileUp,
  Sparkles,
  BookOpen,
  MessageCircle,
  Quote,
  Compass,
  FlaskConical,
} from "lucide-react";
import Sidebar from "./components/Sidebar";
import PaperView from "./components/PaperView";
import DiscoverView from "./components/DiscoverView";
import ResearchLab from "./components/ResearchLab";
import { listPapers, uploadPaper, deletePaper } from "./api";

const FEATURES = [
  { icon: Compass, tone: "blue", title: "Literature Search", desc: "arXiv + Semantic Scholar integration." },
  { icon: Sparkles, tone: "blue", title: "Smart Summaries", desc: "Structured problem, method, and results." },
  { icon: FlaskConical, tone: "gold", title: "Research Lab", desc: "Gap detection & hypothesis generation." },
  { icon: MessageCircle, tone: "green", title: "RAG Q&A", desc: "Vector retrieval — no more truncation." },
];

export default function App() {
  const [papers, setPapers] = useState([]);
  const [view, setView] = useState("library");
  const [activeId, setActiveId] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [toast, setToast] = useState(null);
  const fileInputRef = useRef(null);

  const refreshPapers = useCallback(() => {
    listPapers().then(setPapers);
  }, []);

  useEffect(() => {
    refreshPapers();
  }, [refreshPapers]);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  const showToast = (t) => setToast(t);

  const handleFile = async (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setUploadError("Only PDF files are supported.");
      return;
    }
    setUploading(true);
    setUploadError(null);
    try {
      const result = await uploadPaper(file);
      refreshPapers();
      setView("library");
      setActiveId(result.id);
      showToast({ type: "success", message: `"${file.name}" uploaded & indexed` });
    } catch (e) {
      const msg = e.response?.data?.detail || "Upload failed.";
      setUploadError(msg);
      showToast({ type: "error", message: msg });
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id) => {
    await deletePaper(id);
    if (activeId === id) setActiveId(null);
    refreshPapers();
  };

  const handleImported = (id) => {
    refreshPapers();
    setView("library");
    setActiveId(id);
  };

  const handleViewChange = (v) => {
    setView(v);
    if (v !== "library") setActiveId(null);
  };

  const renderMain = () => {
    if (view === "discover") {
      return <DiscoverView onImported={handleImported} onToast={showToast} />;
    }
    if (view === "lab") {
      return <ResearchLab papers={papers} onToast={showToast} />;
    }
    if (activeId) {
      return <PaperView paperId={activeId} onPaperUpdated={refreshPapers} />;
    }
    return (
      <div className="empty-state">
        <div className="empty-hero">
          <span className="empty-badge">
            <BookOpen size={12} />
            AI Research Scientist Assistant
          </span>
          <h1>From literature to hypothesis</h1>
          <p className="lead">
            Search papers, build a knowledge base, detect gaps, generate hypotheses
            with multi-agent critique — all grounded in real research.
          </p>
        </div>

        <div
          className={`dropzone ${dragging ? "dragging" : ""}`}
          onClick={() => !uploading && fileInputRef.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFile(e.dataTransfer.files[0]);
          }}
        >
          <div className="dropzone-icon">
            {uploading ? (
              <span className="spinner" style={{ width: 24, height: 24, borderWidth: 3 }} />
            ) : (
              <FileUp size={24} />
            )}
          </div>
          <p className="dropzone-title">
            {uploading ? "Uploading & indexing…" : "Drop your PDF here"}
          </p>
          <p className="dropzone-hint">
            {uploading ? "Chunking text for vector retrieval" : "or click to browse · try Discover for arXiv"}
          </p>
        </div>

        {uploadError && <p className="status-line error">{uploadError}</p>}

        <div className="feature-grid">
          {FEATURES.map(({ icon: Icon, tone, title, desc }) => (
            <div className="feature-card" key={title}>
              <div className={`feature-icon ${tone}`}>
                <Icon size={18} />
              </div>
              <h3>{title}</h3>
              <p>{desc}</p>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="app-shell">
      <Sidebar
        papers={papers}
        activeId={activeId}
        view={view}
        onViewChange={handleViewChange}
        onSelect={(id) => { setView("library"); setActiveId(id); }}
        onDelete={handleDelete}
        onUploadClick={() => fileInputRef.current?.click()}
      />

      <input
        ref={fileInputRef}
        type="file"
        accept="application/pdf"
        style={{ display: "none" }}
        onChange={(e) => {
          handleFile(e.target.files[0]);
          e.target.value = "";
        }}
      />

      <main className="main-panel">{renderMain()}</main>

      {toast && (
        <div className={`toast ${toast.type === "error" ? "error" : ""}`}>
          {toast.type === "success" && <Sparkles size={16} />}
          {toast.message}
        </div>
      )}
    </div>
  );
}
