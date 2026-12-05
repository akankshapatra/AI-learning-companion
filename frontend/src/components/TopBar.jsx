import React, { useEffect, useState } from "react";
import { BookOpen, CalendarClock, Clock, Cpu, RotateCcw } from "lucide-react";

export default function TopBar({
  settings,
  busy,
  onUpdateSettings,
  onResetDemo,
}) {
  const [days, setDays] = useState(settings?.days_until_exam ?? 5);
  const [hours, setHours] = useState(settings?.daily_hours ?? 2.0);

  useEffect(() => {
    if (settings) {
      setDays(settings.days_until_exam);
      setHours(settings.daily_hours);
    }
  }, [settings]);

  const commitDays = (nextVal) => {
    const parsed = Math.max(1, Math.min(60, Number(nextVal) || 1));
    setDays(parsed);
    if (settings && parsed !== settings.days_until_exam) {
      onUpdateSettings(parsed, hours);
    }
  };

  const commitHours = (nextVal) => {
    const parsed = Math.max(0.5, Math.min(16, Number(nextVal) || 0.5));
    setHours(parsed);
    if (settings && Math.abs(parsed - settings.daily_hours) > 0.01) {
      onUpdateSettings(days, parsed);
    }
  };

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                ExamTriage AI
              </h1>
              <span className="inline-flex items-center rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 ring-1 ring-inset ring-indigo-600/20">
                {settings?.course_code || "DBMS"}
              </span>
              <span className="hidden text-xs text-slate-500 md:inline">
                {settings?.course_name || "Database Management Systems"}
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Prerequisite-Aware Last-Mile Exam Triage &amp; Closed-Loop Study Coach
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {/* Exam in X days */}
          <label className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700">
            <CalendarClock className="h-3.5 w-3.5 text-indigo-600" />
            <span>Exam in</span>
            <input
              type="number"
              min={1}
              max={60}
              value={days}
              disabled={busy}
              onChange={(e) => setDays(e.target.value)}
              onBlur={(e) => commitDays(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && commitDays(e.currentTarget.value)}
              aria-label="Days until exam"
              className="w-12 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-center font-mono text-xs font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
            <span>days</span>
          </label>

          {/* Y hrs/day */}
          <label className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700">
            <Clock className="h-3.5 w-3.5 text-indigo-600" />
            <input
              type="number"
              min={0.5}
              max={16}
              step={0.5}
              value={hours}
              disabled={busy}
              onChange={(e) => setHours(e.target.value)}
              onBlur={(e) => commitHours(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && commitHours(e.currentTarget.value)}
              aria-label="Daily study hours"
              className="w-14 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-center font-mono text-xs font-semibold text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
            <span>hrs/day</span>
          </label>

          <div
            className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-600 xl:flex"
            title="Environment-configurable LLM + local RAG"
          >
            <Cpu className="h-3.5 w-3.5 text-slate-500" />
            <span className="font-mono">{settings?.llm_model || "qwen3:4b"}</span>
          </div>

          <button
            type="button"
            onClick={onResetDemo}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:bg-slate-100 disabled:opacity-50"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Demo
          </button>
        </div>
      </div>
    </header>
  );
}
