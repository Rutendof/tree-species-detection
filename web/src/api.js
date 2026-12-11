const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function parse(res) {
  let body = {};
  try { body = await res.json(); } catch { /* non-JSON error body */ }
  if (!res.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map((d) => d.msg).join("; ")
      : body.detail;
    const err = new Error(body.error || detail || `Request failed (${res.status})`);
    err.code = body.error || null;
    throw err;
  }
  return body;
}

export const getOutlook = (lon, lat) =>
  fetch(`${BASE}/outlook?lon=${lon}&lat=${lat}`).then(parse);

export const identifyPhoto = (file) => {
  const form = new FormData();
  form.append("image", file);
  return fetch(`${BASE}/identify`, { method: "POST", body: form }).then(parse);
};

export const getRange = (species) =>
  fetch(`${BASE}/range?species=${encodeURIComponent(species)}&step=0.5`).then(parse);
