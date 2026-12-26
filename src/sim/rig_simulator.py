"""Physics-informed benchtop bearing rig simulator."""

from dataclasses import dataclass
from enum import Enum
import numpy as np


class HealthState(str, Enum):
    HEALTHY = "HEALTHY"
    NEEDS_LUBRICATION = "NEEDS_LUBRICATION"
    MECHANICAL_DAMAGE = "MECHANICAL_DAMAGE"


@dataclass
class RigConfig:
    sample_rate_hz: int = 3200
    window_samples: int = 1024
    dt_sec: float = 10.0  # simulation step in seconds
    reservoir_capacity_ml: float = 50.0
    bpfo_order: float = 3.58  # Ball Pass Frequency Outer race order


@dataclass
class RigStepOutput:
    time_sec: float
    rpm: float
    load_n: float
    ambient_temp_c: float
    bearing_temp_c: float
    motor_current_a: float
    reservoir_ml: float
    lubrication_film: float
    mechanical_damage: float
    health_state: HealthState
    ttl_min: float
    vibration: np.ndarray
    line_pressure_kpa: float


class BearingRigSimulator:
    """Simulates a motor-driven bearing rig with lubrication, damage, and faults."""

    def __init__(self, config: RigConfig | None = None, seed: int = 42):
        self.cfg = config or RigConfig()
        self.rng = np.random.default_rng(seed)
        self.reset()

    def reset(
        self,
        rpm: float = 1000.0,
        load_n: float = 120.0,
        ambient_temp_c: float = 24.0,
        lubrication_film: float = 0.90,
        mechanical_damage: float = 0.0,
        reservoir_ml: float | None = None,
    ) -> None:
        self.time_sec = 0.0
        self.rpm = rpm
        self.load_n = load_n
        self.ambient_temp_c = ambient_temp_c
        self.bearing_temp_c = ambient_temp_c + 4.0
        self.lubrication_film = float(np.clip(lubrication_film, 0.0, 1.0))
        self.mechanical_damage = float(np.clip(mechanical_damage, 0.0, 1.0))
        self.reservoir_ml = (
            self.cfg.reservoir_capacity_ml if reservoir_ml is None else reservoir_ml
        )
        # Fault flags
        self.fault_blocked_line = False
        self.fault_leak = False
        self.fault_pump_failure = False

    def _film_decay_rate_per_sec(self) -> float:
        speed_factor = self.rpm / 1000.0
        load_factor = self.load_n / 100.0
        temp_factor = 1.0 + max(0.0, (self.bearing_temp_c - 30.0) * 0.015)
        return 0.00028 * speed_factor * load_factor * temp_factor

    def apply_dose(self, requested_ml: float) -> tuple[float, float]:
        """Apply a lubricant dose. Returns (actual_delivered_ml, line_pressure_kpa)."""
        if requested_ml <= 0.0:
            return 0.0, 0.0
        if self.fault_pump_failure:
            return 0.0, 0.0
        if self.reservoir_ml <= 0.5:
            return 0.0, 2.0  # empty reservoir
        if self.fault_blocked_line:
            return 0.0, 180.0  # pressure spike

        actual_draw = min(requested_ml, self.reservoir_ml)
        self.reservoir_ml = max(0.0, self.reservoir_ml - actual_draw)

        if self.fault_leak:
            # Lubricant leaks out before reaching bearing
            self.lubrication_film = min(1.0, self.lubrication_film + 0.05 * actual_draw)
            return actual_draw * 0.1, 8.0

        # Normal delivery: 0.2 mL restores ~0.45 film
        self.lubrication_film = min(1.0, self.lubrication_film + actual_draw * 2.25)
        return actual_draw, 35.0

    def _generate_vibration(self) -> np.ndarray:
        n = self.cfg.window_samples
        fs = self.cfg.sample_rate_hz
        t = np.arange(n) / fs
        f_shaft = self.rpm / 60.0

        # 1x-3x shaft unbalance/misalignment
        sig = (
            0.12 * (self.rpm / 1000.0) * np.sin(2 * np.pi * f_shaft * t)
            + 0.05 * np.sin(2 * np.pi * 2 * f_shaft * t + 0.4)
        )

        # High-frequency friction noise when lubrication film is low
        dryness = max(0.0, 0.55 - self.lubrication_film) / 0.55
        hf_noise = self.rng.normal(0.0, 0.08 + 0.55 * dryness, size=n)
        # Emphasize 600-1400 Hz band via simple bandpass-like modulation
        carrier = np.sin(2 * np.pi * 950.0 * t)
        sig += hf_noise * (0.4 + 0.8 * np.abs(carrier))

        # Mechanical damage: periodic BPFO impacts + high kurtosis spikes
        if self.mechanical_damage > 0.05:
            f_bpfo = self.cfg.bpfo_order * f_shaft
            sig += (
                0.35
                * self.mechanical_damage
                * np.sin(2 * np.pi * f_bpfo * t)
            )
            # Periodic impulse train
            period_samples = max(4, int(fs / max(f_bpfo, 1.0)))
            for idx in range(0, n, period_samples):
                if idx + 3 < n:
                    sig[idx : idx + 3] += self.mechanical_damage * np.array([1.8, -1.1, 0.5])

        # Base sensor noise
        sig += self.rng.normal(0.0, 0.03, size=n)
        return sig.astype(np.float32)

    def step(self, dose_ml: float = 0.0) -> RigStepOutput:
        _, pressure_kpa = self.apply_dose(dose_ml)

        # Leak also slowly drains reservoir even when not dosing
        if self.fault_leak and self.reservoir_ml > 0.0:
            self.reservoir_ml = max(0.0, self.reservoir_ml - 0.02)

        # Decay lubrication film
        decay = self._film_decay_rate_per_sec() * self.cfg.dt_sec
        self.lubrication_film = max(0.0, self.lubrication_film - decay)

        # Thermal model
        dryness = max(0.0, 0.5 - self.lubrication_film)
        heat_gen = (
            0.008 * (self.rpm / 1000.0) * (self.load_n / 100.0)
            + 0.035 * dryness
            + 0.045 * self.mechanical_damage
        )
        cooling = 0.004 * (self.bearing_temp_c - self.ambient_temp_c)
        self.bearing_temp_c += (heat_gen - cooling) * self.cfg.dt_sec

        # Motor current
        motor_current_a = (
            0.85
            + 0.35 * (self.load_n / 100.0)
            + 0.40 * dryness
            + 0.65 * self.mechanical_damage
            + self.rng.normal(0.0, 0.02)
        )

        # Health state & ground-truth TTL
        if self.mechanical_damage >= 0.30:
            state = HealthState.MECHANICAL_DAMAGE
            ttl_min = 0.0
        elif self.lubrication_film <= 0.35:
            state = HealthState.NEEDS_LUBRICATION
            ttl_min = 0.0
        else:
            state = HealthState.HEALTHY
            rate = max(self._film_decay_rate_per_sec(), 1e-6)
            ttl_min = ((self.lubrication_film - 0.35) / rate) / 60.0

        vib = self._generate_vibration()
        self.time_sec += self.cfg.dt_sec

        return RigStepOutput(
            time_sec=self.time_sec,
            rpm=self.rpm,
            load_n=self.load_n,
            ambient_temp_c=self.ambient_temp_c,
            bearing_temp_c=self.bearing_temp_c,
            motor_current_a=float(motor_current_a),
            reservoir_ml=self.reservoir_ml,
            lubrication_film=self.lubrication_film,
            mechanical_damage=self.mechanical_damage,
            health_state=state,
            ttl_min=float(ttl_min),
            vibration=vib,
            line_pressure_kpa=pressure_kpa,
        )
