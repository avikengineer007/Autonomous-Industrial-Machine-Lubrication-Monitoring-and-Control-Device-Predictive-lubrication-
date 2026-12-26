"""Baseline lubrication controllers: Fixed Schedule and Threshold-based."""

from dataclasses import dataclass
import numpy as np
from src.sim.rig_simulator import RigStepOutput


@dataclass
class FixedScheduleController:
    """Dispenses a fixed dose every `interval_sec` regardless of bearing state."""

    interval_sec: float = 600.0
    dose_ml: float = 0.2
    last_dose_sec: float = 0.0

    def decide_dose(self, obs: RigStepOutput) -> float:
        if obs.time_sec - self.last_dose_sec >= self.interval_sec:
            self.last_dose_sec = obs.time_sec
            return self.dose_ml
        return 0.0


@dataclass
class ThresholdController:
    """Speed/temp-adjusted RMS & kurtosis threshold controller."""

    dose_ml: float = 0.2
    cooldown_sec: float = 180.0
    last_dose_sec: float = -180.0

    def decide_dose(self, obs: RigStepOutput) -> float:
        if obs.time_sec - self.last_dose_sec < self.cooldown_sec:
            return 0.0
        rms = float(np.sqrt(np.mean(obs.vibration ** 2)))
        rms_norm = rms / max(0.5, obs.rpm / 1000.0)
        temp_delta = obs.bearing_temp_c - obs.ambient_temp_c
        if rms_norm > 0.30 or temp_delta > 14.0:
            self.last_dose_sec = obs.time_sec
            return self.dose_ml
        return 0.0
