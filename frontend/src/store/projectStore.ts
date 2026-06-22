import { create } from 'zustand';
import { Project, Environment } from '../api/projects';

interface ProjectState {
  currentProject: Project | null;
  currentEnvironment: Environment | null;
  setCurrentProject: (project: Project | null) => void;
  setCurrentEnvironment: (env: Environment | null) => void;
}

export const useProjectStore = create<ProjectState>((set) => ({
  currentProject: null,
  currentEnvironment: null,
  setCurrentProject: (project) => set({ currentProject: project }),
  setCurrentEnvironment: (env) => set({ currentEnvironment: env }),
}));
