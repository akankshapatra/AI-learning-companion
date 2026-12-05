const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }
  return res.json();
}

export function fetchState(courseId = "dbms") {
  return request(`/api/state?course_id=${encodeURIComponent(courseId)}`);
}

export function updateSettings(courseId, daysUntilExam, dailyHours) {
  return request("/api/settings", {
    method: "POST",
    body: JSON.stringify({
      course_id: courseId,
      days_until_exam: daysUntilExam,
      daily_hours: dailyHours,
    }),
  });
}

export function resetDemo(courseId = "dbms") {
  return request("/api/reset-demo", {
    method: "POST",
    body: JSON.stringify({ course_id: courseId }),
  });
}

export function sendChat(courseId, message, topicId = null) {
  return request("/api/chat", {
    method: "POST",
    body: JSON.stringify({
      course_id: courseId,
      message,
      topic_id: topicId,
    }),
  });
}

export function generateQuiz(courseId, topicId, count = 3) {
  return request("/api/quiz/generate", {
    method: "POST",
    body: JSON.stringify({
      course_id: courseId,
      topic_id: topicId,
      count,
    }),
  });
}

export function submitQuiz(courseId, topicId, questions, answers) {
  return request("/api/quiz/submit", {
    method: "POST",
    body: JSON.stringify({
      course_id: courseId,
      topic_id: topicId,
      questions,
      answers,
    }),
  });
}
