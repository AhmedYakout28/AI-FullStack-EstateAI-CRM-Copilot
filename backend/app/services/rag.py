from __future__ import annotations
import math, re
from collections import Counter
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.product_features import KnowledgeChunk, KnowledgeDocument

MAX_QUERY_CHARS = 1000
MAX_CHUNKS_SCANNED = 4000

TOKEN_RE = re.compile(r'[\w\u0600-\u06ff]{2,}', re.UNICODE)

def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall((text or '').lower())

@dataclass(frozen=True)
class RetrievedChunk:
    score: float
    document_id: int
    document_title: str
    filename: str
    category: str
    chunk_index: int
    content: str


def retrieve(db: Session, *, organization_id: int, query: str, limit: int = 5) -> list[RetrievedChunk]:
    rows = db.execute(
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(
            KnowledgeChunk.organization_id == organization_id,
            KnowledgeDocument.organization_id == organization_id,
            KnowledgeDocument.status == 'indexed',
        )
        .order_by(KnowledgeChunk.id.desc())
        .limit(MAX_CHUNKS_SCANNED)
    ).all()
    query = (query or "").strip()[:MAX_QUERY_CHARS]
    q = tokens(query)
    if not q or not rows:
        return []
    qset, qfreq = set(q), Counter(q)
    docs_tokens = [tokens(chunk.content) for chunk, _ in rows]
    n = len(docs_tokens)
    df = Counter()
    for ts in docs_tokens:
        for t in set(ts):
            if t in qset: df[t] += 1
    scored: list[RetrievedChunk] = []
    phrase = ' '.join(q).strip()
    for (chunk, doc), ts in zip(rows, docs_tokens):
        if not ts: continue
        tf = Counter(ts)
        value = 0.0
        for term in qset:
            if tf[term]:
                idf = math.log((n + 1) / (df[term] + 1)) + 1.0
                value += (1 + math.log(tf[term])) * idf * (1 + 0.1 * qfreq[term])
        overlap = len(qset & set(ts)) / max(len(qset), 1)
        phrase_bonus = 1.25 if phrase and phrase in chunk.content.lower() else 0.0
        score = value + overlap * 3 + phrase_bonus
        if score <= 0: continue
        scored.append(RetrievedChunk(score, doc.id, doc.title, doc.filename, doc.category, chunk.chunk_index, chunk.content))
    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:limit]
