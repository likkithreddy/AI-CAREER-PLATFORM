const API_BASE_URL = "http://127.0.0.1:8000";

/**
 * Interview API
 */
export const interviewApi = {
  // Start role-based interview
  startRoleInterview: async (role, mode = "text", maxQuestions = 6) => {
    const response = await fetch(`${API_BASE_URL}/interview/start/role`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ role, mode, max_questions: maxQuestions }),
    });

    if (!response.ok) {
      throw new Error("Failed to start role interview");
    }

    return response.json();
  },

  // Start resume-based interview
  startResumeInterview: async (
    resumeFile,
    resumeSummary = "",
    mode = "text",
    maxQuestions = 6
  ) => {
    const formData = new FormData();
    formData.append("resume_file", resumeFile);
    formData.append("resume_summary", resumeSummary);
    formData.append("mode", mode);
    formData.append("max_questions", maxQuestions);

    const response = await fetch(`${API_BASE_URL}/interview/start/resume`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error("Failed to start resume interview");
    }

    return response.json();
  },

  // Submit answer
  submitAnswer: async (sessionId, answer) => {
    const response = await fetch(`${API_BASE_URL}/interview/answer`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ session_id: sessionId, answer }),
    });

    if (!response.ok) {
      throw new Error("Failed to submit answer");
    }

    return response.json();
  },

  // End interview
  endInterview: async (sessionId) => {
    const response = await fetch(`${API_BASE_URL}/interview/end`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ session_id: sessionId }),
    });

    if (!response.ok) {
      throw new Error("Failed to end interview");
    }

    return response.json();
  },

  // Get report
  getReport: async (sessionId) => {
    const response = await fetch(
      `${API_BASE_URL}/interview/report/${sessionId}`
    );

    if (!response.ok) {
      throw new Error("Failed to fetch report");
    }

    return response.json();
  },
};