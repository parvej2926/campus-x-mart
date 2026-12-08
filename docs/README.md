# Campus X Mart

A campus marketplace application built with React, FastAPI, and PostgreSQL.

## Features

- JWT-backed, revocable browser sessions using httpOnly cookies and CSRF protection
- Email and phone verification with expiring six-digit codes
- User profile photos
- Marketplace listings, filtering, pagination, and media uploads
- Orders, reviews, reactions, comments, and private messaging
- One-time WebSocket tickets, notifications, and admin moderation
- AI marketplace assistant (local Ollama, Gemini, or OpenAI configuration)
- Docker image and GitHub Actions checks

## Run locally

Run the commands below from the repository root unless a step changes directories.

The application runs on your computer: PostgreSQL on `localhost:5432`, the API on
`localhost:8000`, and the frontend on `localhost:5173`. No hosted database or deployment
service is required. Install and start PostgreSQL and make sure `pg_isready` reports it
is accepting connections. Node.js 20+ and Python 3.11+ are also required.

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
# Generate a local secret and set JWT_SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(32))"
# For local verification, set EXPOSE_DEV_OTP=true in .env.
```

Create and initialize a local PostgreSQL database once:

```bash
createdb campusxmart
psql -d campusxmart -f ../database/schema.sql
python -m migrate
```

If your local PostgreSQL role or port differs, update `DATABASE_URL` in `backend/.env`.
For an existing database, run only `python -m migrate`; `schema.sql` is for a fresh
database. The migration runner records checksums and rejects edits to applied migrations.

Start the API for this computer only:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Run frontend checks with `npm run lint`, `npm test`, `npm run test:e2e`, and
`npm run build`. The E2E tests use Playwright with mocked API responses and do not
require PostgreSQL.

### Open the app on a phone over local Wi-Fi

The Mac can serve the app to a phone without public hosting. Keep the phone and Mac
on the same Wi-Fi network. The simplest setup uses Vite's proxy, so leave
`VITE_API_URL` unset or empty:

```bash
cd frontend
npm run dev -- --host 0.0.0.0
```

Start the API on loopback; the Vite proxy can reach it while the phone connects
only to the Vite server:

```bash
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000
```

Find the Mac's Wi-Fi address with `ipconfig getifaddr en0`, then open
`http://YOUR_MAC_IP:5173` in the phone browser. PostgreSQL, the API, and the Vite
server must remain running on the Mac. With the proxy setup, browser requests use
the Vite origin and do not need a phone-origin entry in `CORS_ORIGINS`. If calling
the API directly instead, set `VITE_API_URL=http://YOUR_MAC_IP:8000` in
`frontend/.env.local`, run the API with `--host 0.0.0.0`, and add
`http://YOUR_MAC_IP:5173` to `CORS_ORIGINS`.

## Local application behavior

- Browser sign-in returns user data, not bearer tokens. The API sets a short-lived
  httpOnly access cookie and a rotating, httpOnly refresh cookie; unsafe cookie-auth
  requests require the readable CSRF cookie echoed in `X-CSRF-Token`.
- Non-browser clients can request a short-lived bearer token from `/api/auth/token`
  (or `/api/admin/token` for administrator sessions). These tokens are
  accepted by protected API routes and are not refreshable. Browser cookies work over
  local HTTP.
- During local development, leave `VITE_API_URL` empty: Vite proxies `/api`
  requests and WebSockets to the backend on port `8000`, so localhost and LAN
  access use the same frontend build. Set `VITE_API_URL` only when the API is
  hosted separately or in production behind a different origin.
- Uploaded files are stored under `backend/uploads/`. In development, phone
  verification sends a real SMS when `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and
  `TWILIO_FROM_PHONE` are configured in `backend/.env`; otherwise,
  `EXPOSE_DEV_OTP=true` shows a demo code locally. Set `EMAIL_PROVIDER=resend`,
  `RESEND_API_KEY`, and `RESEND_FROM_EMAIL` to deliver verification emails through
  Resend during development; without those settings, email verification uses the
  local demo flow.
- Configure production Cloudinary storage with `CLOUDINARY_CLOUD_NAME` and either
  signed API credentials or an unsigned upload preset. Development uploads remain
  local under `backend/uploads/`.
- The assistant defaults to local Ollama when no provider is configured; the
  example environment selects Gemini. Set `LLM_PROVIDER=gemini` and
  `GEMINI_API_KEY` in `backend/.env`. Create a key in
  [Google AI Studio](https://aistudio.google.com/apikey); free-tier model access
  and rate limits depend on Google's current account and service terms.
  The example uses `gemini-3.5-flash-lite`. Provider keys stay on the backend.
  Missing credentials or provider failures are reported as unavailable (HTTP 502);
  the assistant does not substitute canned FAQ replies. Check the backend's
  `assistant_provider_failure` log event for the provider error status.
- Product comments, reaction counts, and item rating summaries are pushed to other
  connected users over a one-time-ticket WebSocket while they browse Products.
  Uploaded audio (MP3, OGG, WAV, M4A, AAC, or WebM, up to 25 MB) is playable directly
  from a product card.
- Category suggestions use a small TensorFlow.js classifier trained locally in the
  browser, with whole-word keyword matching as a fallback. No listing text is sent
  to a model service for this prediction.
- Playwright E2E tests cover sign-in, product browsing, listing creation, and map
  location selection using mocked API responses. They run with `npm run test:e2e`;
  the current CI workflow does not run this suite.
- Public registration creates student accounts only. Provision administrators through
  a trusted operator workflow; never expose database credentials or promote accounts
  through a public endpoint.
- The Android wrapper is built with Capacitor. It is a local-network client, not a
  standalone offline app: PostgreSQL and FastAPI must remain running on the Mac.

## Feature notes

- On-device category prediction uses TensorFlow.js, an equivalent browser-side ML
  runtime rather than TensorFlow Lite. The classifier trains from bundled examples
  on the device and falls back to keyword matching if inference is unavailable.
- Production hosting configuration is not included. The app still needs a hosted
  PostgreSQL database, HTTPS, production CORS/cookie settings, external storage,
  and production email/SMS credentials.
- Crystal Reports is not installed or used by the app. Admins can download
  `/api/reports/crystal-data.xml` to use as an external data source when authoring a
  Crystal report. The existing PDF report is still generated with ReportLab; an
  actual `.rpt` report and SAP Crystal Reports SDK/runtime must be supplied
  separately.
- `npm test` covers frontend utilities and the API client. Playwright end-to-end
  flows are implemented separately and can be run with `npm run test:e2e`.

## Copyright

Copyright (c) 2026 Campus X Mart. All rights reserved for original project materials
owned by Campus X Mart. Third-party dependencies and materials remain subject to
their respective licenses. See [LICENSE](../LICENSE).
