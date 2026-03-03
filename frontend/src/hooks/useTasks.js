import { useCallback, useEffect, useRef, useState } from 'react';
import { io } from 'socket.io-client';
import { getResults, getSummary, runWhatIf, uploadProject, runOptimize } from '../api/client';

export function useTasks() {
  const [tasks, setTasks] = useState([]);
  const [summary, setSummary] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const socketRef = useRef(null);

  const fetchSummary = useCallback(async () => {
    try {
      const data = await getSummary();
      if (data?.status !== 'no_data') {
        setSummary(data);
      }
    } catch (e) {
      // summary fetch is non-critical
    }
  }, []);

  const refresh = useCallback(async () => {
    setError(null);
    try {
      const data = await getResults();
      setTasks(Array.isArray(data?.tasks) ? data.tasks : []);
      await fetchSummary();
    } catch (e) {
      setError(e?.message ?? 'Failed to load results');
    }
  }, [fetchSummary]);

  const upload = useCallback(
    async (file) => {
      setError(null);
      const data = await uploadProject(file);
      setTasks(Array.isArray(data?.tasks) ? data.tasks : []);
      await fetchSummary();
      return data;
    },
    [fetchSummary]
  );

  const whatIf = useCallback(async (params) => {
    setError(null);
    const data = await runWhatIf(params);
    setTasks(Array.isArray(data?.tasks) ? data.tasks : []);
    await fetchSummary();
    return data;
  }, [fetchSummary]);

  const optimize = useCallback(async () => {
    setError(null);
    try {
      const data = await runOptimize();
      setTasks(Array.isArray(data?.tasks) ? data.tasks : []);
      await fetchSummary();
      return data;
    } catch (e) {
      setError(e?.message ?? 'Optimization failed');
      throw e;
    }
  }, [fetchSummary]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await refresh();
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [refresh]);

  useEffect(() => {
    const socket = io({
      path: '/socket.io',
    });
    socketRef.current = socket;

    socket.on('connect', () => { });

    socket.on('tasks_update', (payload) => {
      const next = payload?.tasks;
      if (Array.isArray(next)) setTasks(next);
      fetchSummary();
    });

    socket.on('optimization_complete', (payload) => {
      const next = payload?.tasks;
      if (Array.isArray(next)) setTasks(next);
      fetchSummary();
    });

    socket.on('disconnect', () => { });

    return () => {
      socket.disconnect();
      socketRef.current = null;
    };
  }, [fetchSummary]);

  return { tasks, setTasks, summary, isLoading, error, refresh, upload, whatIf, optimize, fetchSummary };
}
