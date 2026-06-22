// src/api/client.ts
import axios from 'axios';

// Base URL for FastAPI backend. When using Docker Compose, the frontend service can reach the backend via the service name "backend".
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const client = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
});

export default client;
