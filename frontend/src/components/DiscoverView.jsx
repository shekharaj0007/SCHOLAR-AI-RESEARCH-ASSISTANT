import { useState } from "react";
import { Search, Download, ExternalLink, BookMarked } from "lucide-react";
import { searchLiterature, importArxiv } from "../api";

export default function DiscoverView({ onImported, onToast }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [importing, setImporting] = useState(null);
  const [error, setError] = useState(null);

  const search = async (e) => {
    e?.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await searchLiterature(query.trim());
      setResults(data);
    } catch (err) {
      setError(err.response?.data?.detail || "Search failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleImport = async (item) => {
    const arxivId =
      item.source === "arxiv" || item.pdf_url
        ? item.external_id
        : null;
    if (!arxivId) {
      onToast?.({ type: "error", message: "Only arXiv papers can be imported directly." });
      return;
    }
    setImporting(item.external_id);
    try {
      const paper = await importArxiv(arxivId);
      onToast?.({ type: "success", message: `Imported "${item.title?.slice(0, 50)}…"` });
      onImported?.(paper.id);
    } catch (err) {
      onToast?.({ type: "error", message: err.response?.data?.detail || "Import failed." });
    } finally {
      setImporting(null);
    }
  };

  return (
    <div className="discover-view">
      <div className="view-header">
        <h1>Discover Literature</h1>
        <p className="view-sub">
          Search arXiv and Semantic Scholar. Import papers directly into your library.
        </p>
      </div>

      <form className="discover-search" onSubmit={search}>
        <Search size={18} />
        <input
          placeholder="e.g. retrieval augmented generation hallucination"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Searching…" : "Search"}
        </button>
      </form>

      {error && <p className="status-line error">{error}</p>}

      {results && (
        <div className="discover-meta">
          Found {results.results.length} papers
          {results.arxiv_count > 0 && ` · ${results.arxiv_count} from arXiv`}
          {results.s2_count > 0 && ` · ${results.s2_count} from Semantic Scholar`}
        </div>
      )}

      <div className="discover-results">
        {(results?.results || []).map((item, i) => (
          <article className="discover-card" key={`${item.source}-${item.external_id}-${i}`}>
            <div className="discover-card-top">
              <span className={`source-badge ${item.source}`}>
                {item.source === "arxiv" ? "arXiv" : "S2"}
              </span>
              {item.year && <span className="discover-year">{item.year}</span>}
              {item.citation_count != null && (
                <span className="discover-cites">{item.citation_count} citations</span>
              )}
            </div>
            <h3 className="discover-title">{item.title}</h3>
            <p className="discover-authors">
              {(item.authors || []).slice(0, 4).join(", ")}
              {(item.authors || []).length > 4 && " et al."}
            </p>
            {item.abstract && (
              <p className="discover-abstract">{item.abstract.slice(0, 280)}…</p>
            )}
            <div className="discover-actions">
              {(item.source === "arxiv" || item.pdf_url) && (
                <button
                  className="btn btn-sm"
                  disabled={importing === item.external_id}
                  onClick={() => handleImport(item)}
                >
                  <Download size={14} />
                  {importing === item.external_id ? "Importing…" : "Import to library"}
                </button>
              )}
              {item.url && (
                <a className="btn btn-ghost btn-sm" href={item.url} target="_blank" rel="noreferrer">
                  <ExternalLink size={14} />
                  View
                </a>
              )}
            </div>
          </article>
        ))}
      </div>

      {!results && !loading && (
        <div className="discover-empty">
          <BookMarked size={40} />
          <p>Search across millions of papers to find relevant research.</p>
        </div>
      )}
    </div>
  );
}
