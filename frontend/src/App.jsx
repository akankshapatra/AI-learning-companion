import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import {
  fetchState,
  generateQuiz,
  resetDemo,
  sendChat,
  submitQuiz,
  updateSettings,
} from "./api.js";
import TopBar from "./components/TopBar.jsx";
import MasteryBoard from "./components/MasteryBoard.jsx";
import CoachChat from "./components/CoachChat.jsx";
import StudyPlanCard from "./components/StudyPlanCard.jsx";
import AgentTraceCard from "./components/AgentTraceCard.jsx";

const COURSE_ID = "dbms";

function initialWelcomeMessage(appState) {
  const top = appState?.topics?.[0];
  const topPct = top ? Math.round(top.mastery_score * 100) : 42;
  const days = appState?.settings?.days_until_exam ?? 5;
  const hours = appState?.settings?.daily_hours ?? 2.0;

  return {
    id: "welcome",
    role: "assistant",
    adaptiveLevel: "Foundational",
    intent: "triage_ready",
    text:
      `### Welcome to ExamTriage AI\n` +
      `Your **${appState?.settings?.course_code || "DBMS"}** exam is in **${days} days** (${hours} hrs/day). ` +
      `Deterministic triage flagged **${top?.title || "Normalization"}** as your #1 priority (${topPct}% mastery, high exam weight, prerequisite for Transactions).\n\n` +
      `- Click **"I don't understand normalization—explain it and test me"** below to run a RAG-grounded explanation + inline micro-quiz.\n` +
      `- Submit the quiz to watch mastery, weak sub-concepts, priority rankings, the study plan, and the **Agent Trace** update live.`,
    citations: [],
  };
}

export default function App() {
  const [appState, setAppState] = useState(null);
  const [traceEvents, setTraceEvents] = useState([]);
  const [messages, setMessages] = useState([]);
  const [focusedTopicId, setFocusedTopicId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const loadInitialState = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const data = await fetchState(COURSE_ID);
      setAppState(data);
      setTraceEvents(data.recent_trace || []);
      setMessages([initialWelcomeMessage(data)]);
    } catch (err) {
      setError(err.message || "Failed to connect to ExamTriage backend.");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    loadInitialState();
  }, [loadInitialState]);

  const handleUpdateSettings = async (daysUntilExam, dailyHours) => {
    setBusy(true);
    setError(null);
    try {
      const next = await updateSettings(COURSE_ID, daysUntilExam, dailyHours);
      setAppState(next);
      setTraceEvents(next.recent_trace || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleResetDemo = async () => {
    setBusy(true);
    setError(null);
    try {
      const resetState = await resetDemo(COURSE_ID);
      setAppState(resetState);
      setTraceEvents(resetState.recent_trace || []);
      setFocusedTopicId(null);
      setMessages([initialWelcomeMessage(resetState)]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSendMessage = async (text, topicId = null) => {
    const userMsg = {
      id: `user_${Date.now()}`,
      role: "user",
      text,
    };
    setMessages((prev) => [...prev, userMsg]);
    setBusy(true);
    setError(null);

    try {
      const res = await sendChat(COURSE_ID, text, topicId);
      setAppState(res.state);
      setTraceEvents(res.trace_events || res.state?.recent_trace || []);

      const assistantMsg = {
        id: `ai_${Date.now()}`,
        role: "assistant",
        text: res.reply,
        intent: res.intent,
        adaptiveLevel: res.adaptive_level,
        citations: res.citations || [],
        quiz: res.quiz || null,
        quizResult: null,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleLaunchQuiz = async (topicId) => {
    if (!topicId) return;
    setFocusedTopicId(topicId);
    setBusy(true);
    setError(null);

    try {
      const quiz = await generateQuiz(COURSE_ID, topicId, 3);
      const nextState = await fetchState(COURSE_ID);
      setAppState(nextState);
      setTraceEvents(nextState.recent_trace || []);

      setMessages((prev) => [
        ...prev,
        {
          id: `quiz_msg_${Date.now()}`,
          role: "assistant",
          intent: "quiz_generate",
          adaptiveLevel: "Targeted Check",
          text: `Generated a **3-question diagnostic micro-quiz** for **${quiz.topic_title}**. Answer all questions below and submit to recalculate mastery and rebalance your study schedule.`,
          citations: [],
          quiz,
          quizResult: null,
        },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitQuiz = async (messageId, topicId, questions, answers) => {
    setBusy(true);
    setError(null);
    try {
      const res = await submitQuiz(COURSE_ID, topicId, questions, answers);
      setAppState(res.state);
      setTraceEvents(res.trace_events || []);

      setMessages((prev) =>
        prev.map((m) =>
          m.id === messageId ? { ...m, quizResult: res.result } : m
        )
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-100/80 text-slate-900">
      <TopBar
        settings={appState?.settings}
        busy={busy}
        onUpdateSettings={handleUpdateSettings}
        onResetDemo={handleResetDemo}
      />

      {error && (
        <div className="mx-auto mt-3 max-w-[1600px] px-4 sm:px-6">
          <div className="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-800">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={() => setError(null)}
              className="font-semibold underline"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <main className="mx-auto grid max-w-[1600px] grid-cols-1 gap-4 px-4 py-4 sm:px-6 lg:grid-cols-12">
        {/* Left Column: Mastery & Priority Board */}
        <div className="lg:col-span-3">
          <MasteryBoard
            topics={appState?.topics || []}
            recommendation={appState?.next_recommendation}
            focusedTopicId={focusedTopicId}
            busy={busy}
            onFocusTopic={setFocusedTopicId}
            onLaunchQuiz={handleLaunchQuiz}
          />
        </div>

        {/* Center Column: Coach Chat & Inline Quiz */}
        <div className="lg:col-span-5">
          <CoachChat
            messages={messages}
            topics={appState?.topics || []}
            focusedTopicId={focusedTopicId}
            busy={busy}
            onClearFocus={() => setFocusedTopicId(null)}
            onSendMessage={handleSendMessage}
            onSubmitQuiz={handleSubmitQuiz}
          />
        </div>

        {/* Right Column: Live Study Plan + Agent Trace */}
        <div className="flex flex-col gap-4 lg:col-span-4">
          <StudyPlanCard studyPlan={appState?.study_plan} />
          <AgentTraceCard traceEvents={traceEvents} />
        </div>
      </main>
    </div>
  );
}
