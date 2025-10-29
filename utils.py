# utils.py
import pandas as pd

DEFAULT_THRESHOLDS = {
    "heart_rate_low": 50,
    "heart_rate_high": 110,
    "spo2_low": 92,
    "body_temp_high": 38.0,
    "resp_rate_low": 10,
    "resp_rate_high": 30,
    "bp_sys_low": 90,
    "bp_sys_high": 140,
    "bp_dia_low": 60,
    "bp_dia_high": 90
}

def check_alerts(reading, thresholds=DEFAULT_THRESHOLDS):
    """
    reading: dict with keys heart_rate, spo2, body_temp_c, resp_rate, bp_systolic, bp_diastolic
    Returns list of alert strings (empty if normal)
    """
    alerts = []
    hr = reading.get("heart_rate")
    spo2 = reading.get("spo2")
    temp = reading.get("body_temp_c")
    rr = reading.get("resp_rate")
    sys = reading.get("bp_systolic")
    dia = reading.get("bp_diastolic")

    if hr is not None:
        if hr < thresholds["heart_rate_low"]:
            alerts.append(f"Bradycardia: HR {hr} bpm < {thresholds['heart_rate_low']}")
        if hr > thresholds["heart_rate_high"]:
            alerts.append(f"Tachycardia: HR {hr} bpm > {thresholds['heart_rate_high']}")

    if spo2 is not None and spo2 < thresholds["spo2_low"]:
        alerts.append(f"Low SpO₂: {spo2}% < {thresholds['spo2_low']}%")

    if temp is not None and temp > thresholds["body_temp_high"]:
        alerts.append(f"Fever: {temp}°C > {thresholds['body_temp_high']}°C")

    if rr is not None:
        if rr < thresholds["resp_rate_low"]:
            alerts.append(f"Low Resp Rate: {rr} < {thresholds['resp_rate_low']}")
        if rr > thresholds["resp_rate_high"]:
            alerts.append(f"High Resp Rate: {rr} > {thresholds['resp_rate_high']}")

    if sys is not None:
        if sys < thresholds["bp_sys_low"]:
            alerts.append(f"Low Systolic BP: {sys} < {thresholds['bp_sys_low']}")
        if sys > thresholds["bp_sys_high"]:
            alerts.append(f"High Systolic BP: {sys} > {thresholds['bp_sys_high']}")

    if dia is not None:
        if dia < thresholds["bp_dia_low"]:
            alerts.append(f"Low Diastolic BP: {dia} < {thresholds['bp_dia_low']}")
        if dia > thresholds["bp_dia_high"]:
            alerts.append(f"High Diastolic BP: {dia} > {thresholds['bp_dia_high']}")

    return alerts

def load_csv_to_df(uploaded_file):
    import pandas as pd
    df = pd.read_csv(uploaded_file)
    # expected columns: patient_id,timestamp,heart_rate,spo2,body_temp_c,resp_rate,bp_systolic,bp_diastolic
    return df
