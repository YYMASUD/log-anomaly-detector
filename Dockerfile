FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY pyproject.toml .
COPY config ./config
COPY demo_app ./demo_app
COPY collector ./collector
COPY parser ./parser
COPY detector ./detector
COPY alerts ./alerts
COPY rca ./rca
COPY storage ./storage
COPY offline_eval ./offline_eval
COPY dashboard ./dashboard
RUN pip install --no-cache-dir .

CMD ["python", "-c", "print('Log anomaly detector services are added in later phases.')"]
