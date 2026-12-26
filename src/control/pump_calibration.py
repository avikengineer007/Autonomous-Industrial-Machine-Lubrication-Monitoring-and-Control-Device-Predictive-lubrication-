"""Pump calibration utility for micro-dosing."""

import numpy as np


class PumpCalibrator:
    """Fits flow rate (mL/s) from calibration runs and converts mL <-> seconds."""

    def __init__(self, flow_rate_ml_per_sec: float = 0.05):
        self.flow_rate_ml_per_sec = flow_rate_ml_per_sec

    def fit(self, durations_sec: list[float], measured_ml: list[float]) -> float:
        d = np.asarray(durations_sec, dtype=np.float64)
        v = np.asarray(measured_ml, dtype=np.float64)
        # Least-squares through origin: v = k * d
        self.flow_rate_ml_per_sec = float(np.dot(d, v) / max(np.dot(d, d), 1e-9))
        return self.flow_rate_ml_per_sec

    def duration_for_ml(self, target_ml: float) -> float:
        if target_ml <= 0:
            return 0.0
        return float(target_ml / max(self.flow_rate_ml_per_sec, 1e-6))

    def dose_accuracy_error_pct(self, target_ml: float, actual_ml: float) -> float:
        if target_ml <= 0:
            return 0.0
        return float(abs(actual_ml - target_ml) / target_ml * 100.0)
