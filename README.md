# Snip: from code to production

ESOF401 Software Deployment and Maintenance, final project.

**Snip** is a small URL shortener (Python, FastAPI). The project shows how to package it, deploy it automatically and observe it with free tools that are widely used in industry.

| Phase | Tool | Where the configuration lives |
|---|---|---|
| Packaging | **Docker** + Docker Compose | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) |
| Deployment (CI/CD) | **GitHub Actions** (+ GitHub Container Registry) | [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) |
| Monitoring | **Prometheus + Grafana** | [`monitoring/prometheus/`](monitoring/prometheus), [`monitoring/grafana/`](monitoring/grafana) |
| Logging (bonus 4th tool) | **Grafana Loki** (logs shipped by Grafana Alloy) | [`monitoring/loki/`](monitoring/loki), [`monitoring/alloy/`](monitoring/alloy) |

Team: see [`docs/TEAM_PLAN.md`](docs/TEAM_PLAN.md) for members, roles and the division of work.

## Architecture

![Architecture](docs/architecture.png)

1. **Code:** a `git push` starts the GitHub Actions pipeline: build → test → package → deploy. The package stage pushes the image to GHCR.
2. **Metrics:** Prometheus pulls `GET /metrics` from the app every 5 seconds and evaluates alert rules.
3. **Logs:** the app writes one JSON object per line to stdout. Alloy reads the container logs through the Docker socket, turns `level` into a label and pushes the logs to Loki.
4. **Dashboards:** Grafana queries Prometheus (PromQL) and Loki (LogQL). Its data sources and dashboard are provisioned from files, so nothing has to be clicked by hand.

## The application

| Method | Path | Description |
|---|---|---|
| GET | `/` | Small web page for creating short links |
| POST | `/api/links` | Create a link. Body: `{"url": "https://...", "code": "optional"}`. Returns 201, 409 or 422 |
| GET | `/api/links/{code}` | Statistics for a link (target, hits, created_at) |
| GET | `/r/{code}` | Redirect (307) to the original URL |
| GET | `/health` | Health check (status, version, team, uptime, database check) |
| GET | `/metrics` | Prometheus metrics |

The app reads its configuration from environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `TEAM_INFO` | `ESOF401 team` | Names and student IDs. Shown on the web page, in `/health`, in every log line and on the dashboard |
| `DB_PATH` | `/data/links.db` (in Docker) | SQLite database file |
| `LOG_LEVEL` | `INFO` | Python log level |
| `CHAOS_ERROR_RATE` | `0` (compose: `0.05`) | Share of `POST /api/links` requests that fail with a simulated 500 |
| `CHAOS_SLOW_RATE` | `0` (compose: `0.05`) | Share of redirects delayed by 0.5 to 2 s |

The two `CHAOS_*` settings exist only for the demonstration. They make sure errors and slow requests appear in the tools.

## Run everything

Requirements: Docker Engine 24+ with the Compose plugin, at least 8 GB of RAM, and free ports 8000, 9090, 3000, 3100 and 12345. GitHub Codespaces also works.

```bash
git clone https://github.com/MohammedAtya/esof401-snip.git
cd esof401-snip
docker compose up -d --build
docker compose ps             # app should be "healthy"
```

The defaults work without any setup. To change a setting, such as the Grafana password, copy `.env.example` to `.env` and edit it before starting.

Generate traffic: normal requests plus some 404, 422 and 500 responses and slow redirects.

```bash
python3 scripts/generate_traffic.py --seconds 120
```

Open the tools:

| Tool | URL | Notes |
|---|---|---|
| App | http://localhost:8000 | `/health`, `/metrics`, `/docs` (Swagger UI) |
| Grafana | http://localhost:3000 | Log in with `admin` / `admin`, or with the values from `.env` if you created one. The **Snip** dashboard is the home page |
| Prometheus | http://localhost:9090 | *Status → Targets* shows `snip-app` UP. *Alerts* lists the 4 rules |
| Alloy UI | http://localhost:12345 | Shows the log pipeline graph |
| Loki API | http://localhost:3100/ready | Query Loki through Grafana → *Explore* → *Loki* |

### Useful queries

PromQL (Prometheus or Grafana):

```promql
sum by (status) (rate(http_requests_total{job="snip-app"}[1m]))
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="snip-app"}[1m])))
```

LogQL (Grafana → Explore → Loki):

```logql
{service="app", level="error"}                         # filter by log level
{service="app"} |= "unknown code"                      # full-text search
{service="app"} | json | status >= 500                 # parse JSON fields and filter on them
sum by (level) (count_over_time({service="app"}[5m]))  # log volume per level
```

Stop everything: `docker compose down`. Add `-v` to delete the stored data as well.

## Evidence

Screenshots taken after generating traffic are in [`docs/screenshots/`](docs/screenshots): the [Grafana dashboard](docs/screenshots/04-grafana-dashboard.png), [Prometheus targets](docs/screenshots/03-prometheus-targets.png), a [firing alert](docs/screenshots/08-prometheus-alert-firing.png), Loki [level filter](docs/screenshots/05-loki-filter-error.png) and [text search](docs/screenshots/06-loki-search.png), and the [Alloy pipeline](docs/screenshots/07-alloy-pipeline.png). The [pipeline run](docs/screenshots/09-pipeline-run.png) and the [image in GitHub Container Registry](docs/screenshots/10-ghcr-package.png) show the delivery side.

## Development

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v                     # unit tests
ruff check . && ruff format --check .
uvicorn app.main:create_app --factory --reload   # run without Docker
```

## CI/CD pipeline

[`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) runs on every push and pull request to `main`, and can also be started by hand from the Actions tab.

| Stage | What it does |
|---|---|
| **Build** | Installs dependencies, runs the `ruff` lint and format checks, byte-compiles the app |
| **Test** | Runs `pytest` and uploads a JUnit report as a pipeline artifact |
| **Package** | Builds the Docker image, starts it and checks `/health`. On `main` it pushes the image to `ghcr.io/mohammedatya/esof401-snip` with the tags `latest` and `sha-<commit>` |
| **Deploy** | Starts the full stack with `docker compose`, generates traffic, then checks that Prometheus scrapes the app, Loki received logs and Grafana is healthy |

No secrets are committed. Pushing to the registry uses the built-in `GITHUB_TOKEN`, and a custom Grafana password goes in `.env`, which git ignores.

## Repository layout

```
app/                     FastAPI application (main.py, storage.py, metrics.py, logging_config.py)
tests/                   pytest tests
scripts/generate_traffic.py
Dockerfile, docker-compose.yml, .env.example
.github/workflows/ci-cd.yml
monitoring/
  prometheus/            prometheus.yml, alert_rules.yml
  grafana/               provisioning (data sources, dashboard provider) + dashboard JSON
  loki/                  loki-config.yml
  alloy/                 config.alloy (log collection)
docs/                    architecture diagram, team plan
```
