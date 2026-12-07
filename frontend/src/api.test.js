import test from "node:test";
import assert from "node:assert/strict";
import { API, api } from "./api.js";

test("API requests default to the local backend", () => {
  assert.equal(API, "http://localhost:8000");
});

test("asset URLs move localhost backend assets to the configured backend", async () => {
  const { assetUrl } = await import("./api.js");
  assert.equal(assetUrl("http://localhost:8000/uploads/photo.jpg"), "http://localhost:8000/uploads/photo.jpg");
  assert.equal(assetUrl("/uploads/photo.jpg"), "http://localhost:8000/uploads/photo.jpg");
});

test("API requests use cookie credentials, attach CSRF tokens, and never send bearer tokens", async (t) => {
  const originalFetch = globalThis.fetch;
  const originalDocument = globalThis.document;
  t.after(() => {
    globalThis.fetch = originalFetch;
    if (originalDocument === undefined) delete globalThis.document;
    else globalThis.document = originalDocument;
  });

  globalThis.document = { cookie: "campus_x_mart_csrf=csrf-value" };
  let captured;
  globalThis.fetch = async (url, options) => {
    captured = { url, options };
    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  };

  assert.deepEqual(await api("/api/example", "POST", { value: 1 }), { ok: true });
  assert.equal(captured.options.credentials, "include");
  assert.equal(captured.options.headers.get("X-CSRF-Token"), "csrf-value");
  assert.equal(captured.options.headers.has("Authorization"), false);
  assert.equal(captured.options.body, JSON.stringify({ value: 1 }));
});

test("API errors from non-JSON server responses are clear and stable", async (t) => {
  const originalFetch = globalThis.fetch;
  t.after(() => {
    globalThis.fetch = originalFetch;
  });

  globalThis.fetch = async () => new Response("Internal Server Error", {
    status: 500,
    headers: { "content-type": "text/plain; charset=utf-8" },
  });

  await assert.rejects(
    api("/api/auth/register", "POST", { username: "testuser" }),
    { message: "Server error (500). Please try again later." },
  );
});

test("API requests refresh an expired cookie session once and retry", async (t) => {
  const originalFetch = globalThis.fetch;
  const originalDocument = globalThis.document;
  t.after(() => {
    globalThis.fetch = originalFetch;
    if (originalDocument === undefined) delete globalThis.document;
    else globalThis.document = originalDocument;
  });

  globalThis.document = { cookie: "campus_x_mart_csrf=csrf-value" };
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push({ url, options });
    if (calls.length === 1) return new Response("{}", { status: 401 });
    if (url.endsWith("/api/auth/refresh")) return new Response("{}", { status: 200 });
    return new Response(JSON.stringify({ items: [] }), { status: 200 });
  };

  assert.deepEqual(await api("/api/items"), { items: [] });
  assert.equal(calls.length, 3);
  assert.ok(calls[1].url.endsWith("/api/auth/refresh"));
  assert.equal(calls[1].options.headers.get("X-CSRF-Token"), "csrf-value");
  assert.ok(calls[2].url.endsWith("/api/items"));
});

test("native API requests use the stored bearer token without cookies", async (t) => {
  const originalFetch = globalThis.fetch;
  const originalWindow = globalThis.window;
  const storage = new Map([["campus_x_mart_access_token", "native-token"]]);
  let captured;
  t.after(() => {
    globalThis.fetch = originalFetch;
    if (originalWindow === undefined) delete globalThis.window;
    else globalThis.window = originalWindow;
  });

  globalThis.window = {
    Capacitor: { isNativePlatform: () => true },
    localStorage: {
      getItem: (key) => storage.get(key) || null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key),
    },
    dispatchEvent: () => true,
  };
  globalThis.fetch = async (url, options) => {
    captured = { url, options };
    return new Response(JSON.stringify({ user: {} }), { status: 200 });
  };

  const { apiFetch } = await import("./api.js");
  await apiFetch("/api/auth/me");
  assert.equal(captured.options.headers.get("Authorization"), "Bearer native-token");
  assert.equal(captured.options.credentials, "omit");
});

test("native API requests clear an expired bearer token", async (t) => {
  const originalFetch = globalThis.fetch;
  const originalWindow = globalThis.window;
  const storage = new Map([["campus_x_mart_access_token", "expired-token"]]);
  const events = [];
  t.after(() => {
    globalThis.fetch = originalFetch;
    if (originalWindow === undefined) delete globalThis.window;
    else globalThis.window = originalWindow;
  });

  globalThis.window = {
    Capacitor: { isNativePlatform: () => true },
    localStorage: {
      getItem: (key) => storage.get(key) || null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key),
    },
    dispatchEvent: (event) => events.push(event.type),
  };
  globalThis.fetch = async () => new Response("{}", { status: 401 });

  const { apiFetch } = await import("./api.js");
  await apiFetch("/api/auth/me");
  assert.equal(storage.has("campus_x_mart_access_token"), false);
  assert.deepEqual(events, ["campus-auth-expired"]);
});

test("unauthenticated native API requests do not attempt cookie refresh", async (t) => {
  const originalFetch = globalThis.fetch;
  const originalWindow = globalThis.window;
  const calls = [];
  t.after(() => {
    globalThis.fetch = originalFetch;
    if (originalWindow === undefined) delete globalThis.window;
    else globalThis.window = originalWindow;
  });

  globalThis.window = {
    Capacitor: { isNativePlatform: () => true },
    localStorage: {
      getItem: () => null,
      setItem: () => {},
      removeItem: () => {},
    },
    dispatchEvent: () => true,
  };
  globalThis.fetch = async (url) => {
    calls.push(url);
    return new Response("{}", { status: 401 });
  };

  const { apiFetch } = await import("./api.js");
  const response = await apiFetch("/api/auth/me");
  assert.equal(response.status, 401);
  assert.equal(calls.length, 1);
  assert.ok(calls[0].endsWith("/api/auth/me"));
});
