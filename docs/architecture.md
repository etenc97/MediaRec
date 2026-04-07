# MediaRec architecture (notes)

- **Backend**: FastAPI, CORS for localhost frontend. Endpoints: health, domains, items/search, profile/like, recommend.
- **Frontend**: React + Vite + TypeScript. Domain selector (games/movies/tv), search, like state, recommend button.
- **Recommender (planned)**: Content-based (TF-IDF over genres/tags/text) + cosine similarity; popularity fallback. Domain-scoped.
- **Data**: Raw data in `data/`; backend `app/data/` loads and normalizes per domain.

Screenshots and diagrams can be added here later.
