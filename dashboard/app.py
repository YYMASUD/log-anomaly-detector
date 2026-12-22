"""Minimal Streamlit dashboard shell for live service metrics."""

import streamlit as st
from pathlib import Path
import os
from datetime import datetime, timedelta, timezone
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from storage.models import AnomalyRecord, ParsedLog

st.set_page_config(page_title="Log Anomaly Detector", layout="wide")
st.title("Real-Time Log Anomaly Detector")
st.info("The live charts and incident feedback views are populated as the collector and storage phases run.")
st.metric("System status", "Ready")

database_url = os.getenv("DATABASE_URL")
if database_url:
    try:
        engine = create_engine(database_url)
        with Session(engine) as session:
            incidents = list(session.scalars(select(AnomalyRecord).order_by(AnomalyRecord.start_time.desc()).limit(100)))
            since = datetime.now(timezone.utc) - timedelta(hours=1)
            logs = list(session.scalars(select(ParsedLog).where(ParsedLog.timestamp >= since).order_by(ParsedLog.timestamp)))
        log_rows = [{"time": item.timestamp, "service": item.service, "level": item.level,
                     "template": item.template_id} for item in logs]
        if log_rows:
            log_frame = pd.DataFrame(log_rows)
            errors = log_frame[log_frame["level"].isin(["ERROR", "CRITICAL"])]
            st.subheader("Live error rate by service")
            if not errors.empty:
                chart = errors.set_index("time").groupby("service").resample("1min").size().reset_index(name="errors")
                st.plotly_chart(px.line(chart, x="time", y="errors", color="service"), use_container_width=True)
            st.subheader("Top templates and trend")
            top = log_frame.groupby(["template", "service"]).size().reset_index(name="count").sort_values("count", ascending=False)
            st.dataframe(top.head(20), use_container_width=True)
        st.subheader("Anomaly timeline")
        timeline = [{"id": item.id, "time": item.start_time, "severity": item.severity,
                     "score": item.score, "detectors": ", ".join(item.detectors_triggered),
                     "root cause": item.root_cause or "pending"} for item in incidents]
        if timeline:
            st.plotly_chart(px.scatter(pd.DataFrame(timeline), x="time", y="score", color="severity",
                                       hover_data=["id", "detectors"]), use_container_width=True)
            st.dataframe(timeline, use_container_width=True)
            selected = st.selectbox("Incident detail", [item["id"] for item in timeline])
            detail = next(item for item in incidents if item.id == selected)
            st.subheader("Incident detail")
            st.write({"templates": detail.templates_involved, "root_cause": detail.root_cause,
                      "severity": detail.severity, "score": detail.score,
                      "confidence": detail.rca_confidence, "affected_services": detail.affected_services,
                      "dependency_order": detail.dependency_order,
                      "deployment_correlated": detail.deployment_correlated,
                      "similar_incidents": detail.similar_incidents,
                      "llm_summary": detail.llm_summary})
            samples = [item.payload for item in logs if item.template_id in detail.templates_involved][:10]
            st.json(samples)
    except Exception as error:
        st.warning(f"Database is not ready: {error}")

st.subheader("Incident feedback")
incident_id = st.text_input("Incident ID")
feedback = st.selectbox("Classification", ["true_positive", "false_positive"])
resolution = st.text_area("Resolution note")
if st.button("Save feedback"):
    if database_url and incident_id:
        with Session(engine) as session:
            incident = session.get(AnomalyRecord, incident_id)
            if incident:
                incident.feedback = feedback
                incident.resolution_note = resolution
                session.commit()
                st.success("Feedback saved to PostgreSQL")
            else:
                st.error("Incident not found")
    else:
        Path("data").mkdir(exist_ok=True)
        with Path("data/feedback.jsonl").open("a", encoding="utf-8") as output:
            output.write(f'{{"incident_id":"{incident_id}","feedback":"{feedback}","resolution":"{resolution}"}}\n')
        st.success("Feedback saved locally")
