import client from './client';

export interface User {
  id: string;
  email: string;
  role: string;
  organisation_id: string;
}

export interface Token {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export const authApi = {
  login: async (data: URLSearchParams): Promise<Token> => {
    const response = await client.post('/auth/login', data, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
    return response.data;
  },

  register: async (data: Record<string, unknown>): Promise<User> => {
    const response = await client.post('/auth/register', data);
    return response.data;
  },

  logout: async (): Promise<void> => {
    await client.post('/auth/logout');
  },

  getMe: async (token: string): Promise<User> => {
    const response = await client.get('/auth/me', {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  },
};
