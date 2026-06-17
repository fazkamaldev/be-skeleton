# Site Settings API

Containerized FastAPI CRUD backend for `site_settings`, with local MySQL + nginx and AWS deployment via Terraform (ECS Fargate + ALB + RDS MySQL).

## Local development

### Prerequisites

- Docker and Docker Compose

### Start the stack

```bash
docker compose up --build
```

The API is exposed through nginx at **http://localhost:8080**.

### Environment variables

Copy `.env.example` to `.env` for local overrides. Docker Compose sets `DATABASE_URL` for the API service.

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Full SQLAlchemy URL (preferred) |
| `DB_HOST` | MySQL host when `DATABASE_URL` is unset |
| `DB_PORT` | MySQL port (default `3306`) |
| `DB_USER` | MySQL user |
| `DB_PASSWORD` | MySQL password |
| `DB_NAME` | Database name (`db_site`) |
| `DB_SSL` | Set to `true` for RDS SSL connections |

### API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check (DB ping) |
| GET | `/api/site-settings` | List all settings |
| GET | `/api/site-settings/{id}` | Get by id |
| POST | `/api/site-settings` | Create `{site_key, site_value}` |
| PUT | `/api/site-settings/{id}` | Replace `{site_key, site_value}` |
| PATCH | `/api/site-settings/{id}` | Partial update |
| DELETE | `/api/site-settings/{id}` | Delete |

Example:

```bash
curl http://localhost:8080/health
curl -X POST http://localhost:8080/api/site-settings \
  -H "Content-Type: application/json" \
  -d '{"site_key":"theme","site_value":"dark"}'
```

### Contract tests

With the stack running:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest tests/test_api_contracts.py -v
```

Override the base URL with `API_BASE_URL` if needed.

## AWS deployment

Infrastructure lives in `terraform/` and deploys:

- VPC with public subnets (ALB) and private subnets (ECS + RDS)
- RDS MySQL (`db_site`) with encryption at rest
- ECS Fargate service running the same Docker image as local
- Application Load Balancer with `/health` target group check
- ECR repository for the API image
- Secrets Manager for `DATABASE_URL` (no credentials in task definitions)

### Deploy steps

1. Build and push the API image:

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
docker build -t be-mysql-new-api .
docker tag be-mysql-new-api:latest <ecr_repo_url>:latest
docker push <ecr_repo_url>:latest
```

2. Apply Terraform:

```bash
cd terraform
terraform init
terraform apply
```

3. Open the ALB DNS name from `terraform output alb_dns_name`.

## Security practices

1. **Secrets via environment / Secrets Manager** — no passwords in code or git
2. **Input validation** — Pydantic schemas on all write endpoints; SQLAlchemy ORM only
3. **Network least privilege** — RDS in private subnets; MySQL allowed only from ECS tasks; TLS at ALB

See `arch.md` for the full architecture and acceptance criteria.
