import React from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useProjectStore } from '../store/projectStore';
import { useAuthStore } from '../store/authStore';
import { flagsApi } from '../api/flags';
import { ToggleSwitch } from '../components/ui/ToggleSwitch';
import { ArrowLeft } from 'lucide-react';

export default function FlagDetail() {
  const { id } = useParams<{ id: string }>();
  const { currentProject, currentEnvironment } = useProjectStore();
  const { token } = useAuthStore();

  const { data: flag, isLoading: isLoadingFlag } = useQuery({
    queryKey: ['flag', currentProject?.id, id],
    queryFn: async () => {
      const flags = await flagsApi.getFlags(currentProject!.id, token!);
      return flags.find((f) => f.id === id);
    },
    enabled: !!currentProject && !!token && !!id,
  });

  const { data: config, isLoading: isLoadingConfig } = useQuery({
    queryKey: ['flagConfig', currentProject?.id, id, currentEnvironment?.id],
    queryFn: () => flagsApi.getFlagConfig(currentProject!.id, id!, currentEnvironment!.id, token!),
    enabled: !!currentProject && !!currentEnvironment && !!token && !!id,
  });

  if (isLoadingFlag || isLoadingConfig) {
    return <div className="p-6 text-gray-500">Loading flag details...</div>;
  }

  if (!flag) {
    return <div className="p-6 text-red-500">Flag not found.</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="flex items-center space-x-4">
        <Link to="/flags" className="text-gray-400 hover:text-gray-500 dark:hover:text-gray-300">
          <ArrowLeft className="h-6 w-6" />
        </Link>
        <div>
          <h1 className="text-2xl font-semibold text-gray-900 dark:text-white flex items-center space-x-3">
            <span>{flag.name}</span>
            <span className="text-sm font-normal text-gray-500 bg-gray-100 dark:bg-gray-800 px-2 py-1 rounded">
              {flag.key}
            </span>
          </h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            {flag.description || 'No description provided.'}
          </p>
        </div>
      </div>

      <div className="bg-white dark:bg-gray-800 shadow rounded-lg overflow-hidden border border-gray-200 dark:border-gray-700">
        <div className="p-6 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
           <div>
             <h3 className="text-lg font-medium text-gray-900 dark:text-white">
               Environment Configuration: {currentEnvironment?.name}
             </h3>
             <p className="text-sm text-gray-500 dark:text-gray-400">
               Configure targeting rules and rollout for this environment.
             </p>
           </div>
           <div className="flex items-center space-x-3">
             <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
               {config?.enabled ? 'Enabled' : 'Disabled'}
             </span>
             <ToggleSwitch 
               enabled={config?.enabled || false} 
               onChange={() => console.log('Toggle from detail view - implement mutation')}
               disabled={!config}
             />
           </div>
        </div>
        
        <div className="p-6 space-y-6">
           {/* Default Value */}
           <div>
             <h4 className="text-md font-medium text-gray-900 dark:text-white mb-2">Default Value</h4>
             <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-md border border-gray-200 dark:border-gray-700">
               <span className="font-mono text-sm dark:text-gray-300">
                 {JSON.stringify(config?.default_value)}
               </span>
             </div>
           </div>

           {/* Targeting Rules */}
           <div>
             <h4 className="text-md font-medium text-gray-900 dark:text-white mb-2">Targeting Rules</h4>
             {config?.targeting_rules && config.targeting_rules.length > 0 ? (
               <div className="space-y-3">
                 {config.targeting_rules.map((rule: { id: string; name: string; conditions: any[]; serve: { value: any } }, i: number) => (
                   <div key={rule.id || i} className="bg-gray-50 dark:bg-gray-900 p-4 rounded-md border border-gray-200 dark:border-gray-700">
                     <div className="font-medium text-sm text-gray-900 dark:text-white mb-2">{rule.name}</div>
                     <div className="text-sm text-gray-500">
                        {rule.conditions.length} condition(s) → Serve: <span className="font-mono">{JSON.stringify(rule.serve.value)}</span>
                     </div>
                   </div>
                 ))}
               </div>
             ) : (
               <div className="text-sm text-gray-500 italic">No targeting rules defined.</div>
             )}
             <button className="mt-3 text-sm text-teal-600 hover:text-teal-700 font-medium">
               + Add Rule
             </button>
           </div>
        </div>
      </div>
    </div>
  );
}
