# GeoLens

GeoLens is a **location-aware semantic venue recommender**: users describe what they want in natural language, and the system returns ranked venues that are nearby, semantically relevant, and (when a user is selected) aligned with inferred preferences from past interactions.

## What this project is

The stack pairs a **React** client (map, ranked list, latency metrics, theme toggle) with a **FastAPI** backend. The backend uses **PostgreSQL and PostGIS** for geography, **Redis** for caching, and **sentence-transformers** locally for 384-dimensional embeddings. Ranking blends semantic similarity, distance inside a configurable radius, and optional user preference vectors computed from interaction history.

**Google Maps and Places (production-shaped):** The UI is wired for the **Google Maps JavaScript API** as an optional roadmap basemap (`VITE_GOOGLE_MAPS_API_KEY`). The backend can ingest live POIs via the **Places API** (`GOOGLE_PLACES_API_KEY`). You can leave all Google keys empty: the app still runs end to end with **OpenStreetMap** tiles and **synthetic seed data**, so local development and demos need no Google billing.

## Principles and engineering choices

- **Clear separation of concerns**: Routes stay thin; embedding, ranking, caching, preferences, and external Places logic live in services.
- **Typed contracts**: Pydantic schemas for requests and responses; SQLAlchemy models for persistence.
- **Observable request path**: Search returns per-stage timings (embedding, retrieval, ranking) plus cache hit flag.
- **Google-ready, free by default**: Env keys match a typical Google Cloud setup (Maps JS + Places). With keys unset, OpenStreetMap plus seeded venues keep the full stack runnable with zero external map or Places cost.
- **Configurable ranking**: Weights come from environment variables so you can tune semantics vs distance vs preferences without code changes.
- **Pragmatic vector math**: After PostGIS narrows candidates, NumPy handles batch similarity. For the current scale (~10k venues) this keeps latency predictable and avoids extra vector-database round trips.

## Implemented features

| Area | Feature |
|------|---------|
| Search | `POST /api/search` with query, lat/lng, radius, optional `user_id`, `limit`; hybrid score with semantic, distance, and preference components |
| Caching | Redis: query embeddings, full search payloads, user preference vectors with distinct TTLs |
| Venues | List, detail, category stats, optional Google Places ingest |
| Users | Demo users, profile, interaction logging |
| Metrics | `GET /api/metrics/` for system and latency-oriented stats |
| Ops | `GET /health`, Docker Compose for Postgres (PostGIS) and Redis |
| Data | Seed script (~10.5k NYC-metro venues), precompute script for embeddings and preference vectors |
| Frontend | Search bar, Leaflet map synced with results, optional Google roadmap basemap or OSM fallback, score breakdown, metrics panel, light/dark theme |
| Quality | Pytest for embedding and ranking services; benchmark script for cold vs warm API latency |

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     React Frontend                       │
│   SearchBar → MapView (Leaflet) + ResultList + Metrics   │
├─────────────────────────────────────────────────────────┤
│                   FastAPI Backend                        │
│  ┌──────────┐  ┌───────────┐  ┌─────────────────────┐  │
│  │ Search   │  │ Venues    │  │ Users/Interactions   │  │
│  │ Router   │  │ Router    │  │ Router               │  │
│  └────┬─────┘  └───────────┘  └──────────────────────┘  │
│       │                                                  │
│  ┌────▼─────────────────────────────────────────────┐   │
│  │              Service Layer                        │   │
│  │  EmbeddingService  │  RankingService              │  │
│  │  CacheService      │  UserPreferenceService       │  │
│  │  PlacesAPIService                                 │   │
│  └───┬──────────┬─────────────────┬─────────────────┘   │
│      │          │                 │                      │
├──────▼──────────▼─────────────────▼──────────────────────┤
│  PostgreSQL      Redis             sentence-transformers  │
│  + PostGIS       (cache)           (all-MiniLM-L6-v2)    │
└─────────────────────────────────────────────────────────┘
```

### Request flow

1. User enters a natural language query (for example, "cozy coffee shop to work from").
2. The query is embedded with sentence-transformers (384 dimensions), with embedding cached in Redis when possible.
3. PostGIS `ST_DWithin` filters venues within the radius to form the candidate set.
4. Hybrid ranking runs over candidates: semantic score (cosine-style dot product on normalized vectors), distance score, preference score (dot product with user vector when present).
5. Top-K results return with per-stage latency metrics.
6. Identical searches can be served from the Redis result cache (short TTL).

### Hybrid ranking formula

```
score = 0.50 × cosine_sim(query_emb, venue_emb)
      + 0.30 × (1 - distance_km / radius_km)
      + 0.20 × dot(user_pref_vec, venue_emb)
```

Default weights match `WEIGHT_SEMANTIC`, `WEIGHT_DISTANCE`, and `WEIGHT_PREFERENCE` in `.env`.

## Resume bullet support

### "Semantic venue recommender using embedding-based ranking over 10K+ locations"

- `scripts/seed_data.py` generates 10,500 synthetic venues with realistic names, descriptions, and categories.
- `services/embedding.py` encodes venues and queries using `all-MiniLM-L6-v2` (384-dim).
- `services/ranking.py` performs vectorized NumPy ranking over all candidates.
- With a Google Places API key: `POST /api/venues/ingest` fetches real venue data.

### "Sub-200ms recommendation latency via Redis caching"

- `services/cache.py` caches query embeddings (24h), search results (5min), user vectors (1h).
- A cache hit skips embedding, retrieval, and ranking work for that search key.
- `scripts/benchmark.py` measures cold vs warm latency with p50/p95/p99 breakdown.
- `GET /api/metrics` shows live latency statistics.

### "Hybrid ranking using geospatial proximity (PostGIS), semantic similarity, and collaborative filtering"

- PostGIS `ST_DWithin` for radius queries with a spatial index.
- NumPy vectorized cosine similarity for semantic matching.
- User preference vectors as a weighted average of interacted venue embeddings.
- Weights configurable via env vars (`WEIGHT_SEMANTIC`, `WEIGHT_DISTANCE`, `WEIGHT_PREFERENCE`).

### "Google Maps JavaScript + Places integration for maps and venue ingest"

- Leaflet uses **Google Maps roadmap** tiles when `VITE_GOOGLE_MAPS_API_KEY` is set; otherwise **OpenStreetMap** (no key, no charge).
- `POST /api/venues/ingest` uses **Google Places** when `GOOGLE_PLACES_API_KEY` is set; otherwise rely on `scripts/seed_data` for realistic demo venues.

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/search` | Semantic venue search with hybrid ranking |
| GET | `/api/venues/` | List venues with optional category filter |
| GET | `/api/venues/{id}` | Get single venue |
| GET | `/api/venues/stats/count` | Venue count by category |
| POST | `/api/venues/ingest` | Ingest venues from Google Places API |
| GET | `/api/users/` | List demo users |
| GET | `/api/users/{id}` | Get user profile |
| POST | `/api/users/{id}/interactions` | Log user interaction |
| GET | `/api/users/{id}/interactions` | Get user interaction history |
| GET | `/api/metrics/` | System metrics and latency stats |
| GET | `/health` | Health check |

## Key design decisions

**Why in-memory NumPy for vector similarity instead of pgvector?**  
For roughly 10k vectors, loading candidates into NumPy and computing dot products avoids an extra database round trip for vector search. PostGIS reduces the candidate set geographically; NumPy scores the remainder in microseconds.

**Why sentence-transformers instead of API-based embeddings?**  
Local inference avoids per-query API latency and cost and works offline. `all-MiniLM-L6-v2` balances quality and speed. The `EmbeddingService` abstraction makes swapping models a small change.

**Why a weighted average for user preference vectors?**  
It is simple, interpretable, and fast to refresh. Interaction type weights (view, like, visit, review) reflect engagement depth. Precomputed vectors avoid heavy work on every request.

**Why Redis instead of an in-process cache?**  
Redis survives process restarts, supports multiple workers, and offers TTLs. Embedding, search result, and user-vector caches use different TTLs aligned with how often each changes.

## Project structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py             # Pydantic settings
│   ├── database.py           # SQLAlchemy async engine
│   ├── models/               # SQLAlchemy models (Venue, User, Interaction)
│   ├── schemas/              # Pydantic request/response schemas
│   ├── services/
│   │   ├── embedding.py      # sentence-transformers wrapper
│   │   ├── ranking.py        # Hybrid ranking engine
│   │   ├── cache.py          # Redis caching layer
│   │   ├── places_api.py     # Google Places API client
│   │   └── user_preference.py # Preference vector computation
│   ├── api/routes/            # FastAPI route handlers
│   └── utils/timing.py       # Request timing instrumentation
├── scripts/
│   ├── seed_data.py           # 10K+ venue data generator
│   ├── precompute_vectors.py  # Offline user preference computation
│   └── benchmark.py           # Latency benchmarking tool
└── tests/                     # Unit tests for ranking and embedding

frontend/
├── src/
│   ├── components/
│   │   ├── SearchBar.tsx      # NLP query input with presets
│   │   ├── MapView.tsx        # Leaflet map with synced markers
│   │   ├── BasemapLayer.tsx   # OSM default or Google Maps JS when key set
│   │   ├── GoogleMutantLayer.tsx # Google roadmap via GridLayer.GoogleMutant
│   │   ├── ResultList.tsx     # Ranked result cards
│   │   ├── ResultCard.tsx     # Score breakdown visualization
│   │   ├── MetricsPanel.tsx   # Per-request latency display
│   │   └── Layout.tsx         # App shell with theme toggle
│   ├── hooks/useSearch.ts     # Search state management
│   ├── api/client.ts          # API client
│   └── context/ThemeContext.tsx # Light/dark mode
```

## Google Maps and Places (optional keys)

This project is structured like a **Google Cloud Maps Platform** consumer: same env variable names you would use in production, with **no requirement to enable billing** for local work.

| Key | Where | When set |
|-----|--------|----------|
| `VITE_GOOGLE_MAPS_API_KEY` | Frontend (Vite) | Roadmap basemap in the Leaflet UI via the Maps JavaScript API |
| `GOOGLE_PLACES_API_KEY` | Backend | `POST /api/venues/ingest` fetches and stores live venues |

**When keys are empty (typical for cost-free development):** the map uses **OpenStreetMap**; venues come from **`python -m scripts.seed_data`** plus `precompute_vectors`.

**To exercise the Google path (optional):** enable the relevant APIs in Google Cloud Console, set the keys in `.env` (and rebuild or restart Vite for the frontend), then ingest with `POST /api/venues/ingest?lat=40.758&lng=-73.985&keyword=coffee`.

## Tradeoffs

- **Accuracy vs speed**: Pre-normalized embeddings allow dot-product similarity instead of explicit cosine (same ranking outcome for normalized vectors). Changing normalization strategy would need a coordinated refresh.
- **Memory vs latency**: Candidate embeddings load into NumPy for ranking. At 10k venues × 384 floats × 4 bytes, memory use is modest. Millions of venues would need streaming, pagination, or external ANN indexes.
- **Simplicity vs scale**: Embedding runs in-process. Production might move inference to a dedicated service with GPU.
- **Fixed weights vs learned weights**: Weights are configurable but static. Production systems often learn weights from click-through or pairwise feedback.

## Testing

See **[testing.MD](testing.MD)** for an overview of implemented behavior (for review and enhancement ideas), automated tests, manual API checks, UI checks, benchmarks, and a suggested regression checklist.

Quick backend test command (from `backend/` after installing dependencies):

```bash
pytest tests/ -v
```

## Installation and running

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 18+

### 1. Start infrastructure

```bash
docker compose up -d
```

Postgres is published on **host port 5433** (container still uses 5432 inside Docker). That avoids another PostgreSQL on your machine that might already own **5432**, which caused confusing `password authentication failed for user "geolens"` errors when the client was not talking to this project’s container.

If you change the published port in `docker-compose.yml`, set the same port in `DATABASE_URL` and `DATABASE_URL_SYNC` in `backend/.env`. After updating Compose, run `docker compose down && docker compose up -d` so the new port mapping applies.

### 2. Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
```

On Linux or macOS: `source .venv/bin/activate`

```bash
pip install -r requirements.txt
cp ../.env.example .env
```

Edit `.env` if needed; defaults match `docker-compose.yml`.

### 3. Seed data and compute embeddings

```bash
cd backend
python -m scripts.seed_data
python -m scripts.precompute_vectors
```

The seed script creates ~10,500 venues in the NYC metro area, five demo users (alice, bob, carol, dave, eve), and 100–400 interactions. Precompute generates embeddings for venues and may take several minutes on CPU.

### 4. Start backend

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The dev server proxies `/api` to `http://localhost:8000`.

### 6. Benchmark (optional)

With the API running:

```bash
cd backend
python -m scripts.benchmark
```

### 7. Run tests

```bash
cd backend
pytest tests/ -v
```
