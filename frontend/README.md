# IntelliHealth Frontend

Vue 3 frontend for IntelliHealth.

## Setup

```bash
npm install
cp .env.example .env.local
npm run dev
```

Set the backend API URL in `.env.local`:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## Commands

```bash
npm run dev
npm run lint
npm run build
npm run preview
```

## Production

Configure `VITE_API_BASE_URL` in the hosting platform before building. Do not place secrets in `VITE_*` variables because their values are embedded into public browser assets.

The included `netlify.toml` and `public/_redirects` provide SPA routing support.
