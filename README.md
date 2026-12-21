# Verdicta

Sistem Pakar Analisis Ketercerminan Keadaan dalam Pasal 54 Ayat (1) KUHP pada Putusan Tindak Pidana menggunakan metode **Forward Chaining** dan **AI Extractor**.

## Arsitektur & Separation of Concerns (SoC)

```text
verdicta/
├── frontend/     # Next.js (App Router, TypeScript, Tailwind CSS)
│   └── src/
│       ├── app/          # Thin routing & layout: (public), (auth), (user), (admin)
│       ├── features/     # Domain modules: auth, knowledge, documents, facts, analysis, reports
│       ├── components/   # Reusable UI (ui/, layout/, pdf/)
│       ├── lib/          # HTTP client, env, utils
│       └── types/        # TypeScript types (auto-generated from OpenAPI)
├── backend/      # FastAPI (Python 3.12+)
│   ├── app/
│   │   ├── core/         # Config, security, database, domain exceptions
│   │   ├── models/       # SQLAlchemy 2.0 ORM models
│   │   ├── schemas/      # Pydantic v2 DTOs
│   │   ├── repositories/ # Data access layer (DB queries only)
│   │   ├── services/     # Business logic (extractor/, inference/, report/, storage)
│   │   └── api/v1/       # Thin HTTP routers
│   ├── alembic/          # Database migrations
│   ├── tests/            # unit/ & integration/
│   └── storage/          # Local uploaded court documents (gitignored)
└── docker-compose.yml    # Local PostgreSQL
```

### Aturan Ketergantungan
- **Backend**: `api/v1` → `services` → `repositories` → `models`
  - `api/v1/` tidak menulis query database langsung.
  - `services/inference/` murni Python (tanpa FastAPI / SQLAlchemy).
  - `repositories/` tidak melempar `HTTPException` (gunakan exception domain di `core/exceptions.py`).
- **Frontend**: `app/` → `features/` → `components/` & `lib/` & `types/`
  - `app/**/page.tsx` hanya merakit komponen dari `features/`.
  - `components/ui/` tidak memanggil API.

## Menjalankan Secara Lokal

1. **Database**:
   ```bash
   docker compose up -d db
   ```
2. **Backend**:
   ```bash
   cd backend
   cp .env.example .env
   pip install -e ".[dev]"   # atau: uv sync
   uvicorn app.main:app --reload --port 8000
   ```
3. **Frontend**:
   ```bash
   cd frontend
   cp .env.example .env.local
   pnpm install
   pnpm dev
   ```
