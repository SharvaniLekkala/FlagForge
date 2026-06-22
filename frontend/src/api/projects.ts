import client from './client';

export interface Project {
  id: string;
  name: string;
  key: string;
  organisation_id: string;
}

export interface Environment {
  id: string;
  name: string;
  project_id: string;
  sdk_key: string;
}

export const projectsApi = {
  getProjects: async (token: string): Promise<Project[]> => {
    const response = await client.get('/projects/', {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  createProject: async (data: Record<string, unknown>, token: string): Promise<Project> => {
    const response = await client.post('/projects/', data, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  getEnvironments: async (projectId: string, token: string): Promise<Environment[]> => {
    const response = await client.get(`/projects/${projectId}/environments`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  createEnvironment: async (projectId: string, data: Record<string, unknown>, token: string): Promise<Environment> => {
    const response = await client.post(`/projects/${projectId}/environments`, data, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },
};
