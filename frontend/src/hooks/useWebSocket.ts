import { useEffect, useRef, useState } from 'react';
import { useProjectStore } from '../store/projectStore';
import { useQueryClient } from '@tanstack/react-query';

export function useWebSocket() {
  const { currentEnvironment } = useProjectStore();
  const queryClient = useQueryClient();
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!currentEnvironment) return;

    let reconnectTimer: NodeJS.Timeout;
    let reconnectAttempts = 0;
    const MAX_RECONNECT_DELAY = 10000;

    const connect = () => {
      // Build WebSocket URL
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      // In development with proxy or local backend, use the appropriate host
      const host = process.env.REACT_APP_WS_URL || `${protocol}//localhost:8000/api/v1`;
      
      const ws = new WebSocket(`${host}/ws/flags/${currentEnvironment.id}?sdk_key=${currentEnvironment.sdk_key}`);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        reconnectAttempts = 0;
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'ping') return;

          if (data.event === 'flag_updated') {
            console.log('Flag updated received:', data.flag_key);
            // Invalidate flags query to trigger refetch
            queryClient.invalidateQueries({ queryKey: ['flags', currentEnvironment.project_id] });
            // You could also show a toast here
          }
        } catch (e) {
          console.error('Error parsing WS message', e);
        }
      };

      ws.onclose = () => {
        setIsConnected(false);
        console.log('WebSocket disconnected');
        
        // Exponential backoff reconnect
        const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), MAX_RECONNECT_DELAY);
        reconnectAttempts++;
        reconnectTimer = setTimeout(connect, delay);
      };

      ws.onerror = (error) => {
        console.error('WebSocket error', error);
      };
    };

    connect();

    return () => {
      clearTimeout(reconnectTimer);
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [currentEnvironment, queryClient]);

  return { isConnected };
}
