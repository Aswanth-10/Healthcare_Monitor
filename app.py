# app.py
import streamlit as st
import pandas as pd
import numpy as np
import time
from datetime import datetime
import io

from data_generator import PatientSimulator
from utils import check_alerts, load_csv_to_df, DEFAULT_THRESHOLDS

st.set_page_config(page_title="Real-time Health Monitor (Simulated)", layout="wide")

# ---------------------------
# Helper to initialize session state
# ---------------------------
def init_state():
    if "sims" not in st.session_state:
        st.session_state.sims = {}  # patient_id -> PatientSimulator
    if "history" not in st.session_state:
        st.session_state.history = pd.DataFrame(columns=[
            "patient_id","timestamp","heart_rate","spo2","body_temp_c","resp_rate","bp_systolic","bp_diastolic","alerts"
        ])
    if "running" not in st.session_state:
        st.session_state.running = False
    if "thresholds" not in st.session_state:
        st.session_state.thresholds = DEFAULT_THRESHOLDS.copy()

init_state()

# ---------------------------
# Sidebar: controls
# ---------------------------
st.sidebar.title("Controls")
mode = st.sidebar.selectbox("Mode", ["Simulate (live)", "Upload CSV", "Manual Entry"])
sample_interval = st.sidebar.slider("Sample interval (seconds)", 0.5, 5.0, 1.0, step=0.5)
num_patients = st.sidebar.number_input("Number of simulated patients", min_value=1, max_value=10, value=2, step=1)

st.sidebar.markdown("### Thresholds (for alerts)")
th = st.session_state.thresholds
th["heart_rate_low"] = st.sidebar.number_input("HR low (bpm)", value=int(th["heart_rate_low"]))
th["heart_rate_high"] = st.sidebar.number_input("HR high (bpm)", value=int(th["heart_rate_high"]))
th["spo2_low"] = st.sidebar.number_input("SpO2 low (%)", value=int(th["spo2_low"]))
th["body_temp_high"] = st.sidebar.number_input("Temp high (°C)", value=float(th["body_temp_high"]))
th["resp_rate_low"] = st.sidebar.number_input("Resp rate low", value=int(th["resp_rate_low"]))
th["resp_rate_high"] = st.sidebar.number_input("Resp rate high", value=int(th["resp_rate_high"]))
th["bp_sys_low"] = st.sidebar.number_input("BP sys low", value=int(th["bp_sys_low"]))
th["bp_sys_high"] = st.sidebar.number_input("BP sys high", value=int(th["bp_sys_high"]))
th["bp_dia_low"] = st.sidebar.number_input("BP dia low", value=int(th["bp_dia_low"]))
th["bp_dia_high"] = st.sidebar.number_input("BP dia high", value=int(th["bp_dia_high"]))
st.session_state.thresholds = th

st.sidebar.markdown("---")
if st.sidebar.button("Clear logs"):
    st.session_state.history = st.session_state.history.iloc[0:0]

# ---------------------------
# Top: title
# ---------------------------
st.title("Real-time Health Monitoring (Simulated) — No Hardware")
st.caption("Simulates patient vitals, shows live charts, alerts, and downloadable logs.")

# ---------------------------
# CSV Upload or Manual entry
# ---------------------------
uploaded = None
if mode == "Upload CSV":
    uploaded = st.file_uploader("Upload vitals CSV (col: patient_id,timestamp,heart_rate,spo2,body_temp_c,resp_rate,bp_systolic,bp_diastolic)", type=["csv"])
    if uploaded:
        df = load_csv_to_df(uploaded)
        # add empty alerts column
        df["alerts"] = df.apply(lambda r: "; ".join(check_alerts(r.to_dict(), st.session_state.thresholds)), axis=1)
        st.session_state.history = pd.concat([st.session_state.history, df], ignore_index=True)
        st.success(f"Loaded {len(df)} records into history.")

if mode == "Manual Entry":
    st.subheader("Manual vitals input")
    with st.form("manual"):
        pid = st.text_input("patient_id", value="patient_manual_1")
        hr = st.number_input("heart_rate (bpm)", value=72.0)
        spo2 = st.number_input("spo2 (%)", value=98.0, format="%.1f")
        temp = st.number_input("body_temp_c (°C)", value=36.6, format="%.2f")
        rr = st.number_input("resp_rate", value=16.0)
        sys = st.number_input("bp_systolic", value=120)
        dia = st.number_input("bp_diastolic", value=78)
        submitted = st.form_submit_button("Add reading")
        if submitted:
            rec = {
                "patient_id": pid,
                "timestamp": datetime.utcnow().isoformat(),
                "heart_rate": float(hr),
                "spo2": float(spo2),
                "body_temp_c": float(temp),
                "resp_rate": float(rr),
                "bp_systolic": float(sys),
                "bp_diastolic": float(dia),
            }
            rec["alerts"] = "; ".join(check_alerts(rec, st.session_state.thresholds))
            st.session_state.history = pd.concat([st.session_state.history, pd.DataFrame([rec])], ignore_index=True)
            st.success("Manual reading added.")

# ---------------------------
# Simulation controls
# ---------------------------
if mode == "Simulate (live)":
    cols = st.columns([1,1,1,1])
    if not st.session_state.running:
        if cols[0].button("Start Simulation"):
            # create simulators if not exists
            for i in range(1, int(num_patients)+1):
                pid = f"patient_{i}"
                if pid not in st.session_state.sims:
                    st.session_state.sims[pid] = PatientSimulator(pid)
            st.session_state.running = True
    else:
        if cols[0].button("Stop Simulation"):
            st.session_state.running = False
    cols[1].write(f"Simulating: {len(st.session_state.sims)} patients")
    cols[2].write(f"History rows: {len(st.session_state.history)}")
    cols[3].write(f"Interval: {sample_interval}s")

# ---------------------------
# Main layout: cards + charts + logs
# ---------------------------
left, center, right = st.columns([2,4,2])

# Right: alerts summary
with right:
    st.subheader("Active Alerts (latest per patient)")
    latest = {}
    # compute latest reading per patient
    if not st.session_state.history.empty:
        df = st.session_state.history.sort_values("timestamp").groupby("patient_id").tail(1)
        for _, row in df.iterrows():
            latest[row["patient_id"]] = row
    if latest:
        for pid, row in latest.items():
            alerts = row.get("alerts", "")
            if alerts:
                st.error(f"{pid}: {alerts}")
            else:
                st.success(f"{pid}: Normal")
    else:
        st.info("No readings yet.")

# Center: live charts
with center:
    st.subheader("Live Charts")
    chart_container = st.container()

    # select patient to view
    patient_list = list(st.session_state.sims.keys()) if st.session_state.sims else sorted(st.session_state.history["patient_id"].unique()) if not st.session_state.history.empty else []
    sel = st.selectbox("Select patient to view", options=patient_list or ["--none--"])
    if sel == "--none--":
        st.info("No patient available. Start simulation or upload data.")
    else:
        # plot latest N points
        MAX_POINTS = 200
        df_hist = st.session_state.history[st.session_state.history["patient_id"] == sel].copy()
        if not df_hist.empty:
            df_hist = df_hist.sort_values("timestamp").tail(MAX_POINTS)
            # convert timestamp for plotting
            df_hist["ts"] = pd.to_datetime(df_hist["timestamp"])
            # Heart rate line
            st.markdown("**Heart Rate (bpm)**")
            st.line_chart(data=df_hist.set_index("ts")["heart_rate"])
            # SpO2
            st.markdown("**SpO₂ (%)**")
            st.line_chart(data=df_hist.set_index("ts")["spo2"])
            # Temp and RR sub-row
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Temp (°C)**")
                st.line_chart(data=df_hist.set_index("ts")["body_temp_c"])
            with c2:
                st.markdown("**Resp Rate**")
                st.line_chart(data=df_hist.set_index("ts")["resp_rate"])
            # BP scatter
            st.markdown("**Blood Pressure (systolic/diastolic)**")
            st.write(df_hist[["timestamp","bp_systolic","bp_diastolic"]].tail(10).reset_index(drop=True))
        else:
            st.info("No historical data for this patient yet.")

# Left: live metrics cards + control log download
with left:
    st.subheader("Summary / Controls")

    # Show aggregated latest metrics as metric cards
    if st.session_state.history.empty:
        st.write("No readings yet.")
    else:
        # compute last overall reading (most recent row)
        last = st.session_state.history.sort_values("timestamp").iloc[-1]
        st.metric("Latest Patient", last["patient_id"])
        st.metric("Latest HR (bpm)", last["heart_rate"])
        st.metric("Latest SpO₂ (%)", last["spo2"])
        st.metric("Latest Temp (°C)", last["body_temp_c"])

    st.markdown("---")
    # Download logs
    def get_csv_bytes():
        buf = io.StringIO()
        st.session_state.history.to_csv(buf, index=False)
        return buf.getvalue().encode()

    st.download_button("Download logs (CSV)", data=get_csv_bytes(), file_name="vitals_history.csv", mime="text/csv")

    st.markdown("### History (last 20)")
    st.dataframe(st.session_state.history.sort_values("timestamp", ascending=False).head(20))

# ---------------------------
# Simulation loop (non-blocking-ish)
# ---------------------------
if mode == "Simulate (live)" and st.session_state.running:
    # produce one step for each simulator and append to history, then rerun after sleep
    new_rows = []
    for pid, sim in st.session_state.sims.items():
        rec = sim.step()
        rec["alerts"] = "; ".join(check_alerts(rec, st.session_state.thresholds))
        new_rows.append(rec)
    if new_rows:
        st.session_state.history = pd.concat([st.session_state.history, pd.DataFrame(new_rows)], ignore_index=True)
    # small sleep then rerun
    time.sleep(sample_interval)
    st.rerun()
