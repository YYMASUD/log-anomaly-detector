# Real-Time Log Anomaly Detector

A local-first pipeline that parses application logs, detects unusual behavior,
suggests likely root causes, and alerts operators. It helps operators find the
first useful signal in noisy production logs before an outage expands.

This implementation includes the complete local MVP: demo traffic and chaos
injection, JSONL collection, masking/template parsing, PostgreSQL persistence,
Redis Streams workers, spike/new-template/Isolation Forest/sequence detection,
rule-based RCA, similarity search, Slack fallback, Streamlit feedback, and
offline evaluation utilities.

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

The demo API is on `localhost:8000`, dashboard on `localhost:8501`, PostgreSQL
on `localhost:5432`, and Redis on `localhost:6379`. Stop services with
`docker compose down`.

Trigger a failure and generate traffic:

```sh
curl -X POST -H 'X-Admin-Token: local-dev-token' http://localhost:8000/chaos/db_timeout/on
python -m demo_app.load_generator --requests 200
curl -X POST -H 'X-Admin-Token: local-dev-token' http://localhost:8000/chaos/db_timeout/off
```

Without `SLACK_WEBHOOK_URL`, alerts use the console fallback.

## Configuration

All runtime settings are environment-backed. `.env.example` documents the
development defaults. Secrets such as Slack webhooks belong in `.env` or the
deployment environment and are excluded from version control.

## Architecture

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

## Dashboard and alert screenshots

> **Screenshot placeholder:** add the dashboard capture at `docs/dashboard.png`.

> **Screenshot placeholder:** add the Slack alert capture at `docs/slack-alert.png`.

## Development

Run `make check` before submitting changes. The CI workflow runs Ruff, Black,
Mypy, and pytest on every change.

## Detectors and privacy

Spike detection uses rolling z-scores; new-template detection raises severity
for ERROR and CRITICAL events. Isolation Forest is trainable with
`python -m detector.isolation_forest train`, and the sequence baseline exposes
a DeepLog-style top-k API through `python -m detector.lstm_model train`.
RCA prioritizes the first error, deployment correlation, service ordering, and
similar resolved incidents. IPs, email addresses, tokens, and user IDs are
masked before persistence or optional LLM submission.

RCA dependency ordering is configured through `DEPENDENCY_GRAPH`. Ollama
summaries are opt-in with `LLM_ENABLED=true`; the prompt contains only masked
template names, service metadata, and counts.

## Evaluation and limitations

Use `offline_eval/download_hdfs.py` for the public Loghub HDFS reference, then
prepare labeled predictions and run `offline_eval/evaluate.py`; output goes to
`offline_eval/results.md`. The laptop profile uses a transition-frequency
sequence model rather than a heavyweight neural checkpoint. Alembic metadata is
provided while Compose creates the initial schema directly. Run `make
evaluate-hdfs` to generate the HDFS results table from supplied data; benchmark
values are never fabricated in the repository.

Run demo evaluation from recorded chaos ground truth with:

```sh
make evaluate-demo
```

It reports detection rate, mean time to detect, false alerts per hour, and
root-cause accuracy. The checked-in sample fixtures are only a reproducible
verification fixture; production results should be generated from the actual
demo ground-truth and anomaly files.

## Phase 8 completion notes

The test suite covers masking, template stability, z-score logic, alert
cooldown, RCA deployment correlation, dependency ordering, windowing, demo
evaluation, and failure injection. CI runs compilation, linting, formatting,
type checking, and pytest. Workers are designed to retry external services and
can be stopped by the container supervisor. Logs are masked before persistence;
raw sensitive values are not sent to optional LLM summaries.
