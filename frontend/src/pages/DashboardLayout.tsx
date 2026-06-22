import React, { useEffect } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { useProjectStore } from '../store/projectStore';
import { useQuery } from '@tanstack/react-query';
import { projectsApi } from '../api/projects';
import { useWebSocket } from '../hooks/useWebSocket';
import { LayoutDashboard, Flag, BarChart2, Settings, LogOut } from 'lucide-react';

export default function DashboardLayout() {
  const { user, token, logout } = useAuthStore();
  const { currentProject, currentEnvironment, setCurrentProject, setCurrentEnvironment } = useProjectStore();
  const location = useLocation();

  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.getProjects(token!),
    enabled: !!token,
  });

  const { data: environments } = useQuery({
    queryKey: ['environments', currentProject?.id],
    queryFn: () => projectsApi.getEnvironments(currentProject!.id, token!),
    enabled: !!token && !!currentProject,
  });

  useEffect(() => {
    if (projects && projects.length > 0 && !currentProject) {
      setCurrentProject(projects[0]);
    }
  }, [projects, currentProject, setCurrentProject]);

  useEffect(() => {
    if (environments && environments.length > 0 && !currentEnvironment) {
      setCurrentEnvironment(environments[0]);
    }
  }, [environments, currentEnvironment, setCurrentEnvironment]);

  // Hook for websocket
  const { isConnected } = useWebSocket();

  const navigation = [
    { name: 'Flags', href: '/flags', icon: Flag },
    { name: 'Analytics', href: '/analytics', icon: BarChart2 },
    { name: 'Settings', href: '/settings', icon: Settings },
  ];

  return (
    <div className="flex h-screen bg-gray-100 dark:bg-gray-900">
      {/* Sidebar */}
      <div className="w-64 bg-white dark:bg-gray-800 border-r border-gray-200 dark:border-gray-700 flex flex-col">
        <div className="h-16 flex items-center px-6 border-b border-gray-200 dark:border-gray-700">
          <LayoutDashboard className="h-6 w-6 text-teal-600 mr-2" />
          <span className="text-xl font-bold text-gray-800 dark:text-white">FlagForge</span>
        </div>
        
        {/* Project Selector */}
        <div className="p-4 border-b border-gray-200 dark:border-gray-700">
          <label className="block text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">Project</label>
          <select
            className="block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-teal-500 focus:border-teal-500 sm:text-sm rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-white"
            value={currentProject?.id || ''}
            onChange={(e) => {
              const proj = projects?.find(p => p.id === e.target.value);
              setCurrentProject(proj || null);
              setCurrentEnvironment(null); // Reset env on project change
            }}
          >
            {projects?.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>

        <nav className="flex-1 px-4 py-4 space-y-1">
          {navigation.map((item) => {
            const isActive = location.pathname.startsWith(item.href) || (location.pathname === '/' && item.href === '/flags');
            return (
              <Link
                key={item.name}
                to={item.href}
                className={`${
                  isActive
                    ? 'bg-teal-50 text-teal-600 dark:bg-gray-700 dark:text-teal-400'
                    : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-700 dark:hover:text-white'
                } group flex items-center px-2 py-2 text-sm font-medium rounded-md`}
              >
                <item.icon
                  className={`${
                    isActive ? 'text-teal-600 dark:text-teal-400' : 'text-gray-400 group-hover:text-gray-500 dark:group-hover:text-gray-300'
                  } mr-3 flex-shrink-0 h-5 w-5`}
                />
                {item.name}
              </Link>
            );
          })}
        </nav>
        
        <div className="p-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
          <div className="flex items-center">
             <div className="text-sm font-medium text-gray-700 dark:text-gray-300 truncate w-32">
                {user?.email}
             </div>
          </div>
          <button onClick={logout} className="text-gray-400 hover:text-gray-500">
             <LogOut className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="h-16 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between px-6">
          <div className="flex items-center">
            <h2 className="text-xl font-semibold text-gray-800 dark:text-white capitalize">
              {location.pathname.replace('/', '') || 'Flags'}
            </h2>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
               <span className="text-sm text-gray-500 dark:text-gray-400">Environment:</span>
               <select
                  className="block w-40 pl-3 pr-10 py-1.5 text-sm border-gray-300 focus:outline-none focus:ring-teal-500 focus:border-teal-500 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-white"
                  value={currentEnvironment?.id || ''}
                  onChange={(e) => {
                    const env = environments?.find(env => env.id === e.target.value);
                    setCurrentEnvironment(env || null);
                  }}
                >
                  {environments?.map((env) => (
                    <option key={env.id} value={env.id}>{env.name}</option>
                  ))}
                </select>
            </div>
            
            {/* WS Status Indicator */}
            <div className={`h-2.5 w-2.5 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} title={isConnected ? 'Connected to real-time updates' : 'Disconnected'}></div>
          </div>
        </header>

        {/* Main section */}
        <main className="flex-1 overflow-y-auto p-6 bg-gray-50 dark:bg-gray-900">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
