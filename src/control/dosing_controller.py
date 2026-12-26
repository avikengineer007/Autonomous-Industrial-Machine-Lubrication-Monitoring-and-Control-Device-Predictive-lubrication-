"""Safe dosing control state machine with hard limits and fault lockout."""

from dataclasses import dataclass
from enum import Enum


class ControllerState(str, Enum):
    MONITORING = "MONITORING"
    DOSING = "DOSING"
    SOAK_VERIFY = "SOAK_VERIFY"
    COOLDOWN = "COOLDOWN"
    FAULT_LOCKOUT = "FAULT_LOCKOUT"


@dataclass
class DosingConfig:
    dose_ml: float = 0.20
    max_dose_ml: float = 0.30
    max_daily_ml: float = 2.00
    soak_verify_sec: float = 60.0
    cooldown_sec: float = 120.0
    min_reservoir_ml: float = 1.0
    max_line_pressure_kpa: float = 120.0
    min_dose_pressure_kpa: float = 5.0


class SafeDosingController:
    """Enforces calibrated dosing, soak verification, hard limits, and fault lockout."""

    def __init__(self, cfg: DosingConfig | None = None):
        self.cfg = cfg or DosingConfig()
        self.state = ControllerState.MONITORING
        self.daily_dosed_ml = 0.0
        self.last_dose_sec = -999.0
        self.pre_dose_hf_power = 0.0
        self.consecutive_no_improve = 0
        self.active_fault: str | None = None
        self.maintenance_alert: bool = False
        self._last_reservoir_ml: float | None = None

    def estop(self) -> None:
        self.active_fault = "ESTOP"
        self.state = ControllerState.FAULT_LOCKOUT

    def reset_fault(self) -> None:
        self.active_fault = None
        self.maintenance_alert = False
        self.consecutive_no_improve = 0
        self.state = ControllerState.MONITORING

    def request_dose(
        self,
        time_sec: float,
        predicted_state: str,
        hf_power: float,
        reservoir_ml: float,
        manual_override: bool = False,
    ) -> float:
        if self.state == ControllerState.FAULT_LOCKOUT:
            return 0.0

        # Empty reservoir check
        if reservoir_ml <= self.cfg.min_reservoir_ml:
            self.active_fault = "EMPTY_RESERVOIR"
            self.state = ControllerState.FAULT_LOCKOUT
            return 0.0

        # Leak check (unexpected reservoir drop while not dosing)
        if self._last_reservoir_ml is not None and (self._last_reservoir_ml - reservoir_ml) > 0.08:
            self.active_fault = "LEAK_DETECTED"
            self.state = ControllerState.FAULT_LOCKOUT
            return 0.0
        self._last_reservoir_ml = reservoir_ml

        # Never dose on mechanical damage
        if predicted_state == "MECHANICAL_DAMAGE" and not manual_override:
            self.maintenance_alert = True
            return 0.0

        # Soak verification check
        if self.state == ControllerState.SOAK_VERIFY:
            if time_sec - self.last_dose_sec < self.cfg.soak_verify_sec:
                return 0.0
            # Verify response
            if hf_power < self.pre_dose_hf_power * 0.85:
                self.consecutive_no_improve = 0
                self.state = ControllerState.COOLDOWN
            else:
                self.consecutive_no_improve += 1
                if self.consecutive_no_improve >= 2:
                    self.maintenance_alert = True
                    self.active_fault = "NO_RESPONSE_DAMAGE_OR_BLOCK"
                    self.state = ControllerState.FAULT_LOCKOUT
                    return 0.0
                self.state = ControllerState.COOLDOWN

        if self.state == ControllerState.COOLDOWN:
            if time_sec - self.last_dose_sec < self.cfg.cooldown_sec:
                return 0.0
            self.state = ControllerState.MONITORING

        should_dose = manual_override or (predicted_state == "NEEDS_LUBRICATION")
        if not should_dose:
            return 0.0

        dose = min(self.cfg.dose_ml, self.cfg.max_dose_ml)
        if self.daily_dosed_ml + dose > self.cfg.max_daily_ml:
            return 0.0

        self.pre_dose_hf_power = hf_power
        self.last_dose_sec = time_sec
        self.daily_dosed_ml += dose
        self._last_reservoir_ml = max(0.0, reservoir_ml - dose)
        self.state = ControllerState.SOAK_VERIFY
        return dose

    def verify_pump_feedback(self, line_pressure_kpa: float, dose_commanded_ml: float) -> None:
        if dose_commanded_ml <= 0.0:
            return
        if line_pressure_kpa > self.cfg.max_line_pressure_kpa:
            self.active_fault = "BLOCKED_LINE"
            self.state = ControllerState.FAULT_LOCKOUT
        elif line_pressure_kpa < self.cfg.min_dose_pressure_kpa:
            self.active_fault = "PUMP_FAILURE"
            self.state = ControllerState.FAULT_LOCKOUT
