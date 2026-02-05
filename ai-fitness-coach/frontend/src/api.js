/**
 * API client for communicating with the AI Fitness Coach backend.
 */

import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // 30 second timeout for AI operations
});

// Request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('API Request Error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    console.error('API Response Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

// ============== User API ==============

export const userAPI = {
  create: async (userData) => {
    const response = await api.post('/users', userData);
    return response.data;
  },

  get: async (userId) => {
    const response = await api.get(`/users/${userId}`);
    return response.data;
  },

  update: async (userId, userData) => {
    const response = await api.put(`/users/${userId}`, userData);
    return response.data;
  },
};

// ============== Goals API ==============

export const goalsAPI = {
  create: async (goalData) => {
    const response = await api.post('/goals', goalData);
    return response.data;
  },

  getAll: async (userId, activeOnly = false) => {
    const response = await api.get(`/goals/${userId}`, {
      params: { active_only: activeOnly },
    });
    return response.data;
  },

  update: async (goalId, goalData) => {
    const response = await api.put(`/goals/${goalId}`, goalData);
    return response.data;
  },
};

// ============== Fitness Data API ==============

export const fitnessAPI = {
  syncGarmin: async (userId, days = 30) => {
    const response = await api.post('/fitness/sync/garmin', {
      user_id: userId,
      days,
    });
    return response.data;
  },

  get: async (userId, startDate = null, endDate = null) => {
    const params = {};
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;

    const response = await api.get(`/fitness/${userId}`, { params });
    return response.data;
  },

  addManual: async (fitnessData) => {
    const response = await api.post('/fitness/manual', fitnessData);
    return response.data;
  },
};

// ============== Training Plans API ==============

export const plansAPI = {
  generate: async (userId, goalId, durationWeeks = 4) => {
    const response = await api.post('/plans/generate', {
      user_id: userId,
      goal_id: goalId,
      duration_weeks: durationWeeks,
    });
    return response.data;
  },

  get: async (planId) => {
    const response = await api.get(`/plans/${planId}`);
    return response.data;
  },

  getActive: async (userId) => {
    const response = await api.get(`/plans/active/${userId}`);
    return response.data;
  },

  adjust: async (planId, reason, specificRequest = null) => {
    const response = await api.put(`/plans/${planId}/adjust`, {
      reason,
      specific_request: specificRequest,
    });
    return response.data;
  },
};

// ============== Workouts API ==============

export const workoutsAPI = {
  getUpcoming: async (userId, days = 7) => {
    const response = await api.get(`/workouts/${userId}/upcoming`, {
      params: { days },
    });
    return response.data;
  },

  complete: async (workoutId, completionData) => {
    const response = await api.put(`/workouts/${workoutId}/complete`, completionData);
    return response.data;
  },

  addFeedback: async (workoutId, feedbackData) => {
    const response = await api.post(`/workouts/${workoutId}/feedback`, feedbackData);
    return response.data;
  },
};

// ============== Calendar API ==============

export const calendarAPI = {
  sync: async (userId, workoutIds = null) => {
    const response = await api.post('/calendar/sync', {
      user_id: userId,
      workout_ids: workoutIds,
    });
    return response.data;
  },

  getConflicts: async (userId, startDate, endDate) => {
    const response = await api.get('/calendar/conflicts', {
      params: {
        user_id: userId,
        start_date: startDate,
        end_date: endDate,
      },
    });
    return response.data;
  },
};

// ============== AI Coach API ==============

export const coachAPI = {
  chat: async (userId, message) => {
    const response = await api.post('/coach/chat', {
      user_id: userId,
      message,
    });
    return response.data;
  },

  analyze: async (userId, days = 7) => {
    const response = await api.post('/coach/analyze', {
      user_id: userId,
      days,
    });
    return response.data;
  },
};

// ============== Health Check ==============

export const healthCheck = async () => {
  try {
    const response = await api.get('/health');
    return response.data;
  } catch (error) {
    return { status: 'error', message: error.message };
  }
};

export default api;
