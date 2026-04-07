# 🎬 MediaRec – Multi-Domain Recommendation System

MediaRec is a full-stack recommendation system that suggests movies, TV shows, and games based on user preferences. It uses a content-based approach with TF-IDF and cosine similarity, and provides explainable recommendations.

---

## 🚀 Features

- 🔎 Search across multiple domains:
  - Movies
  - TV shows
  - Games

- Like items to build a preference profile (likes can be removed in the UI)

- Personalized recommendations from liked items (or popular picks in the domain if you have no likes yet)

- 💡Explainable results, e.g. ties to a liked title and shared genres when applicable

- ⚙️ Adjustable ranking mode (API values `popular` / `hidden_gems`):
  - **Popular + Similar** — similarity blended with popularity
  - **Less Popular + Similar** — similarity with popularity down-weighted (“hidden gems”)

- Real-time UI against the backend API (Vite dev proxy to `/api`)

---

## 🧠 How It Works

MediaRec uses **content-based** scoring:

1. Each item is described with **genres**, **tags**, and **description**. For TF-IDF, genres and tags are repeated more often than description so rankings lean on structured metadata instead of long plot text.
2. Text is vectorized with **TF-IDF** using **unigrams and bigrams** (`ngram_range=(1, 2)`).
3. **Cosine similarity** compares a profile (mean of liked items’ vectors) to candidates in the same domain.
4. Top items are ranked; **popular** vs **hidden_gems** adjusts how much popularity mixes into the score.

---

## Tech stack

### Backend

- Python, FastAPI  
- pandas, scikit-learn  
- Pydantic  

### Frontend

- React, TypeScript, Vite  

---

## 📂 Project Structure
MediaRec/
├── README.md
├── .gitignore
├── docs/
│   └── architecture.md
├── data/
│   ├── raw/                 # Source datasets (e.g. movielens/, games/, tv/)
│   └── processed/           # Unified items.csv (from normalization)
├── backend/
│   ├── README.md
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py          # FastAPI app, CORS, lifespan (ItemStore + RecommenderEngine)
│       ├── config.py        # Settings, CORS origins
│       ├── models.py        # Pydantic models (requests/responses)
│       ├── data/
│       │   ├── normalize.py # Build data/processed/items.csv from raw CSVs
│       │   ├── store.py     # ItemStore: search, domains
│       │   └── loader.py    # Legacy / stub
│       ├── recommender/
│       │   ├── engine.py    # TF-IDF matrix, cosine similarity, modes, reasons
│       │   └── content_based.py
│       └── routers/
│           ├── health.py
│           ├── domains.py
│           ├── items.py
│           ├── profile.py
│           └── recommend.py
└── frontend/
    ├── README.md
    ├── package.json
    ├── vite.config.ts       # Dev proxy: /api → backend
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── App.css
        ├── index.css
        ├── api/
        │   └── client.ts    # fetch wrapper for backend
        ├── pages/
        │   └── Home.tsx
        └── components/
            ├── DomainSelector.tsx
            ├── SearchBox.tsx  # debounced search + suggestions
            ├── ItemCard.tsx
            ├── RecommendModeSelector.tsx
            ├── RecommendationCard.tsx
            └── RecommendationsList.tsx
```

---

## Quick start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API: **http://127.0.0.1:8000**  
- Interactive docs: **http://127.0.0.1:8000/docs**

### Frontend

```bash
cd frontend
npm install
npm run dev
```

- UI: **http://localhost:5173** (proxies `/api` to the backend)

### Run both

1. Start the backend (terminal 1).  
2. Start the frontend (terminal 2).  
3. Open **http://localhost:5173** — choose a domain, search, like items, set ranking style, then use **Get recommendations from your likes**.

---

## 📊 Example workflow

1. Select a domain (Movies / TV / Games).  
2. Search for a title (suggestions appear as you type).  
3. Click **Like** on one or more results.  
4. Choose **Popular + Similar** or **Less Popular + Similar**.  
5. Click **Get recommendations from your likes**.  
6. Read results and the **Why** explanation on each card.

---

## ⚠️ Limitations

- Quality depends on textual metadata (genres, tags, descriptions).  
- It works best when important concepts appear explicitly in that data.  
- It does not replace deep semantic understanding of themes unless those themes show up in tags or text.

---

## 💡Future improvements

- Hybrid recommender (content + collaborative filtering)  
- Richer metadata or concept tags  
- User accounts and persisted preferences  
- Deployment (e.g. Docker, cloud hosting)
