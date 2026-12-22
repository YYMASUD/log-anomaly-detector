"""Minimal Streamlit dashboard shell for live service metrics."""

import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Log Anomaly Detector", layout="wide")
st.title("Real-Time Log Anomaly Detector")
st.info("The live charts and incident feedback views are populated as the collector and storage phases run.")
st.metric("System status", "Ready")

st.subheader("Incident feedback")
incident_id = st.text_input("Incident ID")
feedback = st.selectbox("Classification", ["true_positive", "false_positive"])
resolution = st.text_area("Resolution note")
if st.button("Save feedback"):
    Path("data").mkdir(exist_ok=True)
    with Path("data/feedback.jsonl").open("a", encoding="utf-8") as output:
        output.write(f'{{"incident_id":"{incident_id}","feedback":"{feedback}","resolution":"{resolution}"}}\n')
    st.success("Feedback saved")
