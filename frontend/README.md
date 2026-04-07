# MediaRec Frontend

React + Vite + TypeScript UI for MediaRec. Domain selector, search, like, and recommendations.

## Setup

```bash
cd frontend
npm install
```

## Run

```bash
npm run dev
```

App runs at **http://localhost:5173**. Ensure the backend is running at **http://127.0.0.1:8000** (dev proxy forwards `/api` to the backend).

## Build

```bash
npm run build
npm run preview   # preview production build
```

## Structure

- `src/api/client.ts` — API client (fetch) for backend
- `src/components/` — DomainSelector, SearchBox, ItemCard, RecommendationsList
- `src/pages/Home.tsx` — main page with search, likes, and recommend flow
