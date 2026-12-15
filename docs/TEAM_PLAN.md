# Team plan and division of work

The course requires group submissions to state the division of work, each member's roles and responsibilities, and how well each member has mastered the topic. This file is the source for that section of the report.

| | Member 1 | Member 2 |
|---|---|---|
| Name | Mohammed Saleem Farag Ahmed Atya | Mohammed Najeeb Alhafidi |
| Student ID | 20222022619 | 20232022076 |
| Main role | **Application and delivery owner** | **Observability owner** |
| GitHub | Owns the public repository | Collaborator; works through branches and pull requests |

## How the project was built

The first version of the code and configuration was created with AI assistance (Claude, by Anthropic), as stated in the report. From that starting point, each member takes ownership of one half of the project:

- **Understands** every line of their files and can explain them in the oral check.
- **Tests** their half and collects the evidence for it.
- **Extends** their half with their own changes, committed from their own GitHub account.
- **Writes** their sections of the report in their own words.
- **Reviews** the other member's changes before they are merged.

The report's team section and AI statement describe exactly this. Neither member claims work they did not do.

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

## Remaining tasks

### Atya (application and delivery)

| # | Task | Deliverable |
|---|---|---|
| A1 | Learn the owned files until every line can be explained | Can answer the practice questions below |
| A2 | Run the full system test (README + test guide) | All steps pass |
| A3 | Create the public GitHub repository, push, add Alhafidi as collaborator | Repository link |
| A4 | Get a green pipeline run; check the image in GHCR (make the package public if needed) | Screenshots for report Figures 2–3 |
| A5 | Own change: add at least one new test and push it through the pipeline | A commit from Atya's account |
| A6 | Review and merge Alhafidi's pull request | PR review on GitHub |
| A7 | Rewrite report sections 1, 4.1, 4.2, 6.1–6.2 in own words | Report text |

### Alhafidi (observability)

| # | Task | Deliverable |
|---|---|---|
| B1 | Learn the owned files until every line can be explained | Can answer the practice questions below |
| B2 | Fresh-clone test on own laptop, using only the README | Notes on anything that did not work |
| B3 | Add dashboard panels for metrics the app already exposes but no panel shows: `shortener_links_created_total`, `shortener_redirects_total`, `http_requests_in_progress` | Updated `snip-overview.json` |
| B4 | Add an alert rule `SnipHigh404Rate` and show it firing | Updated `alert_rules.yml` + screenshot |
| B5 | Submit B3 and B4 as a pull request from own GitHub account | PR with a green pipeline |
| B6 | Retake the monitoring and logging screenshots after the changes | New report Figures 6–11 |
| B7 | Rewrite report sections 4.3, 4.4, 6.3–6.5 and part of 7 in own words | Report text |

### Both

- Teach each other: each member explains their files to the other, then practises the questions for the other half.
- Report: department on the cover, self-assessment, AI statement, lessons learned.
- Optional 5-minute live presentation: Atya shows the pipeline, Alhafidi shows the dashboard and logs.
- Each member uploads their own copy of the report and the repository link to Sanal Kampüs and checks the upload.

## Schedule (deadline: 25 December, 23:59)

| Dates | Atya | Alhafidi |
|---|---|---|
| Dec 15–16 | A1, A2, A3: learn, full test, create the repo, first green pipeline | B1: learn the monitoring and logging files |
| Dec 17–18 | A4, A5: pipeline screenshots, own test through CI | B2, B3, B4, B5: clone test, panels, alert, pull request |
| Dec 19–20 | A6, A7: review the PR, write report sections | B6, B7: new screenshots, write report sections |
| Dec 21–22 | Teach each other and practise the oral questions | Same |
| Dec 23 | Finish the shared report parts | Same |
| Dec 24–25 | Each member uploads separately and checks the upload | Same |

## Self-assessment of mastery

Fill this in honestly at the end. The instructor may ask either member to explain any file.

| Topic | Atya (1–5) | Alhafidi (1–5) | Notes |
|---|---|---|---|
| Python app, logging, tests | | | |
| Docker and Compose | | | |
| GitHub Actions | | | |
| Prometheus and PromQL | | | |
| Grafana dashboards | | | |
| Loki, LogQL and Alloy | | | |

## Oral check: practice questions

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
