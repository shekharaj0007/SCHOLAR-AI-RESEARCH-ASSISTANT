import {
  Sparkles,
  Target,
  FlaskConical,
  Trophy,
  BarChart3,
  AlertTriangle,
  Tag,
  RefreshCw,
} from "lucide-react";

const SECTIONS = [
  { key: "problem_statement", label: "Problem", icon: Target, tone: "problem" },
  { key: "methodology", label: "Methodology", icon: FlaskConical, tone: "method" },
  { key: "key_contributions", label: "Key contributions", icon: Trophy, tone: "contrib", list: true },
  { key: "key_results", label: "Key results", icon: BarChart3, tone: "results", list: true },
  { key: "limitations", label: "Limitations", icon: AlertTriangle, tone: "limits", list: true },
];

export default function SummaryTab({ summary, loading, error, onGenerate }) {
  if (loading) {
    return (
      <div className="empty-action">
        <div className="empty-action-icon">
          <span className="spinner" style={{ width: 28, height: 28, borderWidth: 3 }} />
        </div>
        <h3>Analyzing the paper…</h3>
        <p>Reading through the text and drafting a structured summary.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="empty-action">
        <p className="status-line error">{error}</p>
        <button className="btn" style={{ marginTop: 16 }} onClick={onGenerate}>
          <RefreshCw size={15} />
          Try again
        </button>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="empty-action">
        <div className="empty-action-icon">
          <Sparkles size={28} />
        </div>
        <h3>Generate a structured summary</h3>
        <p>
          Get a breakdown of this paper's problem statement, methodology,
          key contributions, results, and limitations.
        </p>
        <button className="btn" onClick={onGenerate}>
          <Sparkles size={15} />
          Generate summary
        </button>
      </div>
    );
  }

  return (
    <div>
      {summary.one_line_summary && (
        <div className="summary-hero">
          <p className="one-liner">{summary.one_line_summary}</p>
        </div>
      )}

      <div className="summary-grid">
        {SECTIONS.map(({ key, label, icon: Icon, tone, list }) => {
          const value = summary[key];
          if (!value || (list && value.length === 0)) return null;

          return (
            <div className="summary-section" key={key}>
              <div className="summary-section-header">
                <div className={`summary-section-icon ${tone}`}>
                  <Icon size={16} />
                </div>
                <p className="summary-label">{label}</p>
              </div>
              {list ? (
                <ul className="summary-list">
                  {value.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              ) : (
                <p>{value}</p>
              )}
            </div>
          );
        })}

        {summary.keywords?.length > 0 && (
          <div className="summary-section">
            <div className="summary-section-header">
              <div className="summary-section-icon keywords">
                <Tag size={16} />
              </div>
              <p className="summary-label">Keywords</p>
            </div>
            <div className="chip-row">
              {summary.keywords.map((k, i) => (
                <span className="chip" key={i}>
                  {k}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
