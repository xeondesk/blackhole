# Blackhole Web — Local Development

This repository has two parts: a Python FastAPI backend and a React + TypeScript frontend.

## Backend (FastAPI)

```bash
cd web/backend
# Install dependencies (Python 3.8–3.12 compatible)
pip install -r requirements.txt
# Run the dev server (http://127.0.0.1:8000)
uvicorn app.main:app --reload --port 8000
```

### API base URL
All endpoints are under `/api/`.

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check + repo readiness |
| `/api/sources` | GET | List base sources + extension categories |
| `/api/sources/{source_id}` | GET | Source metadata by ID |
| `/api/variants` | GET | List pre-generated variants |
| `/api/variants/{variant_id}` | GET | Variant detail + blackhole/readme download |
| `/api/stats` | GET | Summary counts + history from `tools/stats/stats.out` |
| `/api/generate` | POST | Generate a blackhole file (isolated temp workspace) |
| `/api/generate/{token}/download` | GET | Download a generated file by token |
| `/api/check` | POST | Check domains against base + extensions |

## Frontend (React + Vite)

```bash
cd web/frontend
# Install dependencies
npm install
# Start dev server at http://localhost:5173
npm run dev
```

The dev server proxies `/api/*` to the backend at `http://127.0.0.1:8000` (see `vite.config.ts`).

### Build for production
```bash
npm run build   # produces dist/ artifacts served at /assets/ by FastAPI
```

## Development workflow

1. Start the backend: `cd web/backend && uvicorn app.main:app --reload --port 8000`
2. Start the frontend: `cd web/frontend && npm run dev`
3. Open `http://localhost:5173` — the app will call `/api/*` on the backend.

## Testing

- **Backend**: `cd web/backend && python -m pytest -q` (142 CLI tests + new API tests)
- **Frontend**: `cd web/frontend && npm run test -q` (Vitest + React Testing Library)
- **Lint**: `cd web/frontend && npm run lint`; `cd web/backend && python -m flake8 src script tests`

## Docker

Build and run:

```bash
docker build -t blackhole .
docker run -p 8000:8000 -p 5173:5173 blackhole
```

The multi-stage Dockerfile (see `Dockerfile`) builds frontend assets in Stage 1 and serves them from the Python image in Stage 2.

## Notes

- Generation runs in a per-request `TemporaryDirectory`; repo data are read-only; `readmeData.json` is never mutated.
- All options are validated at the API boundary (IP, extensions, body size, compress/minimise mutual exclusion).
- Security headers, sliding-window rate limiting, and CSP are applied by middleware.
- CORS is controlled via `BLACKHOLE_CORS_ORIGINS` env var.
