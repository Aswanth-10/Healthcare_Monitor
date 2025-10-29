# data_generator.py
import random
import time
from datetime import datetime, timezone

def _clamp(v, lo, hi):
    return max(lo, min(hi, v))

class PatientSimulator:
    """
    Keeps internal state per patient to produce realistic time-series (random walk).
    """
    def __init__(self, patient_id, init=None):
        self.id = patient_id
        # baseline values (could be customized)
        defaults = {
            "hr": 72,        # bpm
            "spo2": 98.0,    # %
            "temp": 36.6,    # C
            "rr": 16,        # breaths/min
            "sys": 120,      # systolic mmHg
            "dia": 78        # diastolic mmHg
        }
        if init:
            defaults.update(init)
        self.state = defaults

    def step(self):
        # small random adjustments, sometimes larger spikes
        def next_val(curr, jitter=1.0, prob_spike=0.02, spike_mul=3):
            delta = random.gauss(0, jitter)
            if random.random() < prob_spike:
                delta += random.choice([-1, 1]) * random.uniform(2, spike_mul)
            return delta

        self.state["hr"] = _clamp(self.state["hr"] + next_val(self.state["hr"], jitter=1.2), 35, 210)
        self.state["spo2"] = _clamp(self.state["spo2"] + next_val(self.state["spo2"], jitter=0.2, prob_spike=0.01), 60, 100)
        self.state["temp"] = _clamp(self.state["temp"] + next_val(self.state["temp"], jitter=0.05, prob_spike=0.01), 33.0, 42.0)
        self.state["rr"] = _clamp(self.state["rr"] + next_val(self.state["rr"], jitter=0.5), 6, 40)
        # blood pressure random walk (systolic & diastolic correlated)
        self.state["sys"] = _clamp(self.state["sys"] + next_val(self.state["sys"], jitter=0.8), 70, 250)
        self.state["dia"] = _clamp(self.state["dia"] + next_val(self.state["dia"], jitter=0.6), 40, 150)

        return self.current_reading()

    def current_reading(self):
        return {
            "patient_id": self.id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "heart_rate": round(self.state["hr"], 1),
            "spo2": round(self.state["spo2"], 1),
            "body_temp_c": round(self.state["temp"], 2),
            "resp_rate": round(self.state["rr"], 1),
            "bp_systolic": round(self.state["sys"], 0),
            "bp_diastolic": round(self.state["dia"], 0)
        }
