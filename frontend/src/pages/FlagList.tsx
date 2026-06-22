import React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useProjectStore } from '../store/projectStore';
import { useAuthStore } from '../store/authStore';
import { flagsApi, Flag } from '../api/flags';
import { ToggleSwitch } from '../components/ui/ToggleSwitch';
import { Badge } from '../components/ui/Badge';
import { Plus } from 'lucide-react';

function FlagRow({ flag }: { flag: Flag }) {
  const { currentProject, currentEnvironment } = useProjectStore();
  const { token } = useAuthStore();
  const queryClient = useQueryClient();

  const { data: config } = useQuery({
    queryKey: ['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id],
    queryFn: () => flagsApi.getFlagConfig(currentProject!.id, flag.id, currentEnvironment!.id, token!),
    enabled: !!currentProject && !!currentEnvironment && !!token,
  });

  const toggleMutation = useMutation({
    mutationFn: () => flagsApi.toggleFlag(currentProject!.id, flag.id, currentEnvironment!.id, token!),
    onMutate: async () => {
      // Optimistic update
      await queryClient.cancelQueries({ queryKey: ['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id] });
      const previousConfig = queryClient.getQueryData(['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id]);
      
      queryClient.setQueryData(['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id], (old: unknown) => {
        if (!old) return old;
        return { ...(old as Record<string, unknown>), enabled: !(old as Record<string, unknown>).enabled };
      });

      return { previousConfig };
    },
    onError: (err, newTodo, context) => {
      queryClient.setQueryData(['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id], context?.previousConfig);
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['flagConfig', currentProject?.id, flag.id, currentEnvironment?.id] });
    },
  });

  return (
    <tr className="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
      <td className="px-6 py-4 whitespace-nowrap">
        <div className="flex items-center">
          <div>
            <div className="text-sm font-medium text-gray-900 dark:text-white">
              <Link to={`/flags/${flag.id}`} className="hover:text-teal-600 dark:hover:text-teal-400">
                {flag.name}
              </Link>
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400">{flag.key}</div>
          </div>
        </div>
      </td>
      <td className="px-6 py-4 whitespace-nowrap">
        <Badge color="gray">{flag.flag_type}</Badge>
      </td>
      <td className="px-6 py-4 whitespace-nowrap">
        {config ? (
          <Badge color={config.enabled ? 'green' : 'gray'}>
            {config.enabled ? 'Enabled' : 'Disabled'}
          </Badge>
        ) : (
          <span className="text-sm text-gray-500">Loading...</span>
        )}
      </td>
      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
        {new Date(flag.created_at).toLocaleDateString()}
      </td>
      <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
        <div className="flex items-center justify-end space-x-4">
          <ToggleSwitch 
            enabled={config?.enabled || false} 
            onChange={() => toggleMutation.mutate()} 
            disabled={!config || toggleMutation.isPending}
          />
          <Link to={`/flags/${flag.id}`} className="text-teal-600 hover:text-teal-900 dark:text-teal-400 dark:hover:text-teal-300">
            Edit
          </Link>
        </div>
      </td>
    </tr>
  );
}

export default function FlagList() {
  const { currentProject, currentEnvironment } = useProjectStore();
  const { token } = useAuthStore();

  const { data: flags, isLoading } = useQuery({
    queryKey: ['flags', currentProject?.id],
    queryFn: () => flagsApi.getFlags(currentProject!.id, token!),
    enabled: !!currentProject && !!token,
  });

  if (!currentProject || !currentEnvironment) {
    return (
      <div className="flex flex-col items-center justify-center h-64">
        <p className="text-gray-500 dark:text-gray-400">Please select a project and environment to view flags.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900 dark:text-white">Feature Flags</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Manage your feature flags for the {currentEnvironment.name} environment.
          </p>
        </div>
        <button
          className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-teal-600 hover:bg-teal-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-teal-500"
        >
          <Plus className="-ml-1 mr-2 h-5 w-5" aria-hidden="true" />
          New Flag
        </button>
      </div>

      <div className="bg-white dark:bg-gray-800 shadow rounded-lg overflow-hidden border border-gray-200 dark:border-gray-700">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
            <thead className="bg-gray-50 dark:bg-gray-800/50">
              <tr>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Flag
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Type
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Status
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Created
                </th>
                <th scope="col" className="relative px-6 py-3">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody className="bg-white dark:bg-gray-800 divide-y divide-gray-200 dark:divide-gray-700">
              {isLoading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-4 text-center text-sm text-gray-500">
                    Loading flags...
                  </td>
                </tr>
              ) : flags?.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-10 text-center">
                    <div className="text-gray-500 dark:text-gray-400 mb-2">No flags found in this project.</div>
                  </td>
                </tr>
              ) : (
                flags?.map((flag) => (
                  <FlagRow key={flag.id} flag={flag} />
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
