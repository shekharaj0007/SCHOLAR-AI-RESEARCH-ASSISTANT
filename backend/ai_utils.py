"""
All Claude API calls live here. Each function asks for strict JSON back
so the frontend can render structured UI instead of parsing prose.
"""
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from anthropic import Anthropic
from pdf_utils import truncate_for_model
import demo_mode

load_dotenv(Path(__file__).parent / ".env", override=True)

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5")

PLACEHOLDER_KEYS = {"", "your_key_here", "sk-your-key-here", "changeme"}


def is_demo_mode() -> bool:
    explicit = os.environ.get("DEMO_MODE", "").lower()
    if explicit in ("0", "false", "no"):
        return False
    if explicit in ("1", "true", "yes"):
        return True
    return not api_key_status()["valid_format"]


def api_key_status() -> dict:
    key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        return {"configured": False, "valid_format": False, "message": "No API key set"}
    if key.lower() in PLACEHOLDER_KEYS or key.startswith("your_"):
        return {
            "configured": True,
            "valid_format": False,
            "message": "Replace the placeholder in backend/.env with your real Anthropic API key",
        }
    if not key.startswith("sk-ant-"):
        return {
            "configured": True,
            "valid_format": False,
            "message": "API key should start with sk-ant- — check backend/.env",
        }
    return {"configured": True, "valid_format": True, "message": "API key present"}

_client = None


def get_client() -> Anthropic:
    global _client
    if _client is None:
        status = api_key_status()
        if not status["configured"]:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        if not status["valid_format"]:
            raise RuntimeError(status["message"])
        _client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    return _client


def _normalize_json_text(text: str) -> str:
    text = text.strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            chunk = part.strip()
            if chunk.startswith("json"):
                chunk = chunk[4:].strip()
            if chunk.startswith("{") or chunk.startswith("["):
                return chunk
    start_candidates = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not start_candidates:
        return text
    return text[min(start_candidates) :].strip()


def _repair_json_text(text: str) -> str:
    """Best-effort fix for truncated or slightly malformed model JSON."""
    text = text.rstrip()
    if text.endswith(","):
        text = text[:-1]

    in_string = False
    escape = False
    last_safe = 0
    for i, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            if not in_string:
                last_safe = i + 1
            continue
        if not in_string and ch in "{[,:":
            last_safe = i + 1

    if in_string:
        text = text[:last_safe].rstrip().rstrip(",")

    open_brackets = text.count("[") - text.count("]")
    open_braces = text.count("{") - text.count("}")
    if open_brackets > 0:
        text += "]" * open_brackets
    if open_braces > 0:
        text += "}" * open_braces
    return text


def _extract_json(text: str) -> dict | list:
    """Models occasionally wrap JSON in prose, code fences, or truncate mid-string."""
    normalized = _normalize_json_text(text)
    attempts = [normalized, _repair_json_text(normalized)]
    last_error = None
    for candidate in attempts:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
    raise last_error  # type: ignore[misc]


def _complete_json(
    prompt: str,
    *,
    max_tokens: int = 4096,
    retries: int = 2,
    system: str | None = None,
) -> dict | list:
    """Call Claude and parse strict JSON, retrying on malformed output."""
    client = get_client()
    messages: list[dict] = [{"role": "user", "content": prompt}]
    json_rules = (
        "Return ONLY valid JSON. Escape double quotes inside strings. "
        "Keep each string field concise (under 400 characters). No trailing commas."
    )
    last_error: Exception | None = None

    for attempt in range(retries):
        try:
            kwargs = {"model": MODEL, "max_tokens": max_tokens, "messages": messages}
            if system:
                kwargs["system"] = system
            response = client.messages.create(**kwargs)
            raw = "".join(block.text for block in response.content if block.type == "text")
            return _extract_json(raw)
        except (json.JSONDecodeError, ValueError) as exc:
            last_error = exc
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"{json_rules}\n"
                        "Your previous response was not valid JSON. "
                        f"Error: {exc}. Return the same content as compact valid JSON only."
                    ),
                }
            )
    raise RuntimeError(f"Model returned invalid JSON after {retries} attempts: {last_error}")


SUMMARY_TOOL = {
    "name": "submit_paper_summary",
    "description": "Submit a structured summary of an academic paper.",
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "authors": {"type": "array", "items": {"type": "string"}},
            "one_line_summary": {"type": "string"},
            "problem_statement": {"type": "string"},
            "key_contributions": {"type": "array", "items": {"type": "string"}},
            "methodology": {"type": "string"},
            "key_results": {"type": "array", "items": {"type": "string"}},
            "limitations": {"type": "array", "items": {"type": "string"}},
            "keywords": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "title",
            "one_line_summary",
            "problem_statement",
            "key_contributions",
            "methodology",
            "key_results",
            "limitations",
            "keywords",
        ],
    },
}

CITATIONS_TOOL = {
    "name": "submit_citations",
    "description": "Submit parsed bibliography entries from a paper.",
    "input_schema": {
        "type": "object",
        "properties": {
            "citations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "index": {"type": "string"},
                        "authors": {"type": "string"},
                        "title": {"type": "string"},
                        "year": {"type": ["string", "null"]},
                        "venue": {"type": ["string", "null"]},
                    },
                    "required": ["index", "title"],
                },
            }
        },
        "required": ["citations"],
    },
}


def _call_tool(prompt: str, tool: dict, *, max_tokens: int = 8192) -> dict:
    """Use tool_use so Claude returns schema-valid structured data."""
    response = get_client().messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        tools=[tool],
        tool_choice={"type": "tool", "name": tool["name"]},
        messages=[{"role": "user", "content": prompt}],
    )
    for block in response.content:
        if block.type == "tool_use" and block.name == tool["name"]:
            return block.input
    raise RuntimeError(f"Model did not call tool {tool['name']}")


def summarize_paper(full_text: str) -> dict:
    if is_demo_mode():
        return demo_mode.summarize_paper(full_text)
    text = truncate_for_model(full_text, max_chars=80_000)
    prompt = f"""Read this academic paper and produce a structured summary.
Use the submit_paper_summary tool. Keep each string field under 300 characters.
Use 3-5 bullet items max for list fields.

PAPER TEXT:
{text}"""

    return _call_tool(prompt, SUMMARY_TOOL, max_tokens=8192)


def extract_citations(full_text: str) -> list:
    if is_demo_mode():
        return demo_mode.extract_citations(full_text)
    # References usually live at the end — bias truncation toward the tail.
    text = truncate_for_model(full_text, max_chars=100_000)
    if len(full_text) > 100_000:
        tail = full_text[-60_000:]
        text = truncate_for_model(tail, max_chars=60_000)
    prompt = f"""Find the references / bibliography section in this paper text.
Parse up to 30 entries. Use the submit_citations tool.
Use null for unknown year or venue.

PAPER TEXT:
{text}"""

    result = _call_tool(prompt, CITATIONS_TOOL, max_tokens=8192)
    return result.get("citations", [])


def answer_question(full_text: str, question: str, history: list[dict] | None = None) -> str:
    if is_demo_mode():
        return demo_mode.answer_question(full_text, question, history)
    text = truncate_for_model(full_text)
    system = (
        "You are a research assistant answering questions strictly grounded in the "
        "provided paper text. If the answer isn't in the paper, say so plainly rather "
        "than guessing. Be concise and precise; use the paper's own terminology."
    )
    messages = []
    for turn in (history or [])[-6:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append(
        {
            "role": "user",
            "content": f"PAPER TEXT:\n{text}\n\nQUESTION: {question}",
        }
    )

    response = get_client().messages.create(
        model=MODEL,
        max_tokens=1200,
        system=system,
        messages=messages,
    )
    return "".join(block.text for block in response.content if block.type == "text")


def answer_question_rag(chunks: list[dict], question: str, history: list[dict] | None = None) -> str:
    if is_demo_mode():
        return demo_mode.answer_question_rag(chunks, question, history)
    context = "\n\n---\n\n".join(c["text"] for c in chunks)
    system = (
        "You are a research assistant answering questions strictly grounded in the "
        "provided paper excerpts. If the answer isn't in the excerpts, say so plainly. "
        "Be concise and cite which section the answer comes from when possible."
    )
    messages = []
    for turn in (history or [])[-6:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append(
        {
            "role": "user",
            "content": f"RELEVANT EXCERPTS:\n{context}\n\nQUESTION: {question}",
        }
    )
    response = get_client().messages.create(
        model=MODEL,
        max_tokens=1200,
        system=system,
        messages=messages,
    )
    return "".join(block.text for block in response.content if block.type == "text")


def detect_gaps(summaries: list[dict], focus: str = "") -> dict:
    if is_demo_mode():
        return demo_mode.detect_gaps(summaries, focus)
    payload = json.dumps(summaries, indent=2)
    focus_line = f"\nFocus area: {focus}" if focus else ""
    prompt = f"""Analyze these paper summaries and identify research gaps, contradictions,
and under-explored areas. Respond with ONLY valid JSON:
{{
  "gaps": [
    {{
      "title": "string",
      "description": "string",
      "evidence": "string - which papers support this gap",
      "priority": "high|medium|low"
    }}
  ],
  "contradictions": [
    {{
      "topic": "string",
      "positions": ["string describing conflicting findings"],
      "papers_involved": ["string"]
    }}
  ],
  "emerging_trends": ["string"],
  "recommended_directions": ["string"]
}}
{focus_line}

SUMMARIES:
{payload}"""
    return _complete_json(prompt, max_tokens=4096)
    if is_demo_mode():
        return demo_mode.generate_hypotheses(context, topic)
    prompt = f"""You are a research scientist generating novel hypotheses.
Based on the literature context below, propose research hypotheses for: {topic}

Respond with ONLY valid JSON:
{{
  "hypotheses": [
    {{
      "title": "string",
      "research_question": "string",
      "rationale": "string",
      "novelty_claim": "string",
      "feasibility": "high|medium|low",
      "estimated_timeline": "string e.g. 3-6 months",
      "required_resources": ["string"],
      "suggested_methods": ["string"]
    }}
  ]
}}

LITERATURE CONTEXT:
{context[:80000]}"""
    return _complete_json(prompt, max_tokens=4096)


def critique_hypotheses(hypotheses: dict, context: str) -> dict:
    if is_demo_mode():
        return demo_mode.critique_hypotheses(hypotheses, context)
    prompt = f"""You are a critical reviewer (red-team role). Evaluate these hypotheses
against the literature. Be rigorous — flag redundancy, weak novelty, or feasibility issues.

Respond with ONLY valid JSON:
{{
  "overall_assessment": "string",
  "hypothesis_reviews": [
    {{
      "title": "string - matching hypothesis title",
      "novelty_score": 1-10,
      "feasibility_score": 1-10,
      "red_flags": ["string"],
      "improvements": ["string"],
      "verdict": "promising|needs_revision|reject"
    }}
  ],
  "recommended_next_steps": ["string"]
}}

HYPOTHESES:
{json.dumps(hypotheses, indent=2)}

LITERATURE CONTEXT:
{context[:40000]}"""
    return _complete_json(prompt, max_tokens=4096)


def synthesize_literature(summaries: list[dict]) -> dict:
    if is_demo_mode():
        return demo_mode.synthesize_literature(summaries)
    prompt = f"""Synthesize these paper summaries into a mini literature review.
Respond with ONLY valid JSON:
{{
  "overview": "string - 2-3 paragraph synthesis",
  "themes": [
    {{"name": "string", "papers": ["string"], "summary": "string"}}
  ],
  "methodological_patterns": ["string"],
  "open_questions": ["string"]
}}

SUMMARIES:
{json.dumps(summaries, indent=2)}"""
    return _complete_json(prompt, max_tokens=4096)
