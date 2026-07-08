# Scholar — Full Platform Roadmap

This maps your 11 capability layers to concrete build phases on top of the
current MVP. **Phase 1 is implemented** in this repo; later phases are scoped
for incremental delivery.

---

## Current state (Phase 1 ✅)

| Layer | Status | What's built |
|-------|--------|--------------|
| **1. Literature & Knowledge** | Partial | arXiv + Semantic Scholar search, arXiv import, chunking, vector store, RAG Q&A, literature synthesis |
| **2. Hypothesis Generation** | Partial | Idea generation, novelty/feasibility via critic agent, feasibility tags |
| **6. Reasoning & Agents** | Partial | Generator → critic pipeline, gap analysis, audit log |
| **9. Memory** | Partial | SQLite memory table for gap/hypothesis runs |
| **10. Safety & Oversight** | Partial | Audit log, `require_approval` flag on hypotheses |

**Still manual / upload-only:** PubMed, Google Scholar, citation graph UI, OCR.

---

## Phase 2 — Literature depth (2–3 weeks)

**Goal:** Replace “upload only” with a real literature workflow.

- [ ] **PubMed E-utilities** — search + abstract fetch
- [ ] **Crossref / OpenAlex** — DOI resolution, metadata enrichment
- [ ] **Citation graph** — store edges (paper → reference), NetworkX or Neo4j
- [ ] **Influential paper ranking** — PageRank on citation graph + S2 metrics
- [ ] **Citation verification** — cross-check extracted refs against Crossref
- [ ] **Auto-index on import** — already done for upload/arXiv
- [ ] **Multi-paper corpus RAG** — search across entire library (backend ready via `/api/knowledge/retrieve`)

---

## Phase 3 — Hypothesis & experiment design (2–3 weeks)

**Goal:** Move from ideas to testable protocols.

| Layer | Features |
|-------|----------|
| **2. Hypothesis** | Embedding-based novelty check vs corpus, structured feasibility rubric |
| **3. Experiment Design** | Methodology suggestion, control/baseline templates, sample-size hints |
| **3. Protocol gen** | Step-by-step wet-lab or simulation protocols (structured JSON → PDF export) |
| **6. Agents** | Separate reviewer agent (3-role: generator / critic / reviewer) |
| **10. Safety** | Human approval UI before “publish” or “execute” actions |

---

## Phase 4 — Data, code & execution (3–4 weeks)

| Layer | Features |
|-------|----------|
| **4. Data & Analysis** | CSV upload, auto EDA, chart generation (matplotlib/plotly) |
| **5. Code & Execution** | Jupyter kernel or Docker sandbox, code gen from hypothesis |
| **5. Reproducibility** | Seed/config/version logging per run |
| **5. AutoML** | Optional Optuna/Ray Tune integration for ML experiments |

---

## Phase 5 — Writing & validation (2 weeks)

| Layer | Features |
|-------|----------|
| **7. Writing** | IMRaD draft from synthesis + results, figure/table pipeline |
| **7. Citations** | BibTeX export from library |
| **8. Review** | Rubric self-review (novelty, rigor, clarity), peer-review simulator |
| **8. Reproducibility checks** | Re-run pipeline, diff outputs |

---

## Phase 6 — Platform hardening (ongoing)

| Layer | Features |
|-------|----------|
| **9. Memory** | Vector memory of failed hypotheses, experiment outcomes |
| **10. Safety** | Domain guardrails (biosecurity), role-based approval workflows |
| **10. Audit** | Full decision trace export |
| **11. Domain modules** | Plug-in tools: RDKit (chem), BioPython (bio), FEniCS (physics), HF benchmarks (ML) |

---

## Architecture (target)

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                        │
│  Library │ Discover │ Research Lab │ Writer │ Experiments   │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST
┌──────────────────────────▼──────────────────────────────────┐
│                    FastAPI Orchestrator                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────┐  │
│  │ Generator│→ │  Critic  │→ │ Reviewer │  │ Human gate  │  │
│  └──────────┘  └──────────┘  └──────────┘  └─────────────┘  │
└──────┬──────────────┬──────────────┬───────────────┬────────┘
       │              │              │               │
  ┌────▼────┐   ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐
  │ Tools   │   │ Knowledge │  │  Memory   │  │  Audit    │
  │ arXiv   │   │ Chunks    │  │ SQLite    │  │ Log       │
  │ S2      │   │ Embeddings│  │           │  │           │
  │ PubMed  │   │ Graph     │  │           │  │           │
  └─────────┘   └───────────┘  └───────────┘  └───────────┘
```

---

## API reference (Phase 1)

| Endpoint | Purpose |
|----------|---------|
| `POST /api/literature/search` | arXiv + Semantic Scholar |
| `POST /api/literature/import-arxiv` | Fetch PDF → library + index |
| `POST /api/papers/{id}/index` | Re-index chunks |
| `POST /api/knowledge/retrieve` | Corpus-wide semantic search |
| `POST /api/research/gaps` | Gap & contradiction detection |
| `POST /api/research/hypotheses` | Generate + critic review |
| `POST /api/research/synthesize` | Multi-paper mini review |
| `GET /api/memory` | Past gap/hypothesis runs |
| `GET /api/audit` | Action audit trail |

---

## Suggested next step

Pick one Phase 2 item to build next — **citation graph** and **PubMed search**
are the highest leverage for literature-heavy workflows.
