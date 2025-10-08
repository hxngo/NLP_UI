import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 요청 인터셉터
api.interceptors.request.use(
  (config) => {
    console.log(`API 요청: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 응답 인터셉터
api.interceptors.response.use(
  (response) => {
    console.log(`API 응답: ${response.status} ${response.config.url}`);
    return response;
  },
  (error) => {
    console.error(`API 오류: ${error.response?.status} ${error.config?.url}`, error.response?.data);
    return Promise.reject(error);
  }
);

const apiService = {
  // 파일 업로드
  uploadFile: async (formData) => {
    return await api.post('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 작업 상태 조회
  getTaskStatus: async (taskId) => {
    return await api.get(`/api/status/${taskId}`);
  },

  // 처리 결과 조회
  getTaskResult: async (taskId) => {
    return await api.get(`/api/result/${taskId}`);
  },

  // 결과 다운로드
  downloadResult: async (taskId) => {
    return await api.get(`/api/download/${taskId}`, {
      responseType: 'blob',
    });
  },

  // 사용 가능한 모델 목록
  getAvailableModels: async () => {
    return await api.get('/api/models');
  },

  // 작업 삭제
  deleteTask: async (taskId) => {
    return await api.delete(`/api/task/${taskId}`);
  },

  // 헬스 체크
  healthCheck: async () => {
    return await api.get('/health');
  },
};

export default apiService;