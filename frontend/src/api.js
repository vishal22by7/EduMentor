import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
});

export const startSession = async (studentName, grade, subject, topic = null) => {
  try {
    const response = await api.post('/session/start', {
      student_name: studentName,
      grade: parseInt(grade),
      subject: subject.toLowerCase(),
      topic: topic || null,
    });
    return response.data;
  } catch (error) {
    console.error('Error starting session:', error);
    throw new Error(
      error.response?.data?.detail || 'Failed to start session. Please try again.'
    );
  }
};

export const sendMessage = async (sessionId, message) => {
  try {
    const response = await api.post('/chat', {
      session_id: sessionId,
      message: message,
    });
    return response.data;
  } catch (error) {
    console.error('Error sending message:', error);

    if (error.response?.status === 404) {
      throw new Error('Session expired. Please start a new session.');
    }

    return {
      response: "I'm having trouble connecting right now. Please try again! 🤔",
      session_id: sessionId,
      timestamp: new Date().toISOString(),
      hint_available: true,
    };
  }
};

export const getHint = async (sessionId, context) => {
  try {
    const response = await api.post('/hint', {
      session_id: sessionId,
      context: context,
    });
    return response.data;
  } catch (error) {
    console.error('Error getting hint:', error);
    return {
      hint: "Try breaking the problem into smaller steps! 💡",
      session_id: sessionId,
    };
  }
};

export const getHistory = async (sessionId) => {
  try {
    const response = await api.get(`/session/${sessionId}/history`);
    return response.data;
  } catch (error) {
    console.error('Error fetching history:', error);
    throw new Error(
      error.response?.data?.detail || 'Failed to fetch history.'
    );
  }
};

export const getSessionSummary = async (sessionId) => {
  try {
    const response = await api.get(`/session/${sessionId}/summary`);
    return response.data;
  } catch (error) {
    console.error('Error getting summary:', error);
    throw new Error(
      error.response?.data?.detail || 'Failed to get session summary.'
    );
  }
};

export const checkHealth = async () => {
  try {
    const response = await api.get('/health');
    return response.data;
  } catch (error) {
    console.error('Health check failed:', error);
    return { 
      status: 'unhealthy',
      message: 'Unable to connect to server',
      llm_available: false 
    };
  }
};

export const deleteSession = async (sessionId) => {
  try {
    await api.delete(`/session/${sessionId}`);
  } catch (error) {
    console.error('Error deleting session:', error);
  }
};

export default api;
