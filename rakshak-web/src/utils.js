export const API_BASE = 'http://localhost:8000';

export async function apiFetch(path, body = null) {
  const opts = body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : { method: 'GET' };
  const res = await fetch(API_BASE + path, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(err.detail || 'Error ' + res.status);
  }
  return res.json();
}

export function getMyLocation() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) { reject(new Error('Geolocation not supported')); return; }
    navigator.geolocation.getCurrentPosition(
      p => resolve({ lat: p.coords.latitude, lon: p.coords.longitude }),
      () => resolve({ lat: 12.9716, lon: 77.5946 }) 
    );
  });
}

export function riskColor(level) {
  return { low: 'text-low', medium: 'text-medium', high: 'text-high', critical: 'text-critical' }[level] || 'text-muted';
}
export function riskBgColor(level) {
  return { low: 'bg-low', medium: 'bg-medium', high: 'bg-high', critical: 'bg-critical' }[level] || 'bg-muted';
}
export function tagClass(level) {
  return { low: 'bg-low/15 text-low', medium: 'bg-medium/15 text-medium', high: 'bg-high/15 text-high', critical: 'bg-critical/15 text-critical' }[level] || 'bg-muted/15 text-muted';
}

export function fmtDistance(m) {
  return m >= 1000 ? (m/1000).toFixed(1) + ' km' : Math.round(m) + ' m';
}
export function fmtTime(s) {
  if (s >= 3600) return (s/3600).toFixed(1) + ' hr';
  if (s >= 60)   return Math.round(s/60) + ' min';
  return Math.round(s) + ' sec';
}
