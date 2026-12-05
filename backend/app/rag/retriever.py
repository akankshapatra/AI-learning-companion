"""Course-agnostic local Markdown/Text chunker and NumPy TF-IDF cosine retriever."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

from ..config import DATA_DIR

_TOKEN_RE = re.compile(r"[a-z0-9_+]+")
_STOPWORDS = {
    "the", "is", "are", "was", "were", "be", "been", "a", "an", "and", "or",
    "of", "to", "in", "on", "for", "with", "that", "this", "it", "as", "at",
    "by", "from", "can", "if", "not", "no", "but", "do", "does", "what",
    "how", "why", "when", "which", "into", "than", "then", "also", "only",
}


def _tokenize(text: str) -> list[str]:
    raw = _TOKEN_RE.findall(text.lower())
    return [tok for tok in raw if len(tok) > 1 and tok not in _STOPWORDS]


@dataclass
class DocumentChunk:
    chunk_id: str
    course_id: str
    source_file: str
    section: str
    topic_id: str
    content: str


class CourseVectorIndex:
    """In-memory TF-IDF cosine similarity index over a course's notes and PYQs."""

    def __init__(self, course_id: str, chunks: list[DocumentChunk]) -> None:
        self.course_id = course_id
        self.chunks = chunks
        self.vocab: dict[str, int] = {}
        self.idf: np.ndarray = np.array([], dtype=np.float32)
        self.matrix: np.ndarray = np.zeros((0, 0), dtype=np.float32)
        self._build()

    def _build(self) -> None:
        if not self.chunks:
            return
        tokenized_docs = [
            _tokenize(f"{c.section} {c.topic_id.replace('_', ' ')} {c.content}")
            for c in self.chunks
        ]
        df: dict[str, int] = {}
        for tokens in tokenized_docs:
            for tok in set(tokens):
                df[tok] = df.get(tok, 0) + 1

        self.vocab = {tok: idx for idx, tok in enumerate(sorted(df.keys()))}
        n_docs = len(self.chunks)
        n_vocab = len(self.vocab)
        if n_vocab == 0:
            return

        self.idf = np.zeros(n_vocab, dtype=np.float32)
        for tok, idx in self.vocab.items():
            self.idf[idx] = math.log((n_docs + 1.0) / (df[tok] + 1.0)) + 1.0

        mat = np.zeros((n_docs, n_vocab), dtype=np.float32)
        for row_idx, tokens in enumerate(tokenized_docs):
            if not tokens:
                continue
            counts: dict[int, int] = {}
            for tok in tokens:
                col = self.vocab.get(tok)
                if col is not None:
                    counts[col] = counts.get(col, 0) + 1
            max_tf = max(counts.values()) if counts else 1
            for col, cnt in counts.items():
                tf = 0.5 + 0.5 * (cnt / max_tf)
                mat[row_idx, col] = tf * self.idf[col]
            norm = np.linalg.norm(mat[row_idx])
            if norm > 0:
                mat[row_idx] /= norm
        self.matrix = mat

    def search(
        self,
        query: str,
        top_k: int = 4,
        topic_id: Optional[str] = None,
    ) -> list[dict]:
        if not self.chunks or self.matrix.size == 0:
            return []

        tokens = _tokenize(query)
        q_vec = np.zeros(len(self.vocab), dtype=np.float32)
        for tok in tokens:
            col = self.vocab.get(tok)
            if col is not None:
                q_vec[col] += self.idf[col]

        q_norm = np.linalg.norm(q_vec)
        if q_norm > 0:
            q_vec /= q_norm
            sims = self.matrix @ q_vec
        else:
            sims = np.zeros(len(self.chunks), dtype=np.float32)

        scored: list[tuple[float, int]] = []
        for idx, chunk in enumerate(self.chunks):
            score = float(sims[idx])
            if topic_id:
                if chunk.topic_id == topic_id:
                    score += 0.25
                elif chunk.topic_id and chunk.topic_id != "general":
                    score -= 0.05
            scored.append((score, idx))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results: list[dict] = []
        for score, idx in scored[:top_k]:
            chunk = self.chunks[idx]
            snippet = chunk.content.strip()
            if len(snippet) > 420:
                snippet = snippet[:417].rstrip() + "..."
            results.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "source_file": chunk.source_file,
                    "section": chunk.section,
                    "topic_id": chunk.topic_id,
                    "score": round(max(score, 0.0), 4),
                    "snippet": snippet,
                    "full_content": chunk.content,
                }
            )
        return results


def _parse_markdown_chunks(course_id: str, course_dir: Path, file_path: Path) -> list[DocumentChunk]:
    rel_path = file_path.relative_to(course_dir).as_posix()
    text = file_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    file_topic_id = "general"
    for line in lines[:10]:
        match = re.search(r"topic_id\s*:\s*([a-zA-Z0-9_-]+)", line)
        if match:
            file_topic_id = match.group(1).strip()
            break

    chunks: list[DocumentChunk] = []
    current_section = file_path.stem
    current_topic = file_topic_id
    buffer: list[str] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        if not body:
            return
        chunk_idx = len(chunks) + 1
        chunks.append(
            DocumentChunk(
                chunk_id=f"{course_id}:{rel_path}#{chunk_idx}",
                course_id=course_id,
                source_file=rel_path,
                section=current_section,
                topic_id=current_topic,
                content=body,
            )
        )

    for line in lines:
        if line.startswith("## "):
            flush()
            buffer = []
            heading = line[3:].strip()
            topic_match = re.search(r"\(topic_id\s*:\s*([a-zA-Z0-9_-]+)\)", heading)
            if topic_match:
                current_topic = topic_match.group(1).strip()
                current_section = re.sub(r"\s*\(topic_id\s*:[^)]+\)", "", heading).strip()
            else:
                current_topic = file_topic_id
                current_section = heading
        elif line.startswith("# ") or re.match(r"^topic_id\s*:", line.strip()):
            continue
        else:
            buffer.append(line)

    flush()
    if not chunks and text.strip():
        chunks.append(
            DocumentChunk(
                chunk_id=f"{course_id}:{rel_path}#1",
                course_id=course_id,
                source_file=rel_path,
                section=file_path.stem,
                topic_id=file_topic_id,
                content=text.strip(),
            )
        )
    return chunks


class CourseRAGRegistry:
    """Caches CourseVectorIndex per course_id."""

    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = Path(data_dir)
        self._indexes: dict[str, CourseVectorIndex] = {}

    def get_index(self, course_id: str) -> CourseVectorIndex:
        if course_id not in self._indexes:
            course_dir = self.data_dir / course_id
            chunks: list[DocumentChunk] = []
            if course_dir.exists():
                for ext in ("*.md", "*.txt"):
                    for file_path in sorted(course_dir.rglob(ext)):
                        chunks.extend(_parse_markdown_chunks(course_id, course_dir, file_path))
            self._indexes[course_id] = CourseVectorIndex(course_id, chunks)
        return self._indexes[course_id]

    def retrieve(
        self,
        course_id: str,
        query: str,
        top_k: int = 4,
        topic_id: Optional[str] = None,
    ) -> list[dict]:
        return self.get_index(course_id).search(query=query, top_k=top_k, topic_id=topic_id)
