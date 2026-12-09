# devops-metrics

A hands-on DevOps learning project. A collector reads CPU and memory usage from a computer and submits measurements to a FastAPI service. The API stores measurements in PostgreSQL.

## Project layout

- `app/` contains the FastAPI service and SQLAlchemy database models.
- `collector/` contains a one-shot collector that sends one reading to the API.
- `migrations/` contains Alembic schema migrations. The API does not create tables automatically.
- `compose.yaml` starts the API and PostgreSQL for local development.

The API exposes `/health` for process health, `/ready` for database connectivity, `POST /measurements` to store a measurement, and `GET /measurements` to list stored measurements. The collector's `host_id` is stored in PostgreSQL as `hostname` and mapped back in API responses.

## Run with Docker Compose

Requirements: Docker Engine and the Docker Compose plugin.

Create a private environment file from the example, then start the services:

```sh
cp .env.example .env
chmod 600 .env
docker compose up --build -d
```

The Compose Postgres service currently uses the local development settings `devops_metrics` / `devops` / `devops_local`. Keep `DB_NAME`, `DB_USER`, and `DB_PASSWORD` in `.env` matched to those settings. Compose overrides `DB_HOST` and `DB_PORT` for the API container to `db:5432`; from the VM itself, `.env` uses `127.0.0.1:5432` to reach the published database port.

Apply the schema migration once:

```sh
docker compose exec api alembic upgrade head
```

The API image contains the Alembic configuration and migration files. The migration creates the `measurements` table; it does not erase the database volume. The named `postgres_data` volume retains data across container stops and VM restarts. Avoid `docker compose down -v` unless you intentionally want to delete that volume.

Check service state and endpoints:

```sh
docker compose ps
curl -i http://localhost:8000/health
curl -i http://localhost:8000/ready
```

`/health` checks that the API process responds. `/ready` checks that it can query PostgreSQL. Try creating and listing a measurement:

```sh
curl -i -X POST http://localhost:8000/measurements \
  -H 'Content-Type: application/json' \
  -d '{"host_id":"manual-check","cpu_percent":12.5,"memory_percent":47.0}'
curl -i http://localhost:8000/measurements
```

To stop the services while retaining database data:

```sh
docker compose down
```

The API listens on port 8000 and Postgres is published on port 5432. To reach the API from another computer, use the VM's reachable IP, for example `http://<VM-IP>:8000/docs`, and allow TCP port 8000 through the VM/network firewall as needed.

The API container runs as the unprivileged `app` user. Confirm it with:

```sh
docker compose exec api id
```

## Run the API directly with Python

Requirements: Python and pip. Start the Compose database first, and make sure `.env` uses `DB_HOST=127.0.0.1` and `DB_PORT=5432` for a database published on the default local port.

Create and activate a virtual environment from the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate it with:

```powershell
.\.venv\Scripts\Activate.ps1
```

Apply migrations and start Uvicorn:

```sh
alembic upgrade head
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000/docs> for interactive API documentation. `0.0.0.0` lets another computer, such as the Windows collector, reach the service through the VM's network address.

## Run the collector

The collector sends one sample and exits. From Windows PowerShell, set the API URL to the VM's reachable address and run it from the repository root:

```powershell
$env:API_URL = "http://<VM-IP>:8000/measurements"
python -m collector.main
```

From Bash on the VM, use Bash syntax and the VM's local API address:

```sh
API_URL="http://127.0.0.1:8000/measurements" python -m collector.main
```

## Run tests

Install the development requirements and run the API tests:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests cover health/readiness responses, measurement creation and listing, and request validation. They use an in-memory fake database session; the Compose instructions above provide the separate check against a real PostgreSQL instance.

## Private configuration

`.env` is ignored by Git. It contains local database settings and should stay on your machine or VM. `.env.example` contains only the development defaults used by Compose. Do not commit passwords for non-local databases.
