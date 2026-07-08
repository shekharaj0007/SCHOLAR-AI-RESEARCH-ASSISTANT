import { useState, useEffect } from "react";
import { FileText, CheckCircle, Sparkles, Quote, MessageCircle } from "lucide-react";
import SummaryTab from "./SummaryTab";
import CitationsTab from "./CitationsTab";
import AskTab from "./AskTab";
import { getPaper, summarizePaper, extractCitations } from "../api";

const TABS = [
  { id: "Summary", icon: Sparkles },
  { id: "Citations", icon: Quote },
  { id: "Ask", icon: MessageCircle },
];

export default function PaperView({ paperId, onPaperUpdated }) {
  const [paper, setPaper] = useState(null);
  const [tab, setTab] = useState("Summary");
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summaryError, setSummaryError] = useState(null);
  const [citationsLoading, setCitationsLoading] = useState(false);
  const [citationsError, setCitationsError] = useState(null);

  useEffect(() => {
    setTab("Summary");
    setPaper(null);
    getPaper(paperId).then(setPaper);
  }, [paperId]);

  const handleSummarize = async () => {
    setSummaryLoading(true);
    setSummaryError(null);
    try {
      const summary = await summarizePaper(paperId);
      setPaper((p) => ({ ...p, summary }));
      onPaperUpdated?.();
    } catch (e) {
      setSummaryError(e.response?.data?.detail || "Summarization failed.");
    } finally {
      setSummaryLoading(false);
    }
  };

  const handleExtractCitations = async () => {
    setCitationsLoading(true);
    setCitationsError(null);
    try {
      const citations = await extractCitations(paperId);
      setPaper((p) => ({ ...p, citations }));
      onPaperUpdated?.();
    } catch (e) {
      setCitationsError(e.response?.data?.detail || "Citation extraction failed.");
    } finally {
      setCitationsLoading(false);
    }
  };

  if (!paper) {
    return (
      <div className="paper-view">
        <div className="skeleton skeleton-title" />
        <div className="skeleton skeleton-meta" />
        <div className="skeleton skeleton-block" />
      </div>
    );
  }

  return (
    <div className="paper-view">
      <div className="paper-header">
        <h1 className="paper-title">{paper.summary?.title || paper.filename}</h1>
        <div className="paper-meta-row">
          <span className="paper-meta">
            <FileText size={12} style={{ verticalAlign: -2, marginRight: 4 }} />
            {paper.filename} · {paper.page_count} pages
          </span>
          {paper.summary && (
            <span className="pill success">
              <CheckCircle size={12} />
              Summarized
            </span>
          )}
          {paper.citations?.length > 0 && (
            <span className="pill neutral">
              {paper.citations.length} citations
            </span>
          )}
        </div>
      </div>

      <div className="folder-tabs">
        {TABS.map(({ id, icon: Icon }) => (
          <button
            key={id}
            className={`folder-tab ${tab === id ? "active" : ""}`}
            onClick={() => setTab(id)}
          >
            <Icon size={15} />
            {id}
          </button>
        ))}
      </div>

      <div className="tab-content">
        {tab === "Summary" && (
          <SummaryTab
            summary={paper.summary}
            loading={summaryLoading}
            error={summaryError}
            onGenerate={handleSummarize}
          />
        )}
        {tab === "Citations" && (
          <CitationsTab
            citations={paper.citations}
            loading={citationsLoading}
            error={citationsError}
            onGenerate={handleExtractCitations}
          />
        )}
        {tab === "Ask" && <AskTab paperId={paperId} />}
      </div>
    </div>
  );
}
