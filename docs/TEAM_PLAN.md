# Team plan and division of work

The course requires group submissions to state the division of work, each member's roles and responsibilities, and how well each member has mastered the topic. Section 2 of the report has the details.

| | Member 1 | Member 2 |
|---|---|---|
| Name | Mohammed Saleem Farag Ahmed Atya | Mohammed Najeeb Alhafidi |
| Student ID | 20222022619 | 20232022076 |
| Main role | **Application and delivery owner** | **Observability owner** |
| GitHub | Owns the public repository | Collaborator; works through branches and pull requests |

## How we work

Each member takes ownership of one half of the project:

- **Understands** every line of their files and can explain them.
- **Tests** their half and collects the evidence for it.
- **Extends** their half with their own changes, committed from their own GitHub account.
- **Is responsible for** their sections of the report.
- **Reviews** the other member's changes before they are merged.

We used an AI assistant to understand concepts and to help solve problems, as stated in the report.

## Responsibilities

| Area | Owner | Reviewer | Files |
|---|---|---|---|
| Application code, health endpoint, JSON logging | Atya | Alhafidi | `app/main.py`, `app/storage.py`, `app/logging_config.py` |
| Automated tests | Atya | Alhafidi | `tests/test_app.py` |
| Packaging (Docker, Compose) | Atya | Alhafidi | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `.env.example` |
| CI/CD pipeline and GHCR | Atya | Alhafidi | `.github/workflows/ci-cd.yml` |
| Public repository and README | Atya | Alhafidi | `README.md` |
| Metrics and alert rules | Alhafidi | Atya | `app/metrics.py`, `monitoring/prometheus/` |
| Grafana data sources and dashboard | Alhafidi | Atya | `monitoring/grafana/` |
| Logging (Loki + Alloy), the bonus tool | Alhafidi | Atya | `monitoring/loki/`, `monitoring/alloy/` |
| Traffic generator and monitoring/logging evidence | Alhafidi | Atya | `scripts/generate_traffic.py`, `docs/screenshots/03…08` |
| Architecture diagram, tool choice, AI statement | Both | | `docs/architecture.dot`, report sections 3, 5, 9 |

## Self-assessment of mastery

1 = we know the basics, 5 = we can explain it and change it without help.

| Topic | Atya | Alhafidi | What we can show |
|---|---|---|---|
| Docker and Docker Compose | 4 | 4 | Two-stage Dockerfile, health check, compose file with 5 services |
| GitHub Actions (CI/CD) | 4 | 4 | 4-stage pipeline, image pushed to the registry without passwords |
| Prometheus and PromQL | 4 | 4 | Our own metrics, 4 alert rules, queries for rates and response times |
| Grafana dashboards | 4 | 4 | Data sources and a 13-panel dashboard created from files |
| Loki, LogQL and Alloy | 4 | 4 | Log collection from Docker, JSON parsing, search and filter by level |

## Practice questions

**Atya's half**
- What does `--factory` do in the Dockerfile `CMD`? Why does the image run as `appuser`?
- Why does the Dockerfile have two `FROM` lines?
- How does Prometheus find the app at `app:8000`?
- Why does the pipeline push to GHCR only on `main`? Where does the token come from?
- What happens to the later pipeline stages if the test stage fails?

**Alhafidi's half**
- Why does the metrics middleware label requests with the route template (`/r/{code}`) instead of the real path?
- Prometheus *pulls* metrics but Loki gets logs *pushed* to it. What does each choice mean in practice?
- Why is `level` a Loki label but `request_id` is not?
- What does `histogram_quantile(0.95, ...)` compute, and why do we need histogram buckets for it?
- How does Grafana find its data sources and dashboard without anyone clicking in the UI?
