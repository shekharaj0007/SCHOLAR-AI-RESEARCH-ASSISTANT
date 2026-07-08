import { useState } from "react";
import {
  Lightbulb,
  Target,
  FlaskConical,
  AlertTriangle,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { analyzeGaps, generateHypotheses, synthesizeLiterature } from "../api";

const VERDICT_ICON = {
  promising: CheckCircle2,
  needs_revision: AlertTriangle,
  reject: XCircle,
};

export default function ResearchLab({ papers, onToast }) {
  const [selected, setSelected] = useState([]);
  const [topic, setTopic] = useState("");
  const [focus, setFocus] = useState("");
  const [gaps, setGaps] = useState(null);
  const [hypotheses, setHypotheses] = useState(null);
  const [synthesis, setSynthesis] = useState(null);
  const [loading, setLoading] = useState(null);

  const summarized = papers.filter((p) => p.has_summary);
  const toggle = (id) =>
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  const runGaps = async () => {
    if (selected.length === 0) return;
    setLoading("gaps");
    try {
      setGaps(await analyzeGaps(selected, focus));
    } catch (e) {
      onToast?.({ type: "error", message: e.response?.data?.detail || "Gap analysis failed." });
    } finally {
      setLoading(null);
    }
  };

  const runHypotheses = async () => {
    if (!topic.trim()) return;
    setLoading("hypotheses");
    try {
      setHypotheses(await generateHypotheses(selected, topic.trim(), true));
    } catch (e) {
      onToast?.({ type: "error", message: e.response?.data?.detail || "Hypothesis generation failed." });
    } finally {
      setLoading(null);
    }
  };

  const runSynthesis = async () => {
    if (selected.length < 2) return;
    setLoading("synthesis");
    try {
      setSynthesis(await synthesizeLiterature(selected));
    } catch (e) {
      onToast?.({ type: "error", message: e.response?.data?.detail || "Synthesis failed." });
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="lab-view">
      <div className="view-header">
        <h1>Research Lab</h1>
        <p className="view-sub">
          Multi-agent pipeline: gap detection → hypothesis generation → critic review.
        </p>
      </div>

      <section className="lab-section">
        <h2><Target size={18} /> Select papers</h2>
        <p className="lab-hint">Choose summarized papers from your library ({summarized.length} available).</p>
        <div className="paper-select-grid">
          {summarized.map((p) => (
            <label key={p.id} className={`paper-select ${selected.includes(p.id) ? "selected" : ""}`}>
              <input
                type="checkbox"
                checked={selected.includes(p.id)}
                onChange={() => toggle(p.id)}
              />
              <span>{p.filename}</span>
            </label>
          ))}
          {summarized.length === 0 && (
            <p className="lab-hint">Upload and summarize papers first to use the Research Lab.</p>
          )}
        </div>
      </section>

      <div className="lab-actions-row">
        <section className="lab-section lab-card">
          <h2><AlertTriangle size={18} /> Gap analysis</h2>
          <input
            className="lab-input"
            placeholder="Optional focus area (e.g. evaluation methods)"
            value={focus}
            onChange={(e) => setFocus(e.target.value)}
          />
          <button className="btn" onClick={runGaps} disabled={loading || selected.length === 0}>
            {loading === "gaps" ? "Analyzing…" : "Detect gaps"}
          </button>
          {gaps && (
            <div className="lab-results">
              {gaps.gaps?.map((g, i) => (
                <div className="gap-card" key={i}>
                  <span className={`priority ${g.priority}`}>{g.priority}</span>
                  <h4>{g.title}</h4>
                  <p>{g.description}</p>
                </div>
              ))}
              {gaps.contradictions?.length > 0 && (
                <div className="lab-subsection">
                  <h4>Contradictions</h4>
                  {gaps.contradictions.map((c, i) => (
                    <p key={i}><strong>{c.topic}:</strong> {c.positions?.join(" vs ")}</p>
                  ))}
                </div>
              )}
            </div>
          )}
        </section>

        <section className="lab-section lab-card">
          <h2><Lightbulb size={18} /> Hypothesis generator</h2>
          <input
            className="lab-input"
            placeholder="Research topic or question"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
          <button className="btn" onClick={runHypotheses} disabled={loading || !topic.trim()}>
            {loading === "hypotheses" ? "Generating…" : "Generate & critique"}
          </button>
          {hypotheses && (
            <div className="lab-results">
              {hypotheses.hypotheses?.map((h, i) => {
                const review = hypotheses.critique?.hypothesis_reviews?.find(
                  (r) => r.title === h.title
                );
                const VerdictIcon = VERDICT_ICON[review?.verdict] || AlertTriangle;
                return (
                  <div className="hypothesis-card" key={i}>
                    <div className="hypothesis-header">
                      <h4>{h.title}</h4>
                      {review && (
                        <span className={`verdict ${review.verdict}`}>
                          <VerdictIcon size={14} />
                          {review.verdict?.replace("_", " ")}
                        </span>
                      )}
                    </div>
                    <p className="hypothesis-q">{h.research_question}</p>
                    <p>{h.rationale}</p>
                    <div className="hypothesis-scores">
                      {review && (
                        <>
                          <span>Novelty: {review.novelty_score}/10</span>
                          <span>Feasibility: {review.feasibility_score}/10</span>
                        </>
                      )}
                      <span className="feasibility-tag">{h.feasibility}</span>
                    </div>
                  </div>
                );
              })}
              {hypotheses.critique?.recommended_next_steps && (
                <div className="lab-subsection">
                  <h4>Recommended next steps</h4>
                  <ul>{hypotheses.critique.recommended_next_steps.map((s, i) => <li key={i}>{s}</li>)}</ul>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      <section className="lab-section lab-card">
        <h2><FlaskConical size={18} /> Literature synthesis</h2>
        <p className="lab-hint">Combine 2+ summarized papers into a mini review.</p>
        <button className="btn" onClick={runSynthesis} disabled={loading || selected.length < 2}>
          {loading === "synthesis" ? "Synthesizing…" : "Synthesize selected papers"}
        </button>
        {synthesis && (
          <div className="lab-results synthesis-result">
            <p>{synthesis.overview}</p>
            {synthesis.themes?.map((t, i) => (
              <div key={i} className="theme-card">
                <h4>{t.name}</h4>
                <p>{t.summary}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
