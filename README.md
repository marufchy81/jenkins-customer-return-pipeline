# Customer Return Policy Microservice

A production-ready Python microservice built with **FastAPI** that handles customer return policy rules, eligibility checks, and return request processing.

---

## Architecture

```
return-policy-service/
├── app/
│   ├── main.py          # FastAPI app, middleware, lifecycle hooks
│   ├── config.py        # Pydantic settings (env-driven)
│   ├── schemas.py       # Request/response models
│   ├── services.py      # Business logic (eligibility, refunds)
│   └── routes/
│       ├── health.py    # /health  /ready
│       ├── policy.py    # /api/v1/policy
│       └── returns.py   # /api/v1/returns
├── tests/
│   └── test_returns.py  # Full test suite (pytest)
├── Dockerfile           # Multi-stage, non-root image
├── docker-compose.yml   # Local dev stack
├── Jenkinsfile          # Declarative CI/CD pipeline
├── requirements.txt
├── requirements-dev.txt
└── pyproject.toml       # pytest + coverage config
```

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness probe |
| GET | `/ready` | Readiness probe |
| GET | `/api/v1/policy/` | List all category policies |
| GET | `/api/v1/policy/{category}` | Policy for a category |
| POST | `/api/v1/returns/eligibility` | Check return eligibility |
| POST | `/api/v1/returns/request` | Submit a return request |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc UI |

### Product Categories

| Category | Return Window | Restocking Fee |
|----------|--------------|----------------|
| `standard` | 30 days | 0% |
| `electronics` | 15 days | 15% (waived if defective/damaged) |
| `apparel` | 60 days | 0% |
| `perishable` | Non-returnable | N/A |

---

## Local Development

```bash
# 1. Clone and create virtual environment
python3.12 -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# 3. Copy environment file
cp .env.example .env

# 4. Run the service
uvicorn app.main:app --reload --port 8000

# 5. Open API docs
open http://localhost:8000/docs
```

### Using Docker Compose

```bash
docker compose up --build
```

---

## Testing

```bash
# Run all tests with coverage
pytest tests/ -v --cov=app --cov-report=term-missing

# Generate XML reports (for Jenkins)
pytest tests/ --cov=app --cov-report=xml --junitxml=test-results.xml
```

Coverage threshold is **80%** — builds fail below this.

---

## Jenkins CI/CD Pipeline

### Pipeline Stages

```
Checkout → Setup → Lint → Test → Security Scan →
Build Image → Smoke Test → Push Image →
Deploy: Staging → Integration Tests → Deploy: Production
```

### Prerequisites

1. **Jenkins Credentials** (configure under *Manage Jenkins → Credentials*):

   | ID | Type | Usage |
   |----|------|-------|
   | `DOCKER_REGISTRY_CREDENTIALS` | Username/Password | Push Docker images |
   | `KUBECONFIG_CREDENTIALS` | Secret file | `kubectl` deploys |

2. **Jenkins Plugins** required:
   - Pipeline
   - Docker Pipeline
   - Credentials Binding
   - JUnit
   - Cobertura

3. **Update** `Jenkinsfile`:
   - Set `IMAGE_REPO` to your Docker registry path
   - Set `DOCKER_REGISTRY` to your registry host
   - Update namespace names (`staging`, `production`) to match your cluster

### Branch Strategy

| Branch | Stages run |
|--------|-----------|
| `feature/*` | Checkout → Test → Build → Smoke Test |
| `main` | All stages → auto-deploy to **staging** |
| `release/*` | All stages → manual approval → deploy to **production** |

### Running the Pipeline

```
1. Create a "Pipeline" job in Jenkins
2. Set "Pipeline script from SCM" → Git → point to your repo
3. Set "Script Path" to: Jenkinsfile
4. Save and click "Build Now"
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ENV` | `development` | Runtime environment |
| `DEBUG` | `false` | Enable debug logging |
| `STANDARD_RETURN_WINDOW` | `30` | Days for standard items |
| `ELECTRONICS_RETURN_WINDOW` | `15` | Days for electronics |
| `APPAREL_RETURN_WINDOW` | `60` | Days for apparel |
| `REFUND_PROCESSING_DAYS` | `5` | Business days for refund |
| `ALLOWED_ORIGINS` | `["*"]` | CORS allowed origins |

---

## Example Requests

### Check Eligibility
```bash
curl -X POST http://localhost:8000/api/v1/returns/eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "ORD-20240101-001",
    "product_id": "PROD-12345",
    "category": "electronics",
    "purchase_date": "2024-12-01T00:00:00"
  }'
```

### Submit Return
```bash
curl -X POST http://localhost:8000/api/v1/returns/request \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "ORD-20240101-001",
    "customer_id": "CUST-98765",
    "product_id": "PROD-12345",
    "category": "electronics",
    "purchase_date": "2024-12-01T00:00:00",
    "reason": "defective",
    "quantity": 1,
    "order_amount": 299.99
  }'
```
