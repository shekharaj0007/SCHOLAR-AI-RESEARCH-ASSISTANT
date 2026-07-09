import os
import uuid
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env", override=True)

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import storage
import pdf_utils
import ai_utils
from tools import literature
from knowledge import vector_store
from agents import orchestrator

app = FastAPI(title="Scholar — AI Research Scientist Assistant")

_cors_origins_env = os.environ.get("ALLOWED_ORIGINS", "").strip()
if _cors_origins_env:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in _cors_origins_env.split(",") if o.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

storage.init_db()


class AskRequest(BaseModel):
    question: str
    history: list[dict] = []
    use_rag: bool = True


class SearchRequest(BaseModel):
    query: str
    max_results: int = 10


class ImportArxivRequest(BaseModel):
    arxiv_id: str


class GapAnalysisRequest(BaseModel):
    paper_ids: list[str]
    focus: str = ""


class HypothesisRequest(BaseModel):
    paper_ids: list[str] = Field(default_factory=list)
    topic: str
    require_approval: bool = False


class SynthesisRequest(BaseModel):
    paper_ids: list[str]


class RetrieveRequest(BaseModel):
    query: str
    top_k: int = 6


def _ai_error_message(exc: Exception) -> str:
    name = type(exc).__name__
    msg = str(exc)
    if name == "AuthenticationError" or "authentication_error" in msg or "invalid x-api-key" in msg:
        return (
            "Invalid Anthropic API key. Open backend/.env and set ANTHROPIC_API_KEY "
            "to your real key from console.anthropic.com (starts with sk-ant-)."
        )
    if name == "JSONDecodeError" or "invalid JSON" in msg:
        return "The model returned malformed JSON. Please click Try again — a retry usually fixes this."
    if name == "NotFoundError" or "not_found" in msg:
        return f"Model not found ({ai_utils.MODEL}). Set ANTHROPIC_MODEL in backend/.env."
    if "ANTHROPIC_API_KEY" in msg or "placeholder" in msg.lower():
        return msg
    return f"{name}: {msg[:300]}"


@app.get("/api/health")
def health():
    key = ai_utils.api_key_status()
    demo = ai_utils.is_demo_mode()
    return {
        "status": "demo" if demo else ("ok" if key["valid_format"] else "needs_api_key"),
        "demo_mode": demo,
        "api_key_configured": key["configured"],
        "api_key_valid": key["valid_format"],
        "api_key_message": "Demo mode — using local placeholders" if demo else key["message"],
        "model": ai_utils.MODEL if not demo else "demo (no API)",
        "capabilities": [
            "literature_search",
            "vector_retrieval",
            "gap_analysis",
            "hypothesis_generation",
            "multi_agent_critique",
            "memory",
            "audit_log",
        ],
    }


@app.get("/api/papers")
def list_papers():
    return storage.list_papers()


@app.post("/api/papers/upload")
async def upload_paper(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")

    file_bytes = await file.read()
    try:
        full_text, page_count = pdf_utils.extract_text_from_pdf(file_bytes)
    except Exception as e:
        raise HTTPException(400, f"Could not read PDF: {e}")

    if not full_text.strip():
        raise HTTPException(
            422,
            "No extractable text found — this may be a scanned/image-only PDF (OCR not yet supported).",
        )

    paper_id = str(uuid.uuid4())
    storage.save_paper(paper_id, file.filename, full_text, page_count)
    vector_store.index_paper(paper_id, full_text)
    storage.audit("paper_upload", {"filename": file.filename}, {"paper_id": paper_id})
    return {"id": paper_id, "filename": file.filename, "page_count": page_count, "indexed": True}


@app.get("/api/papers/{paper_id}")
def get_paper(paper_id: str):
    paper = storage.get_paper(paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found.")
    paper.pop("full_text", None)
    paper.pop("summary_json", None)
    paper.pop("citations_json", None)
    return paper


@app.post("/api/papers/{paper_id}/summarize")
def summarize(paper_id: str):
    paper = storage.get_paper(paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found.")
    try:
        summary = ai_utils.summarize_paper(paper["full_text"])
    except Exception as e:
        raise HTTPException(500, _ai_error_message(e))
    storage.update_summary(paper_id, summary)
    storage.audit("summarize", {"paper_id": paper_id}, {"title": summary.get("title")})
    return summary


@app.post("/api/papers/{paper_id}/citations")
def citations(paper_id: str):
    paper = storage.get_paper(paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found.")
    try:
        result = ai_utils.extract_citations(paper["full_text"])
    except Exception as e:
        raise HTTPException(500, _ai_error_message(e))
    storage.update_citations(paper_id, result)
    return result


@app.post("/api/papers/{paper_id}/index")
def index_paper(paper_id: str):
    paper = storage.get_paper(paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found.")
    result = vector_store.index_paper(paper_id, paper["full_text"])
    storage.audit("index_paper", {"paper_id": paper_id}, result)
    return result


@app.post("/api/papers/{paper_id}/retrieve")
def retrieve_chunks(paper_id: str, body: RetrieveRequest):
    if not storage.get_paper(paper_id):
        raise HTTPException(404, "Paper not found.")
    return {"chunks": vector_store.retrieve(paper_id, body.query, body.top_k)}


@app.post("/api/papers/{paper_id}/ask")
def ask(paper_id: str, body: AskRequest):
    paper = storage.get_paper(paper_id)
    if not paper:
        raise HTTPException(404, "Paper not found.")
    try:
        if body.use_rag and paper.get("chunk_count", 0) > 0:
            chunks = vector_store.retrieve(paper_id, body.question, top_k=6)
            answer = ai_utils.answer_question_rag(chunks, body.question, body.history)
        else:
            answer = ai_utils.answer_question(paper["full_text"], body.question, body.history)
    except Exception as e:
        raise HTTPException(500, _ai_error_message(e))
    storage.audit("ask", {"paper_id": paper_id, "question": body.question[:100]}, {"length": len(answer)})
    return {"answer": answer}


@app.delete("/api/papers/{paper_id}")
def delete_paper(paper_id: str):
    if not storage.get_paper(paper_id):
        raise HTTPException(404, "Paper not found.")
    storage.delete_paper(paper_id)
    return {"deleted": True}


# ─── Literature & Knowledge Layer ───


@app.post("/api/literature/search")
async def search_literature(body: SearchRequest):
    try:
        return await literature.search_literature(body.query, body.max_results)
    except Exception as e:
        raise HTTPException(500, f"Literature search failed: {e}")


@app.post("/api/literature/import-arxiv")
async def import_arxiv(body: ImportArxivRequest):
    arxiv_id = literature.parse_arxiv_id_from_input(body.arxiv_id) or body.arxiv_id
    try:
        pdf_bytes = await literature.fetch_arxiv_pdf(arxiv_id)
        full_text, page_count = pdf_utils.extract_text_from_pdf(pdf_bytes)
    except Exception as e:
        raise HTTPException(400, f"Could not fetch arXiv paper: {e}")

    if not full_text.strip():
        raise HTTPException(422, "No extractable text in arXiv PDF.")

    paper_id = str(uuid.uuid4())
    filename = f"arxiv_{arxiv_id.replace('/', '_')}.pdf"
    storage.save_paper(paper_id, filename, full_text, page_count, source="arxiv", external_id=arxiv_id)
    vector_store.index_paper(paper_id, full_text)
    storage.audit("import_arxiv", {"arxiv_id": arxiv_id}, {"paper_id": paper_id})
    return {"id": paper_id, "filename": filename, "arxiv_id": arxiv_id, "page_count": page_count}


@app.get("/api/literature/references/{paper_id}")
async def get_references(paper_id: str):
    refs = await literature.get_paper_references(paper_id)
    return {"references": refs}


@app.post("/api/knowledge/retrieve")
def retrieve_corpus(body: RetrieveRequest):
    return {"chunks": vector_store.retrieve_corpus(body.query, body.top_k)}


# ─── Hypothesis & Gap Analysis (Agentic) ───


@app.post("/api/research/gaps")
def analyze_gaps(body: GapAnalysisRequest):
    try:
        return orchestrator.run_gap_analysis(body.paper_ids, body.focus)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Gap analysis failed: {e}")


@app.post("/api/research/hypotheses")
def generate_hypotheses(body: HypothesisRequest):
    try:
        return orchestrator.run_hypothesis_pipeline(
            body.paper_ids, body.topic, body.require_approval
        )
    except Exception as e:
        raise HTTPException(500, f"Hypothesis generation failed: {e}")


@app.post("/api/research/synthesize")
def synthesize(body: SynthesisRequest):
    try:
        return orchestrator.run_literature_synthesis(body.paper_ids)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Synthesis failed: {e}")


# ─── Memory & Audit ───


@app.get("/api/memory")
def get_memory(kind: str | None = None, limit: int = 20):
    return storage.list_memory(kind, limit)


@app.get("/api/audit")
def get_audit(limit: int = 50):
    return storage.list_audit(limit)
