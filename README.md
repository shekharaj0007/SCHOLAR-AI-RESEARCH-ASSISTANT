# AI Research Paper Assistant

Upload a PDF, get a structured summary, extract its citations, and ask
questions about it — grounded in the actual paper text (no hallucinated
answers about content that isn't there).


LIVE DEPLOYMENT AT https://scholar-ai-research-assistant-1.onrender.com
# 📸 Application Screenshots

## 🤖 AI Assistant

![AI Assistant](assets/AI%20Assistant.png)

---

## 📊 AI Researcher Dashboard

![AI Researcher Dashboard](assets/AI%20researcher%20Dashboard.png)

---

## 🔍 Discover Any Research Paper

![Discover Any Research Paper](assets/Discover%20Any%20Research%20Paper.png)

---

## 📚 Extract Citations

![Extract Citations](assets/Extract%20Citations.png)

---

## 🧪 Research Lab

![Research Lab](assets/Reaseach%20Lab.png)

## Stack
- **Backend:** FastAPI + SQLite + Anthropic API (`claude-sonnet-5`)
- **Frontend:** React (Vite), plain CSS — no framework lock-in

## Setup

### 1. Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then paste your ANTHROPIC_API_KEY into .env (never commit .env)
uvicorn main:app --reload --port 8003
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5174.

> **Note:** Ports 5174 (frontend) and 8003 (backend) are used so this app
> won't clash with other Vite/FastAPI projects on the default 5173/8000.

## Security (before pushing to GitHub)

- **Never** put real API keys in `.env.example` or any tracked file
- Copy `.env.example` → `.env` locally and add your key there only
- `.env` is gitignored — if GitHub blocks a push, revoke the exposed key at [console.anthropic.com](https://console.anthropic.com/settings/keys) and create a new one

## How it works
1. **Upload** — PDF text is extracted with `pypdf` (page by page) and stored
   in SQLite. Scanned/image-only PDFs aren't supported yet (see roadmap).
2. **Summarize** — Full text is sent to Claude with a strict JSON schema
   (problem statement, methodology, contributions, results, limitations,
   keywords), so the frontend renders it rather than showing raw prose.
3. **Extract citations** — Claude locates the reference list and parses each
   entry into `{index, authors, title, year, venue}`.
4. **Ask** — Each question is answered by Claude with the full paper text as
   grounding context, with a system prompt that tells it to say "not in
   this paper" rather than guess. Conversation history is passed along for
   follow-ups.

Papers up to ~150k characters are sent in full; longer ones are truncated
(head + tail kept, middle dropped) — a simple stand-in for real chunking.

## Known limitations (MVP scope)
- No OCR — image-only/scanned PDFs will fail on upload.
- No real chunked retrieval — long papers are truncated rather than
  intelligently chunked/embedded.
- No auth/multi-user support — single local SQLite file.
- Citation extraction is LLM-based, not verified against an external
  source (e.g. Crossref/Semantic Scholar) — titles/years can be wrong for
  messy reference formatting.

## Roadmap toward the full "AI Research Scientist Assistant"
The bigger system you described — search the literature, read multiple
papers, build a citation graph, compare methods, generate hypotheses, write
a report, plan experiments — is a much larger agentic project. This MVP is
the foundation for it. Suggested build order:

1. **Semantic Scholar / arXiv search tool** — let the agent find papers
   instead of only working with what's uploaded.
2. **Chunking + embeddings + vector store** — replace the truncation hack
   with real retrieval (this unlocks multi-paper reasoning within context
   limits).
3. **Citation graph** — store citations as edges between papers (a graph DB
   like Neo4j, or just a NetworkX graph for a v1) to support "what does
   this field build on" queries.
4. **Multi-paper literature review generation** — summarize N papers, then
   have Claude synthesize an actual review with a shared structure.
5. **Research gap detection** — compare claimed contributions/limitations
   across papers to surface what hasn't been tried yet.
6. **Citation verification** — cross-check extracted citations against
   Crossref/Semantic Scholar APIs to catch hallucinated or malformed refs.
7. **Agent orchestration** — a planning loop (search → read → compare →
   synthesize → write) using Claude's tool use, so a single query like
   "find the latest hallucination-reduction methods for RAG" triggers the
   whole pipeline autonomously.
8. **Experiment planning / benchmark generation** — once methods are
   compared, have the agent draft a benchmark protocol or experiment plan
   as a structured document.

Happy to scope and build any one of these next — they're independent
enough to add incrementally on top of this backend.
