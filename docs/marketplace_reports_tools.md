# Campus X Mart - Tools and Technologies

This document summarizes the main technologies and development tools used by the
Campus X Mart project, and explains what each one is used for. The project is a
web marketplace with an Android wrapper.

## Application technologies

| Tool or technology | How it is used |
| --- | --- |
| React | Builds the interactive user interface, including marketplace pages and reusable UI components. |
| JavaScript | Implements the frontend behavior, API client, and browser-side utilities. |
| Python | Implements the backend application, database access, reporting, and server-side features. |
| FastAPI | Exposes the backend as HTTP APIs and WebSocket endpoints. |
| PostgreSQL | Stores users, listings, orders, reviews, messages, and other marketplace data. |
| SQL | Defines the PostgreSQL schema and queries data for application features and reports. |
| Capacitor | Packages the web frontend as a native Android application wrapper. |
| Android / Gradle | Builds the native Android wrapper and connects it to the frontend assets. |

## Frontend and Android development tools

### Node.js and npm

Node.js provides the JavaScript runtime used by the frontend development tools.
npm installs the frontend packages and runs project scripts such as development,
linting, tests, and production builds.

### Vite

Vite runs the local frontend development server and builds the React application
for deployment. It also provides the frontend's configured development workflow.

### Android Studio

The repository includes an Android Gradle project under `frontend/android`, which
is generated/configured for the Capacitor app. Android Studio can be used to open
that project, manage Android SDK and emulator settings, run the app on an emulator
or device, and build Android packages. The browser-based application can be
developed without Android Studio.

### Tailwind CSS, Framer Motion, and Leaflet

- Tailwind CSS provides utility-based styling for the interface.
- Framer Motion provides frontend animation capabilities.
- Leaflet supports interactive maps, including location-related UI.

### TensorFlow.js

TensorFlow.js runs the category-suggestion model in the browser. The project uses
it for local category prediction rather than requiring a separate model service
for that feature.

## Backend and database tools

### Uvicorn

Uvicorn runs the FastAPI application as the local or deployed ASGI server.

### psycopg2

The backend uses psycopg2 to connect to PostgreSQL and execute database queries.

### `psql`

`psql` is PostgreSQL's command-line client. It can initialize a database from the
schema and run SQL files, including the marketplace report queries.

Example:

```bash
psql "$DATABASE_URL" -f reports/marketplace_reports.sql
```

### SQL reporting queries

The file `reports/marketplace_reports.sql` uses PostgreSQL queries to produce:

- Listing counts by category
- A summary of recently completed sales
- Average item ratings and review counts
- Listing counts for each seller

The queries use `SELECT`, `JOIN`, `LEFT JOIN`, `COUNT()`, `AVG()`, `ROUND()`,
`GROUP BY`, and `ORDER BY` to retrieve and summarize marketplace data.

### Supporting backend packages

- Pydantic Settings loads and validates application configuration.
- PyJWT handles JSON Web Token operations.
- Graphene provides GraphQL support.
- ReportLab generates PDF reports.
- SlowAPI provides API rate limiting.
- Cloudinary supports cloud media storage.
- Twilio supports SMS delivery when configured.
- Requests makes outbound HTTP requests for integrations.

## Testing and quality tools

| Tool | Why it is used |
| --- | --- |
| pytest | Runs automated backend tests, including API and database-related tests. |
| httpx | Provides the HTTP client used by the FastAPI test harness. |
| Node.js test runner | Runs the frontend utility and API-client unit tests. |
| Playwright | Automates browser end-to-end tests for key user workflows. |
| ESLint | Checks frontend JavaScript and React code for common problems. |
| Ruff | Checks Python code for configured lint errors. |

## Operations and collaboration

### Docker

Docker packages the backend and its runtime dependencies into a container image,
helping provide a consistent way to run the API.

### Git and GitHub Actions

Git tracks source-code changes. The GitHub Actions workflow runs backend and
frontend checks, including tests, linting, and the frontend production build.

## Configuration and external services

The application can connect to external services for selected features:

- An LLM provider can power the marketplace assistant.
- Cloudinary can store uploaded media in a cloud environment.
- Twilio can deliver phone verification messages.

These are integrations rather than requirements for every local development
workflow; their availability depends on environment configuration.
