"""Environment-configurable LLM client with Ollama support and RAG-grounded fallback."""

from __future__ import annotations

import json
import re
from typing import Any, Optional

import httpx

from ..config import LLM_PROVIDER, LLM_TIMEOUT_SECONDS, OLLAMA_BASE_URL, OLLAMA_MODEL

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _strip_thinking(text: str) -> str:
    return _THINK_RE.sub("", text).strip()


class LLMClient:
    """Provider-abstracted LLM client defaulting to local Ollama (qwen3:4b)."""

    def __init__(
        self,
        provider: str = LLM_PROVIDER,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_MODEL,
        timeout: float = LLM_TIMEOUT_SECONDS,
    ) -> None:
        self.provider = provider
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _call_ollama(self, system_prompt: str, user_prompt: str) -> tuple[Optional[str], Optional[str]]:
        if self.provider != "ollama":
            return None, f"Provider '{self.provider}' configured in offline mode"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {"temperature": 0.25},
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
            content = data.get("message", {}).get("content", "")
            cleaned = _strip_thinking(content)
            if not cleaned:
                return None, "Empty response from Ollama"
            return cleaned, None
        except Exception as exc:  # pragma: no cover - network/service dependent
            return None, f"{type(exc).__name__}: {exc}"

    def generate_tutor_explanation(
        self,
        question: str,
        topic: dict[str, Any],
        adaptive_level: str,
        chunks: list[dict[str, Any]],
    ) -> tuple[str, bool, Optional[str]]:
        """Return (reply_text, used_llm, fallback_reason)."""
        weak_list = ", ".join(topic.get("weak_subtopics", [])) or "none flagged yet"
        mastery_pct = round(float(topic["mastery_score"]) * 100)

        context_blocks = []
        for idx, ch in enumerate(chunks, start=1):
            context_blocks.append(
                f"[{idx}] Source: {ch['source_file']} | Section: {ch['section']}\n{ch['full_content']}"
            )
        context_str = "\n\n".join(context_blocks) if context_blocks else "No course snippets found."

        system_prompt = (
            "You are ExamTriage AI, a concise, accurate engineering exam tutor. "
            "Answer ONLY using the provided course context. Cite sources inline as [Source: file — section]. "
            "Adapt depth to the student's mastery level and directly address any weak subtopics. "
            "Keep explanations crisp, structured with bullet points, and exam-focused. /no_think"
        )
        user_prompt = (
            f"Topic: {topic['title']} (Mastery: {mastery_pct}%, Adaptive Level: {adaptive_level})\n"
            f"Flagged Weak Subtopics: {weak_list}\n"
            f"Student Question: {question}\n\n"
            f"Course Context:\n{context_str}"
        )

        llm_text, err = self._call_ollama(system_prompt, user_prompt)
        if llm_text:
            return llm_text, True, None

        # Deterministic RAG-grounded fallback synthesis
        reply = self._synthesize_rag_explanation(question, topic, adaptive_level, chunks)
        return reply, False, err

    def _synthesize_rag_explanation(
        self,
        question: str,
        topic: dict[str, Any],
        adaptive_level: str,
        chunks: list[dict[str, Any]],
    ) -> str:
        mastery_pct = round(float(topic["mastery_score"]) * 100)
        weak_subs = topic.get("weak_subtopics", [])
        lines: list[str] = [
            f"### {topic['title']} — {adaptive_level} Triage Brief ({mastery_pct}% mastery)"
        ]
        if weak_subs:
            lines.append(
                f"**Priority gaps to close:** {', '.join(weak_subs)}."
            )

        if not chunks:
            lines.append(
                "No matching notes were retrieved for this query. Try asking about one of the core subtopics: "
                + ", ".join(topic.get("subtopics", [])[:4])
                + "."
            )
            return "\n\n".join(lines)

        lines.append("**Key Exam Points (grounded in course notes & PYQs):**")
        for ch in chunks[:3]:
            raw_lines = [
                ln.strip()
                for ln in ch["full_content"].splitlines()
                if ln.strip() and not ln.strip().startswith("#")
            ]
            excerpt = " ".join(raw_lines[:4])
            if len(excerpt) > 340:
                excerpt = excerpt[:337].rstrip() + "..."
            lines.append(f"- **{ch['section']}** (`{ch['source_file']}`): {excerpt}")

        if adaptive_level == "Foundational":
            lines.append(
                "**Exam Tip:** Focus first on step-by-step definitions and binary checks before attempting speed drills."
            )
        elif adaptive_level == "Intermediate":
            lines.append(
                "**Exam Tip:** Practice edge-case counterexamples (like prime attributes in 3NF vs BCNF or cycle detection)."
            )
        else:
            lines.append(
                "**Exam Tip:** You are close to exam-ready—verify speed and accuracy with a quick 3-question check."
            )
        return "\n\n".join(lines)

    def generate_quiz_with_llm(
        self,
        topic: dict[str, Any],
        chunks: list[dict[str, Any]],
        count: int,
    ) -> tuple[Optional[list[dict[str, Any]]], Optional[str]]:
        """Attempt to generate structured MCQ/short-answer quiz items via Ollama."""
        context_str = "\n\n".join(
            f"Section: {c['section']}\n{c['full_content']}" for c in chunks[:3]
        )
        weak = ", ".join(topic.get("weak_subtopics", [])) or ", ".join(topic.get("subtopics", [])[:3])
        system_prompt = (
            "You are an engineering exam quiz generator. Output ONLY valid JSON: an array of "
            f"{count} question objects with keys: subtopic, question_type ('mcq'), prompt, "
            "options (array of 4 strings), correct_answer (exact string matching one option), explanation. "
            "/no_think"
        )
        user_prompt = (
            f"Topic: {topic['title']}\nTarget weak/key subtopics: {weak}\n"
            f"Course notes:\n{context_str}"
        )
        raw, err = self._call_ollama(system_prompt, user_prompt)
        if not raw:
            return None, err

        try:
            json_match = re.search(r"\[.*\]", raw, re.DOTALL)
            parsed = json.loads(json_match.group(0) if json_match else raw)
            if not isinstance(parsed, list) or len(parsed) < count:
                return None, "LLM quiz JSON did not contain enough items"
            validated: list[dict[str, Any]] = []
            for idx, item in enumerate(parsed[:count], start=1):
                options = item.get("options") or []
                correct = str(item.get("correct_answer", "")).strip()
                if not isinstance(options, list) or len(options) < 2 or correct not in options:
                    return None, "LLM quiz item failed option validation"
                validated.append(
                    {
                        "question_id": f"{topic['topic_id']}_llm_q{idx}",
                        "topic_id": topic["topic_id"],
                        "subtopic": str(item.get("subtopic") or topic["title"]),
                        "question_type": "mcq",
                        "prompt": str(item["prompt"]).strip(),
                        "options": [str(o) for o in options[:4]],
                        "correct_answer": correct,
                        "explanation": str(item.get("explanation", "Grounded in course notes.")).strip(),
                        "keywords": [],
                    }
                )
            return validated, None
        except Exception as exc:
            return None, f"Invalid LLM quiz JSON: {exc}"
