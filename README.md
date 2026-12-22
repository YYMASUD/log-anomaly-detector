# Real-Time Log Anomaly Detector

A local-first pipeline that parses application logs, detects unusual behavior,
suggests likely root causes, and alerts operators. This repository is being
built incrementally according to the implementation phases in `pr.txt`.

## Phase 1: foundation

Phase 1 provides the Python 3.11 project scaffold, environment configuration,
PostgreSQL and Redis services, a reproducible development image, and CI quality
checks. Application services are added in subsequent phases.

## Quick start

```sh
cd log-anomaly-detector
cp .env.example .env
python -m venv .venv
. .venv/bin/activate
make install
make check
docker compose up -d
```

PostgreSQL is available on `localhost:5432` and Redis on `localhost:6379`.
Stop the infrastructure with `docker compose down`.

## Configuration

All runtime settings are environment-backed. `.env.example` documents the
development defaults. Secrets such as Slack webhooks belong in `.env` or the
deployment environment and are excluded from version control.

## Planned architecture

```mermaid
flowchart LR
  Demo[Demo FastAPI app] --> Collector[Collector]
  Collector --> Redis[(Redis Streams)]
  Redis --> Parser[Drain3 parser]
  Parser --> DB[(PostgreSQL)]
  Parser --> Detector[Detection engine]
  Detector --> RCA[Root-cause analysis]
  RCA --> Alerts[Slack / console]
  DB --> Dashboard[Streamlit dashboard]
```

## Development

Run `make check` before submitting changes. The CI workflow runs Ruff, Black,
Mypy, and pytest on every change under this project directory.

