import React from "react";
import { CalendarDays, RefreshCw } from "lucide-react";

function blockBadgeStyle(blockType) {
  if (blockType === "Concept Review") {
    return "bg-rose-50 text-rose-700 ring-rose-200";
  }
  if (blockType === "Micro-Quiz Check") {
    return "bg-indigo-50 text-indigo-700 ring-indigo-200";
  }
  return "bg-amber-50 text-amber-700 ring-amber-200";
}

export default function StudyPlanCard({ studyPlan }) {
  if (!studyPlan) return null;
  const totalHours = (studyPlan.total_minutes / 60).toFixed(1);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CalendarDays className="h-4 w-4 text-indigo-600" />
          <h2 className="text-sm font-bold text-slate-900">
            Live Study Plan
          </h2>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
          {totalHours}h ({studyPlan.total_minutes}m)
        </span>
      </div>

      {/* What Changed Banner */}
      {studyPlan.what_changed && (
        <div className="mt-2.5 flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50/80 p-2.5 text-xs text-emerald-950">
          <RefreshCw className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-700" />
          <div>
            <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-800">
              What Changed
            </div>
            <p className="mt-0.5 leading-snug">{studyPlan.what_changed}</p>
          </div>
        </div>
      )}

      {/* Day-by-Day Schedule */}
      <div className="mt-3 flex max-h-[340px] flex-col gap-2.5 overflow-y-auto pr-1">
        {studyPlan.days?.map((day) => (
          <div
            key={day.day}
            className="rounded-lg border border-slate-200 bg-slate-50/60 p-2.5"
          >
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-900">
                {day.label}
              </span>
              <span className="font-mono text-[11px] font-semibold text-slate-500">
                {day.total_minutes}m
              </span>
            </div>

            <div className="flex flex-col gap-1.5">
              {day.blocks?.map((blk, idx) => (
                <div
                  key={`${day.day}_${blk.topic_id}_${idx}`}
                  className="flex items-start justify-between gap-2 rounded-md border border-slate-200/80 bg-white px-2.5 py-1.5"
                >
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold text-slate-800">
                      {blk.topic_title}
                    </div>
                    <div className="mt-0.5 flex flex-wrap items-center gap-1">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ring-1 ring-inset ${blockBadgeStyle(
                          blk.block_type
                        )}`}
                      >
                        {blk.block_type}
                      </span>
                      {blk.focus_subtopics?.slice(0, 2).map((sub) => (
                        <span
                          key={sub}
                          className="text-[10px] text-slate-500"
                        >
                          · {sub}
                        </span>
                      ))}
                    </div>
                  </div>
                  <span className="shrink-0 font-mono text-xs font-bold text-indigo-700">
                    {blk.minutes}m
                  </span>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
