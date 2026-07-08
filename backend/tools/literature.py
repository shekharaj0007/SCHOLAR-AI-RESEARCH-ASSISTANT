"""
Literature search across arXiv and Semantic Scholar (no API keys required).
"""
import re
import xml.etree.ElementTree as ET
from typing import Optional

import httpx

ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
ARXIV_API = "https://export.arxiv.org/api/query"
S2_BASE = "https://api.semanticscholar.org/graph/v1"


def _normalize_arxiv_id(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"^https?://arxiv\.org/abs/", "", raw)
    raw = re.sub(r"^arxiv:", "", raw, flags=re.I)
    return raw.split("v")[0] if raw else raw


async def search_arxiv(query: str, max_results: int = 10) -> list[dict]:
    params = {
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(ARXIV_API, params=params)
        resp.raise_for_status()

    root = ET.fromstring(resp.text)
    results = []
    for entry in root.findall("atom:entry", ARXIV_NS):
        arxiv_id = entry.find("atom:id", ARXIV_NS).text.split("/abs/")[-1]
        title = (entry.find("atom:title", ARXIV_NS).text or "").strip().replace("\n", " ")
        summary = (entry.find("atom:summary", ARXIV_NS).text or "").strip().replace("\n", " ")
        authors = [
            a.find("atom:name", ARXIV_NS).text
            for a in entry.findall("atom:author", ARXIV_NS)
        ]
        published = entry.find("atom:published", ARXIV_NS)
        year = published.text[:4] if published is not None and published.text else None
        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        results.append(
            {
                "source": "arxiv",
                "external_id": arxiv_id,
                "title": title,
                "authors": authors,
                "abstract": summary,
                "year": year,
                "url": f"https://arxiv.org/abs/{arxiv_id}",
                "pdf_url": pdf_url,
            }
        )
    return results


async def search_semantic_scholar(query: str, max_results: int = 10) -> list[dict]:
    params = {
        "query": query,
        "limit": max_results,
        "fields": "title,authors,year,abstract,url,externalIds,citationCount,influentialCitationCount,venue",
    }
    headers = {"User-Agent": "Scholar-Research-Assistant/1.0"}
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(f"{S2_BASE}/paper/search", params=params, headers=headers)
        if resp.status_code == 429:
            return []
        resp.raise_for_status()
        data = resp.json()

    results = []
    for item in data.get("data") or []:
        ext = item.get("externalIds") or {}
        authors = [a.get("name", "") for a in (item.get("authors") or [])]
        results.append(
            {
                "source": "semantic_scholar",
                "external_id": ext.get("ArXiv") or ext.get("DOI") or item.get("paperId"),
                "paper_id": item.get("paperId"),
                "title": item.get("title"),
                "authors": authors,
                "abstract": item.get("abstract") or "",
                "year": str(item.get("year")) if item.get("year") else None,
                "url": item.get("url"),
                "pdf_url": f"https://arxiv.org/pdf/{ext['ArXiv']}.pdf" if ext.get("ArXiv") else None,
                "citation_count": item.get("citationCount"),
                "influential_citations": item.get("influentialCitationCount"),
                "venue": item.get("venue"),
            }
        )
    return results


async def search_literature(query: str, max_results: int = 10) -> dict:
    arxiv: list[dict] = []
    s2: list[dict] = []
    try:
        arxiv = await search_arxiv(query, max_results)
    except Exception:
        pass
    try:
        s2 = await search_semantic_scholar(query, max_results)
    except Exception:
        pass
    if not arxiv and not s2:
        raise RuntimeError("Both arXiv and Semantic Scholar search failed. Try again in a moment.")
    seen_titles = set()
    merged = []
    for item in s2 + arxiv:
        key = (item.get("title") or "").lower().strip()
        if not key or key in seen_titles:
            continue
        seen_titles.add(key)
        merged.append(item)
    merged.sort(
        key=lambda x: (x.get("citation_count") or 0, x.get("year") or ""),
        reverse=True,
    )
    return {"query": query, "results": merged[:max_results], "arxiv_count": len(arxiv), "s2_count": len(s2)}


async def fetch_arxiv_pdf(arxiv_id: str) -> bytes:
    arxiv_id = _normalize_arxiv_id(arxiv_id)
    url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.content


async def get_paper_references(paper_id: str, limit: int = 20) -> list[dict]:
    """Semantic Scholar citation graph — references for a paper."""
    headers = {"User-Agent": "Scholar-Research-Assistant/1.0"}
    params = {"fields": "title,authors,year,citationCount,paperId"}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{S2_BASE}/paper/{paper_id}/references",
            params=params,
            headers=headers,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()

    refs = []
    for item in (data.get("data") or [])[:limit]:
        cited = item.get("citedPaper") or {}
        if cited.get("title"):
            refs.append(
                {
                    "title": cited.get("title"),
                    "authors": [a.get("name") for a in (cited.get("authors") or [])],
                    "year": cited.get("year"),
                    "citation_count": cited.get("citationCount"),
                    "paper_id": cited.get("paperId"),
                }
            )
    return refs


def parse_arxiv_id_from_input(text: str) -> Optional[str]:
    text = text.strip()
    m = re.search(r"arxiv\.org/abs/([\d.]+v?\d*)", text, re.I)
    if m:
        return _normalize_arxiv_id(m.group(1))
    m = re.search(r"(\d{4}\.\d{4,5})", text)
    if m:
        return m.group(1)
    return None
