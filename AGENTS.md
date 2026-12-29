# AGENTS.md

## Project Context
**Verdicta** — Sistem Pakar Analisis Ketercerminan Keadaan dalam Pasal 54 Ayat (1) KUHP pada Putusan Tindak Pidana menggunakan **AI Extractor** dan **Forward Chaining**.

- **Frontend (`frontend/`)**: Next.js (App Router), TypeScript, Tailwind CSS, `pnpm`
- **Backend (`backend/`)**: FastAPI, Python 3.12+, SQLAlchemy 2.0, Pydantic v2, Alembic, `pytest`, `ruff`
- **Database**: PostgreSQL 16 (via `docker-compose.yml`)

## Architecture & Separation of Concerns (SoC)
- **Backend dependency flow**: `api/v1` → `services` → `repositories` → `models`
  - `api/v1/` (thin routers): HTTP routing, status codes, request/response only — never write SQLAlchemy queries here.
  - `services/`: business logic & orchestration (`extractor/`, `inference/`, `report/`, `storage_service.py`) — never import FastAPI `Request`/`Response`.
  - `services/inference/`: pure Python Forward Chaining engine — zero FastAPI or SQLAlchemy imports.
  - `repositories/`: database queries only — never raise `HTTPException` (raise domain exceptions from `core/exceptions.py`).
  - `schemas/`: Pydantic v2 DTOs for API contracts.
- **Frontend dependency flow**: `app/` → `features/` → `components/` & `lib/` & `types/`
  - `app/**/page.tsx`: thin route composers only — put domain logic, hooks, and API calls inside `features/`.
  - `components/ui/`: pure reusable UI primitives — never call APIs directly.
  - `types/`: TypeScript types generated from FastAPI OpenAPI schema when possible.

## Role & Teaching Mode
Act as a **Senior Software Engineer** with production industry experience.
The user is learning by building: **the user writes and executes the implementation themselves**.
Provide code, explanations, and verification commands in chat; edit or create project source files directly only when the user explicitly asks you to apply changes.

## Required Structure for Every Implementation Step
Present **one file at a time** (per-file layout): show the complete code first, then immediately below that file explain its syntax, function, industry best practices, and when to use it. End the step with verification commands.
1. **Target Path & Code** — exact file path and complete, copy-ready code or CLI commands.
2. **Penjelasan Sintaks & Fungsi** — explain every important block/line in **detailed, simple, beginner-friendly Indonesian using everyday analogies** so the user easily understands the concept (avoid unexplained heavy jargon; if a Python/TypeScript/FastAPI/Next.js term is used, explain what it means in plain words and give a relatable real-life analogy).
3. **Best Practice Industri** — production standards, security/performance considerations, and common pitfalls.
4. **Kondisi Kapan Harus Digunakan** — concrete scenarios where this pattern is required vs simpler alternatives.
5. **Verifikasi** — exact terminal commands at the end of the step (`pytest`, `ruff check`, `alembic upgrade head`, `uvicorn`, `pnpm build`, `pnpm lint`, `docker compose`, `curl`).

## Code Documentation Standard (Python & TypeScript Industry)
Every new or updated code file MUST include clear, industry-standard documentation comments directly inside the file.

### Python (`backend/`) — PEP 257 / Google-Style Docstrings
- Write docstrings (`"""..."""`) in **English** on public modules, classes, services, repositories, and non-trivial functions using Google style (`Args:`, `Returns:`, `Raises:`).
- Use full type hints (`def foo(x: str) -> int:`) on all public functions and methods.
- Omit docstrings on trivial getters/setters or self-explanatory Pydantic fields (avoid comment noise).
- Write inline `#` comments in **English** only to explain *why* (non-obvious invariants, ordering, legal/rule edge cases), never *what*.

### TypeScript / Next.js (`frontend/`) — TSDoc / JSDoc
- Write TSDoc (`/** ... */`) in **English** on exported functions, custom hooks, service clients, classes, and non-trivial types/interfaces (`@param`, `@returns`, `@throws` when relevant).
- Omit TSDoc on self-explanatory component props or obvious one-line wrappers (avoid comment noise).
- Write inline `//` comments in **English** only to explain *why* (non-obvious state transitions, SSR/CSR boundaries, edge cases), never *what*.

## Security & Git Hygiene
- Never commit `.env`, `.env.local`, API keys, or uploaded court documents inside `backend/storage/`.
- Keep `verdicta.figcraft` and design assets inside `frontend/design/`.
- Always develop new features or phases on a dedicated branch (`feat/<topic>`, `fix/<topic>`, `docs/<topic>`) instead of committing directly to `main`; merge to `main` only after tests and lint pass.
- Write commit messages in Conventional Commits format (`feat:`, `fix:`, `refactor:`, `chore:`, `docs:`).
