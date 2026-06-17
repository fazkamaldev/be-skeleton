# Architecture & Action Plan — `be-mysql-new`

*Derived from [`init-arch.md`](init-arch.md)*

## 1. Goals

Build a containerized **FastAPI CRUD backend** for `site_settings`, with:

- Local stack: MySQL + API + nginx on **:8080**
- AWS target: **ALB + ECS Fargate + RDS MySQL** (Terraform; no app code changes for deploy)
- No deprecated libraries or AWS services
- Three production security practices baked in from the start

---

## 2. Passing criteria (gates)

| # | Criterion | How to verify |
|---|-----------|---------------|
| 1 | No deprecated functions/services | Pin current stable versions; avoid legacy AWS APIs (e.g. EC2 launch configs), deprecated SQLAlchemy patterns, unmaintained PyMySQL alternatives |
| 2 | AWS deploy via Terraform with minimal app changes | Config via env vars; same Docker image locally and in ECS; infra in `terraform/` only |
| 3 | Three security best practices | See §7 — secrets, input validation, least-privilege DB/network |

---

## 3. Target architecture

```
Client
  │
  ▼
nginx (:8080 local) / ALB (AWS)
  │
  ▼
FastAPI (uvicorn) — /health, /api/site-settings/*
  │
  ▼
SQLAlchemy + PyMySQL (+ cryptography for RDS SSL if needed)
  │
  ▼
MySQL — db_site.site_settings
```

**Stack (from spec):** FastAPI, SQLAlchemy, uvicorn, pymysql, cryptography

---

## 4. Action plan (phased)

### Phase 0 — Project scaffold

- [ ] Initialize Python project layout (`app/`, `requirements.txt` or `pyproject.toml`)
- [ ] Pin dependencies: `fastapi`, `uvicorn`, `sqlalchemy`, `pymysql`, `cryptography`, `pydantic`
- [ ] Add `.env.example` (no secrets committed); document `DATABASE_URL`, `DB_HOST`, etc.
- [ ] Add `.gitignore` for `.env`, `__pycache__`, `.venv`

### Phase 1 — Database

- [ ] Create `mysql/init.sql`:
  - Database: `db_site`
  - Table: `site_settings` — `id` (INT PK AI), `site_key` (VARCHAR, **UNIQUE**), `site_value` (VARCHAR/TEXT), `created_at` (DATETIME, default NOW)
- [ ] Confirm init runs on first MySQL container start (Docker volume + `docker-entrypoint-initdb.d`)

### Phase 2 — FastAPI application

- [ ] **Models** (`app/models.py`): SQLAlchemy `SiteSetting` mapped to `site_settings`
- [ ] **Schemas** (`app/schemas.py`): Pydantic create/update/patch/response models
- [ ] **Database layer** (`app/database.py`): engine, session factory, `get_db` dependency; parameterized queries only
- [ ] **Routes** (`app/routers/site_settings.py` or `app/main.py`):
  - `GET /health` — DB ping → 200 or 503 per contract
  - Full CRUD under `/api/site-settings` per §5
- [ ] **App entry** (`app/main.py`): mount routes, CORS only if needed later
- [ ] Map errors: 404, 409 (duplicate `site_key`), 422 (validation)

### Phase 3 — Containerization & local proxy

- [ ] **Dockerfile** — multi-stage optional; run uvicorn on internal port (e.g. 8000)
- [ ] **docker-compose.yml** — services:
  - `mysql` (init.sql mounted)
  - `api` (depends on mysql healthy)
  - `nginx` (proxy to api; expose **8080**)
- [ ] **nginx.conf** — reverse proxy to API; health path passthrough
- [ ] Smoke test: `curl http://localhost:8080/health` and CRUD flows

### Phase 4 — Verification (API contracts)

Run manual or automated checks against §5. All paths via nginx on `:8080`.

- [ ] Health: DB up → 200; DB down → 503
- [ ] List, get-by-id, create, put, patch, delete — status codes and bodies match spec
- [ ] Duplicate `site_key` on POST → 409
- [ ] Invalid body → 422

### Phase 5 — AWS / Terraform (infra only; no app refactors)

- [ ] `terraform/` modules or flat layout:
  - **VPC** (public subnets for ALB; private for ECS + RDS)
  - **RDS MySQL** — `db_site`; security group allows only ECS tasks
  - **ECS Fargate** — same API image; env from Secrets Manager / SSM
  - **ALB** — target group → ECS service; health check `GET /health`
  - **ECR** — image registry for API container
- [ ] RDS: enable encryption at rest, SSL connections (`cryptography` + connection string flags)
- [ ] No hardcoded credentials in task definition; use IAM roles for ECS task
- [ ] Document deploy: build image → push ECR → `terraform apply`

### Phase 6 — Production ship gate

- [ ] Lint / typecheck (if configured)
- [ ] All §5 contract tests pass
- [ ] No secrets in git diff
- [ ] README: local `docker compose up`, env vars, AWS deploy overview

---

## 5. API contracts (acceptance tests)

**Resource:** `site_settings`  
**Fields:** `id` (int), `site_key` (string, unique), `site_value` (string), `created_at` (datetime)

| Method | Path | Success | Error cases |
|--------|------|---------|-------------|
| GET | `/health` | 200 `{status: "ok", db: "up"}` | 503 `{status: "degraded", db: "down"}` |
| GET | `/api/site-settings` | 200 `[{...}, ...]` | — |
| GET | `/api/site-settings/{id}` | 200 object | 404 `{detail: "Setting not found"}` |
| POST | `/api/site-settings` | 201 object; body `{site_key, site_value}` | 422 validation; 409 duplicate `site_key` |
| PUT | `/api/site-settings/{id}` | 200 updated object; body `{site_key, site_value}` | 404; 422 |
| PATCH | `/api/site-settings/{id}` | 200 updated object; body `{site_key?, site_value?}` | 404; 422 |
| DELETE | `/api/site-settings/{id}` | 204 empty | 404 `{detail: "Setting not found"}` |

---

## 6. Suggested repo layout

```
be-mysql-new/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   └── routers/
│       └── site_settings.py
├── mysql/
│   └── init.sql
├── nginx/
│   └── nginx.conf
├── terraform/          # Phase 5
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── arch.md             # this file
└── init-arch.md        # original spec
```

---

## 7. Three production security practices

1. **Secrets via environment / AWS Secrets Manager** — no passwords in code, Dockerfiles, or Terraform state in plain text; ECS task pulls DB URL from secrets; align with workspace `production-security` rule (no hardcoded secrets, no `.env` in git).

2. **Input validation & safe DB access** — Pydantic on all request bodies; SQLAlchemy ORM / bound parameters only (no string-concatenated SQL); generic client errors, detailed logs server-side only.

3. **Network least privilege** — RDS in private subnets, security groups allowing MySQL only from ECS tasks; ALB → API only; TLS termination at ALB; optional RDS SSL via `cryptography`.

---

## 8. Dependency & deprecation checklist

- Use **SQLAlchemy 2.x** style (`DeclarativeBase`, `session.execute(select(...))`) — avoid legacy `Query` patterns where deprecated
- **FastAPI** + **Pydantic v2** (current default)
- **ECS Fargate** (not EC2-only launch types without reason)
- **Application Load Balancer** (not Classic ELB)
- **RDS MySQL** supported engine version (check AWS docs at deploy time)

---

## 9. Out of scope (for now)

- Authentication / authorization on API routes (not in `init-arch.md`; add later if required)
- CI/CD pipelines (can follow after Terraform)
- Frontend or non-API services

---

## 10. Execution order (summary)

1. `mysql/init.sql`
2. FastAPI app (models → schemas → DB → routes → health)
3. Docker + compose + nginx
4. Contract verification on `:8080`
5. Terraform for AWS (image unchanged)
6. Ship gate + docs
