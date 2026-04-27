import axios from "axios";

const API_BASE_URL = "http://127.0.0.1:8000";

/**
 * Resume API
 */
export const resumeApi = {
  // Analyze resume against job description
  analyzeResume: async (
    resumeFile,
    jobDescriptionFile = null,
    jobDescriptionText = null
  ) => {
    const formData = new FormData();
    formData.append("resume", resumeFile);

    if (jobDescriptionFile) {
      formData.append("job_description_file", jobDescriptionFile);
    }

    if (jobDescriptionText) {
      formData.append("job_description_text", jobDescriptionText);
    }

    try {
      const response = await axios.post(
        `${API_BASE_URL}/resume/analyze`,
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      return response.data;
    } catch (error) {
      throw new Error(
        error.response?.data?.detail || "Failed to analyze resume"
      );
    }
  },

  // Upload resume
  uploadResume: async (resumeFile) => {
    const formData = new FormData();
    formData.append("file", resumeFile);

    try {
      const response = await axios.post(
        `${API_BASE_URL}/resume/upload`,
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      return response.data;
    } catch (error) {
      throw new Error(
        error.response?.data?.detail || "Failed to upload resume"
      );
    }
  },
};