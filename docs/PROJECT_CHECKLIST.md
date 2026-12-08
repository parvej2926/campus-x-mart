# Campus X Mart - Project Status

This checklist records implemented behavior separately from operations that still
require an operator or additional work.

## Implemented

- [x] FastAPI API, React/Vite frontend, PostgreSQL schema, and PostgreSQL-backed tests.
- [x] Registration, login, verification, admin access controls, and role-gated moderation.
- [x] Cookie browser sessions: httpOnly access and refresh tokens, refresh rotation,
  server-side revocation, CSRF checks, and bearer authentication for API clients.
- [x] Marketplace listings, media upload, server-side filtering/sorting/pagination,
  reactions, comments, messaging, reviews, orders, reports, and notifications.
- [x] Order state protections and one active confirmed/completed order per item.
- [x] Idempotent database migration runner with checksums and applied-version tracking.
- [x] Unique item-media order index and row-level locking for concurrent additions.
- [x] Thread-safe PostgreSQL connection pool, request IDs, and structured request logs.
- [x] Non-root Docker runtime, `/healthz` liveness check, and frontend Node test script.
- [x] Playwright E2E flows for sign-in, browsing, listing creation, and map location
  selection using mocked API responses.
- [x] CI runs focused Ruff checks, backend tests, frontend lint, Node tests, and build;
  the Playwright E2E suite is not currently included.
- [x] Local phone-browser access over Wi-Fi through the Vite proxy or direct API URL.
- [x] Capacitor Android wrapper can be rebuilt as a debug APK for the local backend.

## Operator actions

- [ ] Rotate the database credential exposed in repository history and update deployment
  configuration; removing a credential from source does not revoke it.
- [ ] Ensure any local JWT secret that may have been shared is replaced privately.
- [ ] Verify production `CORS_ORIGINS`, HTTPS cookie settings, Cloudinary, and email/SMS
  provider credentials in the deployment environment.
- [ ] Provision administrators only through a trusted operator-controlled process.

## Remaining engineering work

- [ ] Split `backend/main.py` into routers, services, schemas, and database modules.
- [ ] Move all blocking database/provider work out of async request handlers.
- [ ] Add the existing Playwright E2E suite to CI; it currently runs locally with
  mocked API responses and does not require PostgreSQL.
- [ ] Audit every form and interactive view for keyboard access, focus behavior, and
  accessible error announcements.
- [ ] Add broader PostgreSQL migration tests for every historical schema version.
- [ ] Review remaining entity-existence and conflict paths for intentional 404/409
  responses rather than database errors.

## Not implemented or not production-ready

- [ ] TensorFlow Lite on-device prediction; the listing form currently uses a
  TensorFlow.js browser model with a keyword fallback in
  `frontend/src/categorySuggestion.js`. The separate Python utility in
  `ml/category_predictor.py` is keyword-only.
- [ ] Public production deployment; local phone access is not hosting.
- [ ] Production HTTPS, hosted PostgreSQL, durable media storage, and production
  email/SMS provider configuration.

## Validation

Run the checks from the repository root:

```bash
cd backend && ruff check --select F,E9 . && pytest -q
cd ../frontend && npm ci && npm run lint && npm test && npm run test:e2e && npm run build
```
