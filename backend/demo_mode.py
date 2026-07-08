"""
Offline demo responses when no valid Anthropic API key is available.
Uses heuristics on the paper text — not real LLM output.
"""
import re


def _first_lines(text: str, n: int = 8) -> list[str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[:n]


def _guess_title(text: str) -> str:
    for line in _first_lines(text, 15):
        if 10 < len(line) < 200 and not line.lower().startswith("abstract"):
            return line
    return "Uploaded research paper"


def _snippet(text: str, max_len: int = 400) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    return clean[:max_len] + ("…" if len(clean) > max_len else "")


def summarize_paper(full_text: str) -> dict:
    title = _guess_title(full_text)
    intro = _snippet(full_text[200:2500] if len(full_text) > 200 else full_text)
    return {
        "title": title,
        "authors": ["Authors not parsed in demo mode"],
        "one_line_summary": f"Demo summary — add an Anthropic API key for AI-generated analysis of “{title[:60]}”.",
        "problem_statement": intro or "Enable a real API key to extract the problem statement automatically.",
        "key_contributions": [
            "Demo mode: structured summaries require ANTHROPIC_API_KEY in backend/.env",
            "Upload and indexing still work — vector search uses local embeddings",
        ],
        "methodology": "Demo mode cannot infer methodology. Set your API key at console.anthropic.com for full analysis.",
        "key_results": ["Results extraction disabled in demo mode."],
        "limitations": ["Demo responses are placeholders, not grounded LLM analysis."],
        "keywords": ["demo-mode", "research", "climate"],
    }


def extract_citations(full_text: str) -> list:
    refs_match = re.search(
        r"(?i)(references|bibliography)\s*\n([\s\S]{500,8000})$",
        full_text,
    )
    if not refs_match:
        return []

    block = refs_match.group(2)
    entries = re.split(r"\n\s*\[\d+\]|\n\s*\d+\.\s", block)
    citations = []
    for i, entry in enumerate(entries[:12], start=1):
        entry = entry.strip()
        if len(entry) < 20:
            continue
        year = re.search(r"\b(19|20)\d{2}\b", entry)
        citations.append(
            {
                "index": str(i),
                "authors": entry[:80].split(".")[0] if "." in entry[:80] else "Unknown",
                "title": _snippet(entry, 120),
                "year": year.group(0) if year else None,
                "venue": "Parsed from references (demo)",
            }
        )
    return citations


def answer_question(full_text: str, question: str, history: list | None = None) -> str:
    q = question.lower()
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", full_text))
    hits = [s for s in sentences if any(w in s.lower() for w in q.split() if len(w) > 3)][:3]
    if hits:
        return (
            "[Demo mode — keyword match, not Claude]\n\n"
            + "\n".join(f"• {h.strip()}" for h in hits)
            + "\n\nAdd ANTHROPIC_API_KEY for grounded Q&A."
        )
    return (
        "[Demo mode] Could not find a keyword match for that question. "
        "Add your Anthropic API key for real paper-grounded answers."
    )


def answer_question_rag(chunks: list[dict], question: str, history: list | None = None) -> str:
    combined = "\n".join(c["text"] for c in chunks)
    return answer_question(combined, question, history)


def detect_gaps(summaries: list[dict], focus: str = "") -> dict:
    titles = [s.get("title", "Paper") for s in summaries]
    return {
        "gaps": [
            {
                "title": "Demo: real gap analysis needs API key",
                "description": f"Selected {len(summaries)} paper(s). Demo mode returns sample gaps only.",
                "evidence": ", ".join(titles[:3]),
                "priority": "medium",
            }
        ],
        "contradictions": [],
        "emerging_trends": ["Add ANTHROPIC_API_KEY to run multi-paper gap detection"],
        "recommended_directions": [f"Focus: {focus}" if focus else "Configure API key and re-run"],
    }


def generate_hypotheses(context: str, topic: str) -> dict:
    return {
        "hypotheses": [
            {
                "title": f"Demo hypothesis on {topic[:50]}",
                "research_question": f"How does {topic} relate to the uploaded literature?",
                "rationale": "Demo placeholder — generator agent requires Anthropic API key.",
                "novelty_claim": "Not evaluated in demo mode",
                "feasibility": "medium",
                "estimated_timeline": "N/A (demo)",
                "required_resources": ["Anthropic API key"],
                "suggested_methods": ["Configure backend/.env", "Re-run Research Lab"],
            }
        ]
    }


def critique_hypotheses(hypotheses: dict, context: str) -> dict:
    reviews = []
    for h in hypotheses.get("hypotheses", []):
        reviews.append(
            {
                "title": h.get("title", ""),
                "novelty_score": 5,
                "feasibility_score": 5,
                "red_flags": ["Demo mode — critic agent not connected"],
                "improvements": ["Add ANTHROPIC_API_KEY for real review"],
                "verdict": "needs_revision",
            }
        )
    return {
        "overall_assessment": "Demo mode: critic review is a placeholder.",
        "hypothesis_reviews": reviews,
        "recommended_next_steps": ["Set API key at console.anthropic.com"],
    }


def synthesize_literature(summaries: list[dict]) -> dict:
    titles = [s.get("title", "Untitled") for s in summaries]
    return {
        "overview": (
            f"Demo synthesis across {len(summaries)} papers: "
            + "; ".join(titles[:3])
            + ". Add an API key for a real literature review."
        ),
        "themes": [{"name": "Demo theme", "papers": titles, "summary": "Placeholder synthesis."}],
        "methodological_patterns": ["Demo mode only"],
        "open_questions": ["Configure ANTHROPIC_API_KEY for real synthesis"],
    }
