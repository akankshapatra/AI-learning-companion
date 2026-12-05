import React, { useState } from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  ChevronDown,
  ChevronUp,
  GitBranch,
  Layers,
  Play,
  Sparkles,
  Target,
} from "lucide-react";

function readinessColors(label) {
  switch (label) {
    case "At Risk":
      return "bg-rose-50 text-rose-700 ring-rose-600/20";
    case "Developing":
      return "bg-amber-50 text-amber-700 ring-amber-600/20";
    case "Proficient":
      return "bg-sky-50 text-sky-700 ring-sky-600/20";
    default:
      return "bg-emerald-50 text-emerald-700 ring-emerald-600/20";
  }
}

function progressBarColor(score) {
  if (score < 0.5) return "bg-rose-500";
  if (score < 0.72) return "bg-amber-500";
  if (score < 0.85) return "bg-sky-500";
  return "bg-emerald-500";
}

export default function MasteryBoard({
  topics,
  recommendation,
  focusedTopicId,
  busy,
  onFocusTopic,
  onLaunchQuiz,
}) {
  const [expandedId, setExpandedId] = useState(null);

  return (
    <aside className="flex flex-col gap-3">
      {/* Immediate Recommendation Card */}
      {recommendation?.topic_id && (
        <section className="rounded-xl border border-indigo-200 bg-gradient-to-br from-indigo-50/90 to-white p-3.5 shadow-xs">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-indigo-700">
              <Sparkles className="h-3.5 w-3.5" />
              Next Triage Action
            </div>
            <span className="rounded-full bg-indigo-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white">
              Priority {Number(recommendation.priority_score || 0).toFixed(2)}
            </span>
          </div>
          <h2 className="mt-1.5 text-sm font-bold text-slate-900">
            {recommendation.topic_title}
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-slate-700">
            {recommendation.recommended_action}
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => onLaunchQuiz(recommendation.suggested_quiz_topic)}
            className="mt-2.5 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            Launch Recommended 3-Q Quiz
          </button>
        </section>
      )}

      {/* Mastery & Priority List */}
      <section className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-bold text-slate-900">
              Mastery &amp; Priority Board
            </h2>
          </div>
          <span className="text-[11px] font-medium text-slate-500">
            Ranked by Priority
          </span>
        </div>

        <div className="flex flex-col gap-2.5">
          {topics.map((topic) => {
            const masteryPct = Math.round(topic.mastery_score * 100);
            const weightPct = Math.round(topic.exam_weight * 100);
            const deltaPct = Math.round(topic.mastery_delta * 1000) / 10;
            const isFocused = focusedTopicId === topic.topic_id;
            const isExpanded = expandedId === topic.topic_id;
            const breakdown = topic.priority_breakdown || {};

            return (
              <div
                key={topic.topic_id}
                className={`rounded-xl border p-3 transition ${
                  isFocused
                    ? "border-indigo-500 bg-indigo-50/40 ring-1 ring-indigo-500/20"
                    : "border-slate-200 bg-slate-50/50 hover:border-slate-300"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-md bg-slate-900 px-1.5 font-mono text-[11px] font-bold text-white">
                        #{topic.priority_rank}
                      </span>
                      <span
                        className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset ${readinessColors(
                          topic.readiness_label
                        )}`}
                      >
                        {topic.readiness_label}
                      </span>
                      <span className="rounded bg-slate-200/70 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                        {weightPct}% weight
                      </span>
                    </div>
                    <h3 className="mt-1.5 text-sm font-semibold leading-snug text-slate-900">
                      {topic.title}
                    </h3>
                  </div>

                  <div className="text-right">
                    <div className="font-mono text-xs font-bold text-indigo-700">
                      P={topic.priority_score.toFixed(2)}
                    </div>
                    {deltaPct !== 0 && (
                      <div
                        className={`mt-0.5 inline-flex items-center gap-0.5 font-mono text-[11px] font-semibold ${
                          deltaPct > 0 ? "text-emerald-600" : "text-rose-600"
                        }`}
                      >
                        {deltaPct > 0 ? (
                          <ArrowUpRight className="h-3 w-3" />
                        ) : (
                          <ArrowDownRight className="h-3 w-3" />
                        )}
                        {deltaPct > 0 ? `+${deltaPct}%` : `${deltaPct}%`}
                      </div>
                    )}
                  </div>
                </div>

                {/* Mastery Progress Bar */}
                <div className="mt-2">
                  <div className="mb-1 flex items-center justify-between text-[11px]">
                    <span className="font-medium text-slate-600">Mastery</span>
                    <span className="font-mono font-bold text-slate-800">
                      {masteryPct}%
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${progressBarColor(
                        topic.mastery_score
                      )}`}
                      style={{ width: `${masteryPct}%` }}
                    />
                  </div>
                </div>

                {/* Prerequisites & Downstream impact */}
                {(topic.prerequisites?.length > 0 ||
                  breakdown.downstream_impacted?.length > 0) && (
                  <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
                    {topic.prerequisites?.length > 0 && (
                      <span className="inline-flex items-center gap-1 rounded bg-white px-1.5 py-0.5 ring-1 ring-slate-200">
                        <GitBranch className="h-3 w-3 text-slate-400" />
                        Prereq: {topic.prerequisites.join(", ")}
                      </span>
                    )}
                    {breakdown.downstream_impacted?.length > 0 && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-50 px-1.5 py-0.5 font-medium text-amber-800 ring-1 ring-amber-200">
                        <AlertTriangle className="h-3 w-3 text-amber-600" />
                        Impacts {breakdown.downstream_impacted.join(", ")}
                      </span>
                    )}
                  </div>
                )}

                {/* Weak subtopics */}
                {topic.weak_subtopics?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {topic.weak_subtopics.map((sub) => (
                      <span
                        key={sub}
                        className="rounded-md bg-rose-50 px-1.5 py-0.5 text-[10px] font-medium text-rose-700 ring-1 ring-rose-200"
                      >
                        Gap: {sub}
                      </span>
                    ))}
                  </div>
                )}

                {/* Topic Actions + Formula Breakdown Toggle */}
                <div className="mt-2.5 flex items-center justify-between gap-2 border-t border-slate-200/70 pt-2">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() =>
                        onFocusTopic(isFocused ? null : topic.topic_id)
                      }
                      className={`inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-semibold transition ${
                        isFocused
                          ? "bg-indigo-600 text-white"
                          : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100"
                      }`}
                    >
                      <Target className="h-3 w-3" />
                      {isFocused ? "Focused" : "Focus"}
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onLaunchQuiz(topic.topic_id)}
                      className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-1 text-[11px] font-semibold text-indigo-700 ring-1 ring-indigo-200 transition hover:bg-indigo-50 disabled:opacity-50"
                    >
                      <Play className="h-3 w-3" />
                      Quiz
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() =>
                      setExpandedId(isExpanded ? null : topic.topic_id)
                    }
                    className="inline-flex items-center gap-0.5 text-[11px] font-medium text-slate-500 hover:text-slate-800"
                  >
                    Formula
                    {isExpanded ? (
                      <ChevronUp className="h-3 w-3" />
                    ) : (
                      <ChevronDown className="h-3 w-3" />
                    )}
                  </button>
                </div>

                {isExpanded && (
                  <div className="mt-2 grid grid-cols-2 gap-1 rounded-lg bg-white p-2 font-mono text-[10px] text-slate-600 ring-1 ring-slate-200">
                    <div>Weakness (40%): {breakdown.weakness?.toFixed(2)}</div>
                    <div>Weight (25%): {breakdown.exam_weight?.toFixed(2)}</div>
                    <div>Urgency (20%): {breakdown.urgency?.toFixed(2)}</div>
                    <div>Prereq (15%): {breakdown.prereq_boost?.toFixed(2)}</div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </aside>
  );
}
