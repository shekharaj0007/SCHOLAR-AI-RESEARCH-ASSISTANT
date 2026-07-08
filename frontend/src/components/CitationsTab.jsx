import { useState } from "react";
import { Quote, Search, RefreshCw } from "lucide-react";

export default function CitationsTab({ citations, loading, error, onGenerate }) {
  const [query, setQuery] = useState("");

  if (loading) {
    return (
      <div className="empty-action">
        <div className="empty-action-icon">
          <span className="spinner" style={{ width: 28, height: 28, borderWidth: 3 }} />
        </div>
        <h3>Extracting citations…</h3>
        <p>Locating the reference list and parsing each entry.</p>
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

  if (!citations) {
    return (
      <div className="empty-action">
        <div className="empty-action-icon">
          <Quote size={28} />
        </div>
        <h3>Extract citations</h3>
        <p>
          Parse the paper's reference list into structured entries with
          authors, titles, venues, and years.
        </p>
        <button className="btn" onClick={onGenerate}>
          <Quote size={15} />
          Extract citations
        </button>
      </div>
    );
  }

  if (citations.length === 0) {
    return (
      <div className="empty-action">
        <p style={{ color: "var(--text-muted)" }}>
          No reference section was found in this PDF.
        </p>
      </div>
    );
  }

  const filtered = citations.filter((c) => {
    const haystack = [c.title, c.authors, c.venue, c.year]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return haystack.includes(query.toLowerCase());
  });

  return (
    <div>
      <div className="citations-header">
        <span className="citations-count">
          {filtered.length} of {citations.length} references
        </span>
        <div className="citations-search">
          <Search size={14} />
          <input
            placeholder="Filter by title, author, venue…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      <div className="citation-grid">
        {filtered.map((c, i) => (
          <div className="citation-card" key={i}>
            <span className="citation-index">[{c.index ?? i + 1}]</span>
            <p className="citation-title">{c.title || "Untitled"}</p>
            {c.authors && <p className="citation-authors">{c.authors}</p>}
            <span className="citation-venue">
              {[c.venue, c.year].filter(Boolean).join(" · ")}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
