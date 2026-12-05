import React, { useState } from "react";
import { CheckCircle2, ClipboardCheck, XCircle } from "lucide-react";

export default function InlineQuizCard({
  quiz,
  result,
  busy,
  onSubmitQuiz,
}) {
  const [answers, setAnswers] = useState({});

  const allAnswered = quiz.questions.every(
    (q) => Boolean((answers[q.question_id] || "").trim())
  );

  const handleSelect = (questionId, value) => {
    if (result) return;
    setAnswers((prev) => ({ ...prev, [questionId]: value }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!allAnswered || busy || result) return;
    onSubmitQuiz(quiz.topic_id, quiz.questions, answers);
  };

  const evalByQid = {};
  if (result?.evaluations) {
    for (const ev of result.evaluations) {
      evalByQid[ev.question_id] = ev;
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-3 rounded-xl border border-indigo-200 bg-white p-3.5 shadow-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
        <div className="flex items-center gap-2">
          <ClipboardCheck className="h-4 w-4 text-indigo-600" />
          <span className="text-xs font-bold uppercase tracking-wider text-indigo-700">
            Diagnostic Micro-Quiz · {quiz.topic_title}
          </span>
        </div>
        {result && (
          <span
            className={`rounded-full px-2.5 py-0.5 font-mono text-xs font-bold ${
              result.score_ratio >= 0.6
                ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200"
                : "bg-rose-50 text-rose-700 ring-1 ring-rose-200"
            }`}
          >
            Score: {result.correct_count}/{result.total_count} (
            {Math.round(result.score_ratio * 100)}%)
          </span>
        )}
      </div>

      <div className="mt-3 flex flex-col gap-3.5">
        {quiz.questions.map((q, idx) => {
          const ev = evalByQid[q.question_id];
          const chosen = answers[q.question_id] || "";

          return (
            <div
              key={q.question_id}
              className="rounded-lg border border-slate-200 bg-slate-50/70 p-3"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="text-xs font-semibold leading-relaxed text-slate-900">
                  <span className="mr-1.5 font-mono text-indigo-600">
                    Q{idx + 1}.
                  </span>
                  {q.prompt}
                </p>
                <span className="shrink-0 rounded bg-slate-200/80 px-1.5 py-0.5 text-[10px] font-medium text-slate-700">
                  {q.subtopic}
                </span>
              </div>

              {q.question_type === "mcq" && q.options?.length > 0 ? (
                <div className="mt-2.5 flex flex-col gap-1.5">
                  {q.options.map((opt) => {
                    const isSelected = chosen === opt;
                    const isCorrectOpt = ev && opt === ev.correct_answer;
                    const isWrongSelected =
                      ev && isSelected && !ev.is_correct;

                    let optionStyle =
                      "border-slate-200 bg-white text-slate-700 hover:border-indigo-300";
                    if (!ev && isSelected) {
                      optionStyle =
                        "border-indigo-600 bg-indigo-50 text-indigo-900 font-medium";
                    } else if (isCorrectOpt) {
                      optionStyle =
                        "border-emerald-500 bg-emerald-50 text-emerald-900 font-medium";
                    } else if (isWrongSelected) {
                      optionStyle =
                        "border-rose-400 bg-rose-50 text-rose-900";
                    }

                    return (
                      <label
                        key={opt}
                        className={`flex cursor-pointer items-start gap-2 rounded-lg border px-2.5 py-2 text-xs transition ${optionStyle}`}
                      >
                        <input
                          type="radio"
                          name={`${quiz.quiz_id}_${q.question_id}`}
                          value={opt}
                          checked={isSelected}
                          disabled={Boolean(result)}
                          onChange={() => handleSelect(q.question_id, opt)}
                          className="mt-0.5 accent-indigo-600"
                        />
                        <span className="flex-1">{opt}</span>
                      </label>
                    );
                  })}
                </div>
              ) : (
                <input
                  type="text"
                  value={chosen}
                  disabled={Boolean(result)}
                  onChange={(e) => handleSelect(q.question_id, e.target.value)}
                  placeholder="Type your concise answer..."
                  className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                />
              )}

              {ev && (
                <div
                  className={`mt-2.5 flex items-start gap-2 rounded-lg p-2 text-xs ${
                    ev.is_correct
                      ? "bg-emerald-50 text-emerald-900"
                      : "bg-rose-50 text-rose-900"
                  }`}
                >
                  {ev.is_correct ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                  )}
                  <div>
                    <p className="font-semibold">
                      {ev.is_correct
                        ? "Correct"
                        : `Incorrect — Expected: ${ev.correct_answer}`}
                    </p>
                    <p className="mt-0.5 opacity-90">{ev.explanation}</p>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {!result ? (
        <div className="mt-3 flex items-center justify-between gap-2">
          <span className="text-[11px] text-slate-500">
            Submitting updates mastery, weak subtopics, priority rank &amp; study plan.
          </span>
          <button
            type="submit"
            disabled={!allAnswered || busy}
            className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? "Evaluating..." : "Submit Quiz"}
          </button>
        </div>
      ) : (
        <div className="mt-3 rounded-lg border border-indigo-100 bg-indigo-50/70 p-2.5 text-xs text-indigo-950">
          <span className="font-semibold">Closed-Loop Update Applied:</span>{" "}
          Mastery moved{" "}
          <span className="font-mono font-bold">
            {Math.round(result.old_mastery * 100)}% →{" "}
            {Math.round(result.new_mastery * 100)}%
          </span>{" "}
          (
          <span className="font-mono font-semibold">
            {result.mastery_delta >= 0 ? "+" : ""}
            {Math.round(result.mastery_delta * 1000) / 10}%
          </span>
          ).
          {result.newly_flagged_subtopics?.length > 0 && (
            <span>
              {" "}
              Newly flagged gaps:{" "}
              <strong>{result.newly_flagged_subtopics.join(", ")}</strong>.
            </span>
          )}
        </div>
      )}
    </form>
  );
}
