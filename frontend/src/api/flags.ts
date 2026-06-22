import client from './client';

export interface Flag {
  id: string;
  project_id: string;
  key: string;
  name: string;
  description: string;
  flag_type: string;
  created_at: string;
}

export interface FlagConfiguration {
  id: string;
  flag_id: string;
  environment_id: string;
  enabled: boolean;
  default_value: any;
  targeting_rules: any[];
  percentage_rollout: number | null;
}

export const flagsApi = {
  getFlags: async (projectId: string, token: string): Promise<Flag[]> => {
    const response = await client.get(`/projects/${projectId}/flags`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  createFlag: async (projectId: string, data: Record<string, unknown>, token: string): Promise<Flag> => {
    const response = await client.post(`/projects/${projectId}/flags`, data, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  getFlagConfig: async (projectId: string, flagId: string, envId: string, token: string): Promise<FlagConfiguration> => {
    const response = await client.get(`/projects/${projectId}/flags/${flagId}/environments/${envId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  updateFlagConfig: async (projectId: string, flagId: string, envId: string, data: Record<string, unknown>, token: string): Promise<FlagConfiguration> => {
    const response = await client.put(`/projects/${projectId}/flags/${flagId}/environments/${envId}`, data, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },

  toggleFlag: async (projectId: string, flagId: string, envId: string, token: string): Promise<FlagConfiguration> => {
    const response = await client.post(`/projects/${projectId}/flags/${flagId}/environments/${envId}/toggle`, {}, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data;
  },
};
