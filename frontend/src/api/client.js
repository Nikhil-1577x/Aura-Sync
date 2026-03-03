import axios from 'axios';

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
});

export async function getResults() {
  const res = await http.get('/results');
  return res.data;
}

export async function getSummary() {
  const res = await http.get('/summary');
  return res.data;
}

export async function uploadProject(file) {
  const form = new FormData();
  form.append('file', file);
  const res = await http.post('/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return res.data;
}

export async function runWhatIf(params) {
  // params can be { duration_multiplier: 1.2 } or
  // { worker_reduction: 3, affected_phase: "All" } or
  // { equipment_available_multiplier: 0.5 } or
  // { duration_multiplier: 1.2, affected_tasks: "weather_sensitive_only" }
  const body = typeof params === 'number'
    ? { duration_multiplier: params }
    : params;
  const res = await http.post('/whatif', body);
  return res.data;
}

export async function runOptimize() {
  const res = await http.post('/optimize');
  return res.data;
}
