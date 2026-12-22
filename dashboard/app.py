"""Minimal Streamlit dashboard shell for live service metrics."""

import streamlit as st

st.set_page_config(page_title="Log Anomaly Detector", layout="wide")
st.title("Real-Time Log Anomaly Detector")
st.info("The live charts and incident feedback views are populated as the collector and storage phases run.")
st.metric("System status", "Ready")

