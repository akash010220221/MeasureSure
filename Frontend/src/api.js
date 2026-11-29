import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/";

const ACCESS_KEY = "ms_access";
const REFRESH_KEY = "ms_refresh";

// ── Token storage ─────────────────────────────────────────────────────────
// localStorage keeps the session across reloads. Trade-off: any XSS on the
// site could read it — keep dependencies trusted and never render raw HTML.
export const tokenStore = {
  get access() {
    return localStorage.getItem(ACCESS_KEY);
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY);
  },
  set({ access, refresh }) {
    if (access) localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

// Fired when the session can no longer be refreshed; AuthContext listens.
export const SESSION_EXPIRED_EVENT = "ms:session-expired";

const api = axios.create({ baseURL: BASE_URL });

// Attach the access token to every request
api.interceptors.request.use((config) => {
  const token = tokenStore.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// On 401, refresh the access token once and retry. Concurrent 401s share
// a single refresh call so we don't rotate (and blacklist) the token twice.
let refreshPromise = null;

async function refreshAccessToken() {
  const refresh = tokenStore.refresh;
  if (!refresh) throw new Error("No refresh token");
  // Plain axios (not `api`) so this call skips the interceptors
  const { data } = await axios.post(`${BASE_URL}auth/token/refresh/`, { refresh });
  tokenStore.set(data); // ROTATE_REFRESH_TOKENS → data also has a new refresh
  return data.access;
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isAuthCall = original?.url?.startsWith("auth/login") ||
                       original?.url?.startsWith("auth/register");

    if (error.response?.status !== 401 || original._retried || isAuthCall || !tokenStore.refresh) {
      return Promise.reject(error);
    }

    original._retried = true;
    try {
      refreshPromise ??= refreshAccessToken().finally(() => { refreshPromise = null; });
      const access = await refreshPromise;
      original.headers.Authorization = `Bearer ${access}`;
      return api(original);
    } catch (refreshError) {
      tokenStore.clear();
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
      return Promise.reject(refreshError);
    }
  }
);

/**
 * Turn a DRF error response into a readable message plus per-field errors.
 * DRF returns { field: ["msg"] } or { detail: "msg" } or { non_field_errors: [...] }.
 */
export function parseApiError(err, fallback = "Something went wrong. Please try again.") {
  if (!err.response) {
    return { message: "Cannot reach the server. Is the Django backend running?", fields: {} };
  }
  const data = err.response.data;
  if (!data || typeof data !== "object") return { message: fallback, fields: {} };

  const fields = {};
  const asText = (v) => (Array.isArray(v) ? v.join(" ") : v ? String(v) : "");
  let message = asText(data.detail) || asText(data.error);
  for (const [key, value] of Object.entries(data)) {
    if (key === "detail" || key === "error") continue;
    const text = asText(value);
    if (key === "non_field_errors") message ||= text;
    else fields[key] = text;
  }
  if (!message && Object.keys(fields).length) message = "Please correct the highlighted fields.";
  return { message: message || fallback, fields };
}

export default api;

/**
 * Download a certificate PDF. The endpoint needs the JWT, so a plain <a href>
 * won't work: fetch it as a blob through `api` and save it via a temporary link.
 */
export async function downloadFile(path, filename) {
  const { data } = await api.get(path, { responseType: "blob" });
  const url = URL.createObjectURL(data);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadCertificatePdf(certificateId, certificateNumber) {
  return downloadFile(`certificates/${certificateId}/pdf/`, `${certificateNumber || "certificate"}.pdf`);
}
