"""
Multi-agent research pipeline: generator → critic → (optional) reviewer.
"""
import ai_utils
import storage
from knowledge import vector_store


def _build_literature_context(paper_ids: list[str] | None, query: str) -> str:
    parts = []
    if query:
        chunks = vector_store.retrieve_corpus(query, top_k=10)
        for c in chunks:
            parts.append(c["text"])
    if paper_ids:
        for pid in paper_ids:
            paper = storage.get_paper(pid)
            if paper and paper.get("summary"):
                s = paper["summary"]
                parts.append(
                    f"Paper: {s.get('title', paper['filename'])}\n"
                    f"Problem: {s.get('problem_statement', '')}\n"
                    f"Contributions: {s.get('key_contributions', [])}\n"
                    f"Limitations: {s.get('limitations', [])}"
                )
    return "\n\n---\n\n".join(parts) if parts else "No indexed literature context available."


def run_gap_analysis(paper_ids: list[str], focus: str = "") -> dict:
    summaries = []
    for pid in paper_ids:
        paper = storage.get_paper(pid)
        if paper and paper.get("summary"):
            summaries.append({"paper_id": pid, "filename": paper["filename"], **paper["summary"]})
    if not summaries:
        raise ValueError("No summarized papers in selection. Generate summaries first.")
    result = ai_utils.detect_gaps(summaries, focus)
    storage.save_memory("gap_analysis", {"paper_ids": paper_ids, "focus": focus}, result)
    storage.audit("gap_analysis", {"paper_ids": paper_ids}, result)
    return result


def run_hypothesis_pipeline(
    paper_ids: list[str],
    topic: str,
    require_approval: bool = False,
) -> dict:
    context = _build_literature_context(paper_ids, topic)
    generated = ai_utils.generate_hypotheses(context, topic)
    critiqued = ai_utils.critique_hypotheses(generated, context)
    result = {
        "topic": topic,
        "paper_ids": paper_ids,
        "hypotheses": generated.get("hypotheses", []),
        "critique": critiqued,
        "status": "pending_approval" if require_approval else "complete",
    }
    storage.save_memory("hypothesis_run", {"topic": topic, "paper_ids": paper_ids}, result)
    storage.audit("hypothesis_pipeline", {"topic": topic}, {"count": len(result["hypotheses"])})
    return result


def run_literature_synthesis(paper_ids: list[str]) -> dict:
    summaries = []
    for pid in paper_ids:
        paper = storage.get_paper(pid)
        if paper and paper.get("summary"):
            summaries.append(paper["summary"])
    if len(summaries) < 2:
        raise ValueError("Need at least 2 summarized papers for synthesis.")
    result = ai_utils.synthesize_literature(summaries)
    storage.audit("literature_synthesis", {"paper_ids": paper_ids}, {"themes": len(result.get("themes", []))})
    return result
