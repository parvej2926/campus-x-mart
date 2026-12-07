const configuredApi = import.meta.env?.VITE_API_URL;
export const API = (configuredApi || (typeof window === "undefined" ? "http://localhost:8000" : "")).replace(/\/+$/, "");
const nativeTokenKey = "campus_x_mart_access_token";

export function isNativeApp() {
  return typeof window !== "undefined" && window.Capacitor?.isNativePlatform?.() === true;
}

export function setNativeAuthToken(token) {
  if (typeof window !== "undefined") window.localStorage.setItem(nativeTokenKey, token);
}

export function clearNativeAuthToken() {
  if (typeof window !== "undefined") window.localStorage.removeItem(nativeTokenKey);
}

function nativeAuthToken() {
  return isNativeApp() ? window.localStorage.getItem(nativeTokenKey) : null;
}

export function assetUrl(value) {
  if (!value) return value;
  try {
    const pageOrigin = typeof window === "undefined" ? "http://localhost:8000" : window.location.origin;
    const url = new URL(value, API || pageOrigin);
    const isLocalBackend = url.hostname === "localhost" || url.hostname === "127.0.0.1";
    if (!isLocalBackend) return url.toString();
    const target = API ? new URL(API) : new URL(pageOrigin);
    url.protocol = target.protocol;
    url.host = target.host;
    return url.toString();
  } catch {
    return value;
  }
}

const unsafeMethods = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const authEndpoints = new Set([
  "/api/auth/login",
  "/api/auth/register",
  "/api/admin/login",
  "/api/auth/token",
  "/api/admin/token",
  "/api/auth/refresh",
  "/api/auth/logout",
]);
let refreshInFlight;

function csrfToken() {
  if (typeof document === "undefined") return "";
  const match = document.cookie.match(/(?:^|;\s*)campus_x_mart_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

function addCsrfHeader(headers, method) {
  if (unsafeMethods.has(method)) {
    const token = csrfToken();
    if (token) headers.set("X-CSRF-Token", token);
  }
}

async function refreshSession() {
  const headers = new Headers();
  addCsrfHeader(headers, "POST");
  const response = await fetch(`${API}/api/auth/refresh`, {
    method: "POST",
    credentials: "include",
    headers,
  });
  return response.ok;
}

export async function apiFetch(path, init = {}, retry = true) {
  const method = (init.method || "GET").toUpperCase();
  const headers = new Headers(init.headers || {});
  const native = isNativeApp();
  const token = nativeAuthToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  addCsrfHeader(headers, method);
  const response = await fetch(`${API}${path}`, {
    ...init,
    method,
    headers,
    credentials: native ? "omit" : "include",
  });

  if (native && response.status === 401) {
    if (token) {
      clearNativeAuthToken();
      window.dispatchEvent(new Event("campus-auth-expired"));
    }
    return response;
  }

  if (response.status !== 401 || !retry || authEndpoints.has(path)) return response;

  refreshInFlight ||= refreshSession().finally(() => {
    refreshInFlight = undefined;
  });
  if (!(await refreshInFlight)) return response;
  return apiFetch(path, init, false);
}

export async function api(path, method = "GET", body) {
  const headers = new Headers();
  if (body !== undefined) headers.set("Content-Type", "application/json");
  const response = await apiFetch(path, {
    method,
    headers,
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });
  if (response.status === 204) return {};

  let payload;
  try {
    payload = await response.json();
  } catch {
    if (!response.ok) {
      throw new Error(`Server error (${response.status}). Please try again later.`);
    }
    throw new Error("The server returned an unexpected response.");
  }

  if (!response.ok) throw new Error(payload.detail || "The request could not be completed.");
  return payload;
}
