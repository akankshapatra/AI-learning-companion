"""Tests for course-agnostic Markdown chunking and NumPy TF-IDF RAG retrieval."""

from __future__ import annotations

from backend.app.rag.retriever import CourseRAGRegistry


def test_rag_retrieves_grounded_normalization_chunks():
    rag = CourseRAGRegistry()
    results = rag.retrieve(
        course_id="dbms",
        query="Explain 3NF vs BCNF and lossless join decomposition",
        top_k=3,
        topic_id="normalization",
    )

    assert len(results) == 3
    assert all(r["topic_id"] == "normalization" for r in results)
    sections = " ".join(r["section"] for r in results).lower()
    assert "3nf" in sections or "bcnf" in sections
    assert all(r["source_file"].endswith(".md") for r in results)


def test_rag_retrieves_btree_pyqs_and_notes():
    rag = CourseRAGRegistry()
    results = rag.retrieve(
        course_id="dbms",
        query="B+ tree order block size pointer leaf split",
        top_k=3,
        topic_id="indexing",
    )
    assert len(results) >= 2
    assert any("indexing" in r["topic_id"] for r in results)
