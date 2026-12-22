.PHONY: install test lint format check compose-up compose-down

install:
	python -m pip install -e '.[dev]'

test:
	python -m pytest

lint:
	ruff check .
	black --check .
	mypy config

format:
	ruff check --fix .
	black .

check: lint test

compose-up:
	docker compose up -d

compose-down:
	docker compose down

evaluate-demo:
	python -m offline_eval.demo_eval offline_eval/sample_ground_truth.jsonl offline_eval/sample_anomalies.jsonl --output offline_eval/demo_results.md

evaluate-hdfs:
	python -m offline_eval.download_hdfs --output data/HDFS.log
	python -m offline_eval.prepare data/HDFS.log data/HDFS_prepared.csv --hdfs-log data/HDFS.log --hdfs-labels data/anomaly_label.csv
	python -m offline_eval.evaluate data/HDFS_prepared.csv --output offline_eval/results.md
