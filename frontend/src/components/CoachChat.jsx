import React, { useEffect, useRef, useState } from "react";
import {
  Bot,
  ChevronDown,
  ChevronUp,
  FileText,
  Send,
  Sparkles,
  User,
  X,
} from "lucide-react";
import InlineQuizCard from "./InlineQuizCard.jsx";

const QUICK_CHIPS = [
  "I don't understand normalization—explain it and test me",
  "Explain 3NF vs BCNF",
  "Quiz me on Normalization",
  "What should I study next?",
  "Update my study plan",
];

function formatInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[11px] text-indigo-700"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function FormattedReply({ text }) {
  const lines = (text || "").split("\n");
  return (
    <div className="space-y-1.5 text-xs leading-relaxed text-slate-800 sm:text-[13px]">
      {lines.map((line, i) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={i} className="h-1" />;
        if (trimmed === "---") {
          return <hr key={i} className="my-2 border-slate-200" />;
        }
        if (trimmed.startsWith("### ")) {
          return (
            <h4
              key={i}
              className="pt-1 text-xs font-bold text-slate-900 sm:text-sm"
            >
              {trimmed.slice(4)}
            </h4>
          );
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-indigo-500" />
              <span>{formatInline(trimmed.slice(2))}</span>
            </div>
          );
        }
        return <p key={i}>{formatInline(trimmed)}</p>;
      })}
    </div>
  );
}

function CitationBadges({ citations }) {
  const [openId, setOpenId] = useState(null);
  if (!citations?.length) return null;

  return (
    <div className="mt-2.5 border-t border-slate-100 pt-2">
      <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
        Grounded Citations ({citations.length})
      </div>
      <div className="flex flex-wrap gap-1.5">
        {citations.map((cit) => {
          const isOpen = openId === cit.chunk_id;
          return (
            <button
              key={cit.chunk_id}
              type="button"
              onClick={() => setOpenId(isOpen ? null : cit.chunk_id)}
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium transition ${
                isOpen
                  ? "border-indigo-400 bg-indigo-50 text-indigo-800"
                  : "border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300"
              }`}
            >
              <FileText className="h-3 w-3 text-indigo-500" />
              <span className="max-w-[200px] truncate">
                {cit.source_file} · {cit.section}
              </span>
              {isOpen ? (
                <ChevronUp className="h-3 w-3" />
              ) : (
                <ChevronDown className="h-3 w-3" />
              )}
            </button>
          );
        })}
      </div>

      {openId && (
        <div className="mt-2 rounded-lg border border-indigo-100 bg-slate-50 p-2.5 text-[11px] leading-relaxed text-slate-700">
          {citations.find((c) => c.chunk_id === openId)?.snippet}
        </div>
      )}
    </div>
  );
}

export default function CoachChat({
  messages,
  topics,
  focusedTopicId,
  busy,
  onClearFocus,
  onSendMessage,
  onSubmitQuiz,
}) {
  const [input, setInput] = useState("");
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  const focusedTopic = topics.find((t) => t.topic_id === focusedTopicId);

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || busy) return;
    setInput("");
    onSendMessage(trimmed, focusedTopicId);
  };

  return (
    <section className="flex h-[calc(100vh-110px)] min-h-[600px] flex-col rounded-xl border border-slate-200 bg-white shadow-xs">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-100 text-indigo-700">
            <Bot className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              ExamTriage Coach &amp; Micro-Quiz
            </h2>
            <p className="text-[11px] text-slate-500">
              RAG-grounded explanations + closed-loop diagnostic assessments
            </p>
          </div>
        </div>
        {focusedTopic && (
          <div className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-[11px] font-semibold text-indigo-700 ring-1 ring-indigo-200">
            <span>Focus: {focusedTopic.topic_id}</span>
            <button
              type="button"
              onClick={onClearFocus}
              className="rounded-full p-0.5 hover:bg-indigo-100"
              aria-label="Clear focused topic"
            >
              <X className="h-3 w-3" />
            </button>
          </div>
        )}
      </div>

      {/* Messages Stream */}
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex gap-2.5 ${
              msg.role === "user" ? "justify-end" : "justify-start"
            }`}
          >
            {msg.role !== "user" && (
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-white">
                <Sparkles className="h-3.5 w-3.5" />
              </div>
            )}

            <div
              className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 ${
                msg.role === "user"
                  ? "bg-indigo-600 text-white shadow-xs"
                  : "border border-slate-200 bg-slate-50/70 text-slate-800"
              }`}
            >
              {msg.role === "user" ? (
                <p className="text-xs leading-relaxed sm:text-[13px]">
                  {msg.text}
                </p>
              ) : (
                <>
                  {(msg.adaptiveLevel || msg.intent) && (
                    <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
                      {msg.adaptiveLevel && (
                        <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-bold text-indigo-700">
                          Level: {msg.adaptiveLevel}
                        </span>
                      )}
                      {msg.intent && (
                        <span className="rounded-full bg-slate-200/80 px-2 py-0.5 font-mono text-[10px] font-medium text-slate-700">
                          {msg.intent}
                        </span>
                      )}
                    </div>
                  )}

                  <FormattedReply text={msg.text} />

                  <CitationBadges citations={msg.citations} />

                  {msg.quiz && (
                    <InlineQuizCard
                      quiz={msg.quiz}
                      result={msg.quizResult}
                      busy={busy}
                      onSubmitQuiz={(topicId, questions, answers) =>
                        onSubmitQuiz(msg.id, topicId, questions, answers)
                      }
                    />
                  )}
                </>
              )}
            </div>

            {msg.role === "user" && (
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                <User className="h-3.5 w-3.5" />
              </div>
            )}
          </div>
        ))}

        {busy && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="inline-block h-2 w-2 animate-ping rounded-full bg-indigo-600" />
            <span>Orchestrating RAG retrieval, evaluation, and planning...</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Quick Chips + Composer */}
      <div className="border-t border-slate-200 bg-slate-50/70 p-3">
        <div className="mb-2.5 flex flex-wrap gap-1.5">
          {QUICK_CHIPS.map((chip) => (
            <button
              key={chip}
              type="button"
              disabled={busy}
              onClick={() => onSendMessage(chip, focusedTopicId)}
              className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 shadow-2xs transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"
            >
              {chip}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <input
            type="text"
            value={input}
            disabled={busy}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              focusedTopic
                ? `Ask about ${focusedTopic.title} or request a quiz...`
                : "Ask a DBMS question, request a quiz, or rebalance your study plan..."
            }
            className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none sm:text-[13px]"
          />
          <button
            type="submit"
            disabled={!input.trim() || busy}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            Send
          </button>
        </form>
      </div>
    </section>
  );
}
