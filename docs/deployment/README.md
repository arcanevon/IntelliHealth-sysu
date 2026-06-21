# Deployment Guide

## Backend

The repository root contains `Dockerfile` and `railway.json`. A container deployment should use the repository root as its build context.

Required production variables:

```env
APP_ENV=production
APP_DEBUG=false
SECRET_KEY=replace-with-at-least-32-random-characters
DATABASE_URL=mysql+pymysql://user:password@database-host:3306/intellihealth?charset=utf8mb4
CORS_ORIGINS=https://your-frontend.example
ALLOWED_HOSTS=your-backend.example,healthcheck.railway.app
ENABLE_API_DOCS=false
LLM_PROVIDER=mock
```

For GLM-backed AI:

```env
LLM_PROVIDER=zhipu
ZHIPU_API_KEY=replace-with-your-key
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
ZHIPU_MODEL=GLM-4.7-Flash
```

Use a managed relational database for persistent deployments. A container-local SQLite file is not durable unless the platform provides a mounted volume.

Health check:

```text
GET /health
```

## Frontend

Build settings:

```text
Base directory: frontend
Build command: npm run build
Publish directory: frontend/dist
```

Configure the public API URL at build time:

```env
VITE_API_BASE_URL=https://your-backend.example/api/v1
```

Do not place secrets in `VITE_*` variables. They are visible to every browser user.

The included `frontend/netlify.toml` and `frontend/public/_redirects` provide SPA route fallback and basic security headers.

## Production Checklist

- Use unique production secrets and credentials.
- Restrict CORS and allowed hosts to exact domains.
- Keep API documentation disabled unless explicitly required.
- Use synthetic data and a dedicated, rate-limited demo account.
- Verify `/health`, login, data ingestion, dashboard rendering, and AI fallback behavior.
