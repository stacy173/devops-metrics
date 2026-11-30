# devops-metrics

A hands-on DevOps learning project. A Windows collector reads its host's CPU and memory usage, then submits a reading to a FastAPI service running in an Ubuntu VirtualBox VM. The API stores measurements in PostgreSQL, which runs in a Docker container in the VM.

## Current architecture

- `collector/` runs on Windows and sends the host's `host_id`, CPU percentage, memory percentage, and timezone-aware collection time.
- `app/` runs in the VM. `/health` checks process liveness; `/ready` checks PostgreSQL connectivity; `POST /measurements` persists a row; `GET /measurements` returns persisted rows.
- PostgreSQL is reached through the port published by the `devops-postgres` container. The port inside the container is 5432; the VM's published port must be checked rather than assumed.
- Alembic owns schema changes. The app does not create tables at startup.
- `/metrics`, when added later, will expose API telemetry for Prometheus. It is separate from host measurements.

The collector's `host_id` field is preserved in the API. In PostgreSQL it is stored in the `hostname` column and mapped back to `host_id` in API responses.

## Configure the VM

Run these commands in the VM from the repository root. Activate the project's virtual environment first. Check the interpreter actually used by that environment; Ubuntu's system Python version does not determine the venv's version:

```sh
source .venv/bin/activate
python --version
python -m pip install -r requirements.txt
```

Find the host port currently published for PostgreSQL:

```sh
docker port devops-postgres 5432/tcp
```

Use the port shown on the left side of the container mapping (for example, `5433` in `0.0.0.0:5433`). Do not change or remove the existing container or volume as part of this setup.

Create the private `.env` in the VM. The script below asks for the published port and prompts for the existing database password without echoing it. It writes `.env` with owner-only permissions. Run it from the repository root:

```sh
python - <<'PY'
from getpass import getpass
from pathlib import Path
import os
from dotenv import set_key

port = input("Published PostgreSQL port from docker port: ").strip()
if not port.isdigit():
    raise SystemExit("Enter the published numeric VM port, such as 5433")
password = getpass("PostgreSQL password (input is hidden): ")
example = Path(".env.example").read_text()
contents = example.replace("REPLACE_WITH_PUBLISHED_VM_PORT", port)
env_file = Path(".env")
if env_file.exists():
    raise SystemExit(".env already exists; leaving it untouched")
env_file.write_text(contents)
set_key(str(env_file), "DB_PASSWORD", password, quote_mode="always")
os.chmod(env_file, 0o600)
print("Wrote private .env with owner-only permissions")
PY
```

`.env` is ignored by Git. Keep it in the VM; only `.env.example` belongs in the branch.

## Apply the schema and start the API

From the repository root with the same venv active:

```sh
alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The first command creates the `measurements` table through the checked-in migration. It does not delete Docker data. If a `measurements` table already exists in this database, inspect and back it up before applying the migration rather than dropping it.

`0.0.0.0` lets the Windows collector reach the VM. Find the VM address with `hostname -I`, then set the collector URL in Windows PowerShell:

```powershell
$env:API_URL = "http://<VM-IP>:8000/measurements"
python -m collector.main
```

Allow TCP port 8000 through the VM's firewall/network configuration if needed. The API docs are at `http://<VM-IP>:8000/docs`.

## Verify persistence across an API restart

In another VM terminal, submit a sample and note its returned ID:

```sh
curl -sS -X POST http://127.0.0.1:8000/measurements \
  -H 'Content-Type: application/json' \
  -d '{"host_id":"manual-check","cpu_percent":12.5,"memory_percent":47.0,"collected_at":"2026-11-19T12:00:00Z"}'
curl -sS http://127.0.0.1:8000/measurements
```

Stop and restart Uvicorn, then run the GET command again. The submitted row should still appear with the same ID. Also check `http://127.0.0.1:8000/ready`; it returns `503` when PostgreSQL cannot be reached.

## Design files

- `app/schemas.py` defines the Pydantic request and response contract, including percentage and timezone validation.
- `app/models.py` defines the SQLAlchemy table mapping and database constraints.
- `app/db.py` loads the VM's private settings, builds a safely escaped PostgreSQL URL, and provides the engine and sessions.
- `app/main.py` implements the API routes and maps database rows to the existing collector response fields.
- `migrations/` and `alembic.ini` define the Alembic migration workflow.
- `.env.example` documents required settings with placeholders. It contains no real secret.

## Later learning goals

- Add a separate `/metrics` endpoint for API telemetry and configure Prometheus to scrape it.
- Add Docker Compose, GitHub Actions, container publishing, and later Kubernetes/Helm/Argo CD deployment exercises.
- Document operational decisions and recovery steps.
