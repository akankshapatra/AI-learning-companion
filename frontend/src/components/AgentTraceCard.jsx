import React, { useState } from "react";
import { Activity, ChevronDown, ChevronRight } from "lucide-react";

const AGENT_COLORS = {
  Orchestrator: "bg-slate-900 text-white",
  RAG: "bg-sky-100 text-sky-800",
  Tutor: "bg-indigo-100 text-indigo-800",
  Assessment: "bg-purple-100 text-purple-800",
  Mastery: "bg-emerald-100 text-emerald-800",
  Recommender: "bg-amber-100 text-amber-800",
  Planner: "bg-teal-100 text-teal-800",
};

export default function AgentTraceCard({ traceEvents }) {
  const [expandedStep, setExpandedStep] = useState(null);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
      <div className="mb-2.5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-indigo-600" />
          <h2 className="text-sm font-bold text-slate-900">Agent Trace</h2>
        </div>
        <span className="font-mono text-[11px] text-slate-500">
          {traceEvents?.length || 0} steps
        </span>
      </div>

      {!traceEvents?.length ? (
        <p className="text-xs text-slate-500">
          Run any chat prompt, quiz, or setting update to inspect the agent pipeline.
        </p>
      ) : (
        <div className="relative space-y-2.5 pl-3 before:absolute before:top-2 before:bottom-2 before:left-[5px] before:w-px before:bg-slate-200">
          {traceEvents.map((ev) => {
            const isExpanded = expandedStep === ev.step;
            const badgeClass =
              AGENT_COLORS[ev.agent] || "bg-slate-100 text-slate-800";
            const hasDetails =
              ev.details && Object.keys(ev.details).length > 0;

            return (
              <div key={`${ev.step}_${ev.agent}`} className="relative pl-3">
                <span className="absolute top-2 -left-[10px] h-2 w-2 rounded-full bg-indigo-600 ring-2 ring-white" />
                <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-2">
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-[10px] font-bold text-slate-400">
                        0{ev.step}
                      </span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${badgeClass}`}
                      >
                        {ev.agent}
                      </span>
                      <span className="font-mono text-[10px] text-slate-500">
                        {ev.action}
                      </span>
                    </div>
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[9px] font-semibold uppercase ${
                        ev.status === "fallback"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {ev.status}
                    </span>
                  </div>

                  <p className="mt-1 text-[11px] leading-snug text-slate-700">
                    {ev.summary}
                  </p>

                  {hasDetails && (
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedStep(isExpanded ? null : ev.step)
                      }
                      className="mt-1 inline-flex items-center gap-0.5 text-[10px] font-semibold text-indigo-600 hover:text-indigo-800"
                    >
                      {isExpanded ? (
                        <ChevronDown className="h-3 w-3" />
                      ) : (
                        <ChevronRight className="h-3 w-3" />
                      )}
                      {isExpanded ? "Hide details" : "Inspect payload"}
                    </button>
                  )}

                  {isExpanded && hasDetails && (
                    <pre className="mt-1.5 overflow-x-auto rounded bg-slate-900 p-2 font-mono text-[10px] text-slate-100">
                      {JSON.stringify(ev.details, null, 2)}
                    </pre>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
