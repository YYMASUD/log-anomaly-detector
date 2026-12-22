"""Minimal Streamlit dashboard shell for live service metrics."""

import streamlit as st
from pathlib import Path
import os
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from storage.models import AnomalyRecord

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
        st.subheader("Anomaly timeline")
        st.dataframe([{"id": item.id, "time": item.start_time, "severity": item.severity,
                       "score": item.score, "detectors": ", ".join(item.detectors_triggered),
                       "root cause": item.root_cause or "pending"} for item in incidents], use_container_width=True)
    except Exception as error:
        st.warning(f"Database is not ready: {error}")

st.subheader("Incident feedback")
incident_id = st.text_input("Incident ID")
feedback = st.selectbox("Classification", ["true_positive", "false_positive"])
resolution = st.text_area("Resolution note")
if st.button("Save feedback"):
    Path("data").mkdir(exist_ok=True)
    with Path("data/feedback.jsonl").open("a", encoding="utf-8") as output:
        output.write(f'{{"incident_id":"{incident_id}","feedback":"{feedback}","resolution":"{resolution}"}}\n')
    st.success("Feedback saved")
