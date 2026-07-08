"""
Extended SQLite persistence: chunks, memory, audit log.
"""
import sqlite3
import json
import time
import uuid
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "research_assistant.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS papers (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            uploaded_at REAL NOT NULL,
            full_text TEXT NOT NULL,
            page_count INTEGER,
            summary_json TEXT,
            citations_json TEXT,
            source TEXT DEFAULT 'upload',
            external_id TEXT,
            indexed_at REAL,
            chunk_count INTEGER DEFAULT 0
        )
        """
    )
    _migrate_papers(conn)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            paper_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL,
            FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS memory (
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            context_json TEXT,
            result_json TEXT NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_log (
            id TEXT PRIMARY KEY,
            action TEXT NOT NULL,
            input_json TEXT,
            output_summary TEXT,
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_paper ON chunks(paper_id)")
    conn.commit()
    conn.close()


def _migrate_papers(conn):
    """Add columns to existing DBs created before the research platform upgrade."""
    cols = {row[1] for row in conn.execute("PRAGMA table_info(papers)")}
    migrations = [
        ("source", "TEXT DEFAULT 'upload'"),
        ("external_id", "TEXT"),
        ("indexed_at", "REAL"),
        ("chunk_count", "INTEGER DEFAULT 0"),
    ]
    for name, typedef in migrations:
        if name not in cols:
            conn.execute(f"ALTER TABLE papers ADD COLUMN {name} {typedef}")


def save_paper(
    paper_id: str,
    filename: str,
    full_text: str,
    page_count: int,
    source: str = "upload",
    external_id: str | None = None,
):
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO papers (id, filename, uploaded_at, full_text, page_count, summary_json, citations_json, source, external_id)
        VALUES (?, ?, ?, ?, ?, NULL, NULL, ?, ?)
        """,
        (paper_id, filename, time.time(), full_text, page_count, source, external_id),
    )
    conn.commit()
    conn.close()


def list_papers():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, filename, uploaded_at, page_count, source, external_id, chunk_count, "
        "(summary_json IS NOT NULL) as has_summary, "
        "(citations_json IS NOT NULL) as has_citations, "
        "(indexed_at IS NOT NULL) as is_indexed "
        "FROM papers ORDER BY uploaded_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_paper(paper_id: str) -> Optional[dict]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
    conn.close()
    if not row:
        return None
    result = dict(row)
    result["summary"] = json.loads(result["summary_json"]) if result["summary_json"] else None
    result["citations"] = json.loads(result["citations_json"]) if result["citations_json"] else None
    return result


def update_summary(paper_id: str, summary: dict):
    conn = get_conn()
    conn.execute(
        "UPDATE papers SET summary_json = ? WHERE id = ?",
        (json.dumps(summary), paper_id),
    )
    conn.commit()
    conn.close()


def update_citations(paper_id: str, citations: list):
    conn = get_conn()
    conn.execute(
        "UPDATE papers SET citations_json = ? WHERE id = ?",
        (json.dumps(citations), paper_id),
    )
    conn.commit()
    conn.close()


def delete_paper(paper_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM chunks WHERE paper_id = ?", (paper_id,))
    conn.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
    conn.commit()
    conn.close()


def save_chunk(chunk_id: str, paper_id: str, chunk_index: int, text: str, embedding: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO chunks (id, paper_id, chunk_index, text, embedding) VALUES (?, ?, ?, ?, ?)",
        (chunk_id, paper_id, chunk_index, text, embedding),
    )
    conn.commit()
    conn.close()


def delete_chunks(paper_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM chunks WHERE paper_id = ?", (paper_id,))
    conn.commit()
    conn.close()


def mark_paper_indexed(paper_id: str, chunk_count: int):
    conn = get_conn()
    conn.execute(
        "UPDATE papers SET indexed_at = ?, chunk_count = ? WHERE id = ?",
        (time.time(), chunk_count, paper_id),
    )
    conn.commit()
    conn.close()


def get_all_chunks(paper_id: str | None = None) -> list[dict]:
    conn = get_conn()
    if paper_id:
        rows = conn.execute(
            "SELECT id, paper_id, chunk_index, text, embedding FROM chunks WHERE paper_id = ?",
            (paper_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, paper_id, chunk_index, text, embedding FROM chunks"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_memory(kind: str, context: dict, result: dict) -> str:
    mem_id = str(uuid.uuid4())
    conn = get_conn()
    conn.execute(
        "INSERT INTO memory (id, kind, context_json, result_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (mem_id, kind, json.dumps(context), json.dumps(result), time.time()),
    )
    conn.commit()
    conn.close()
    return mem_id


def list_memory(kind: str | None = None, limit: int = 20) -> list[dict]:
    conn = get_conn()
    if kind:
        rows = conn.execute(
            "SELECT id, kind, context_json, result_json, created_at FROM memory WHERE kind = ? ORDER BY created_at DESC LIMIT ?",
            (kind, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, kind, context_json, result_json, created_at FROM memory ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["context"] = json.loads(d.pop("context_json") or "{}")
        d["result"] = json.loads(d.pop("result_json"))
        out.append(d)
    return out


def audit(action: str, input_data: dict, output_summary: dict | str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO audit_log (id, action, input_json, output_summary, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            str(uuid.uuid4()),
            action,
            json.dumps(input_data),
            json.dumps(output_summary) if isinstance(output_summary, dict) else str(output_summary),
            time.time(),
        ),
    )
    conn.commit()
    conn.close()


def list_audit(limit: int = 50) -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, action, input_json, output_summary, created_at FROM audit_log ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
