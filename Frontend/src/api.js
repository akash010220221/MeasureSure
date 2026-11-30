import axios from "axios";

// Same-origin by default: the Vite dev server (and the production web server)
// forwards /api to Django. Set VITE_API_URL only if the API lives elsewhere on
// the same site.
const BASE_URL = import.meta.env.VITE_API_URL || "/api/";

// ── Tokens ──────────────────────────────────────────────────────────────────
// The refresh token is an httpOnly cookie set by the server - JavaScript can't
// read it, so XSS can't steal it. The short-lived access token lives only in
// memory; after a page reload it is re-issued from the cookie.
// `ms_session` in localStorage is just a "this browser has signed in" hint so
// anonymous visitors don't trigger a pointless refresh call. It holds no secret.
const SESSION_HINT = "ms_session";
let accessToken = null;

const safeStorage = (fn) => { try { return fn(); } catch { return null; } };

export const tokenStore = {
  get access() {
    return accessToken;
  },
  get hasSession() {
    return safeStorage(() => localStorage.getItem(SESSION_HINT)) === "1";
  },
  setAccess(token) {
    accessToken = token || null;
    if (token) safeStorage(() => localStorage.setItem(SESSION_HINT, "1"));
  },
  clear() {
    accessToken = null;
    safeStorage(() => localStorage.removeItem(SESSION_HINT));
  },
};

// Older builds kept both tokens in localStorage; remove them
safeStorage(() => { localStorage.removeItem("ms_access"); localStorage.removeItem("ms_refresh"); });

// Fired when the session can no longer be refreshed; AuthContext listens.
export const SESSION_EXPIRED_EVENT = "ms:session-expired";

const api = axios.create({ baseURL: BASE_URL, withCredentials: true });

// Attach the access token to every request
api.interceptors.request.use((config) => {
  const token = tokenStore.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Concurrent 401s share one refresh call so the cookie isn't rotated twice.
let refreshPromise = null;

/** New access token from the httpOnly refresh cookie (rotates the cookie). */
export function refreshAccessToken() {
  refreshPromise ??= axios
    // Plain axios (not `api`) so this call skips the interceptors
    .post(`${BASE_URL}auth/token/refresh/`, {}, { withCredentials: true })
    .then(({ data }) => {
      tokenStore.setAccess(data.access);
      return data.access;
    })
    .finally(() => { refreshPromise = null; });
  return refreshPromise;
}

const NO_RETRY = ["auth/login", "auth/register", "auth/otp", "auth/token/refresh", "auth/logout"];

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isAuthCall = NO_RETRY.some((p) => original?.url?.startsWith(p));

    if (error.response?.status !== 401 || original._retried || isAuthCall || !tokenStore.hasSession) {
      return Promise.reject(error);
    }

    original._retried = true;
    try {
      const access = await refreshAccessToken();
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
