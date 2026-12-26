"""Stage 2 tests: Simulator physics, fault injection, and baseline controllers."""

import numpy as np
from src.sim.rig_simulator import BearingRigSimulator, HealthState
from src.baselines.controllers import FixedScheduleController


def test_lubrication_decay_and_dose_recovery():
    sim = BearingRigSimulator(seed=1)
    sim.reset(lubrication_film=0.50)
    for _ in range(30):
        out = sim.step(0.0)
    assert out.lubrication_film < 0.50
    film_before = out.lubrication_film

    out_after = sim.step(dose_ml=0.2)
    assert out_after.lubrication_film > film_before


def test_mechanical_damage_does_not_heal_with_dosing():
    sim = BearingRigSimulator(seed=2)
    sim.reset(mechanical_damage=0.60, lubrication_film=0.80)
    out = sim.step(dose_ml=0.2)
    assert out.health_state == HealthState.MECHANICAL_DAMAGE
    assert out.mechanical_damage == 0.60
    assert float(np.max(np.abs(out.vibration))) > 0.5


def test_fault_blocked_line_causes_pressure_spike():
    sim = BearingRigSimulator(seed=3)
    sim.fault_blocked_line = True
    out = sim.step(dose_ml=0.2)
    assert out.line_pressure_kpa > 100.0


def test_fixed_schedule_controller():
    sim = BearingRigSimulator(seed=4)
    ctrl = FixedScheduleController(interval_sec=100.0, dose_ml=0.2)
    doses = []
    for _ in range(15):
        obs = sim.step(0.0)
        doses.append(ctrl.decide_dose(obs))
    assert sum(doses) > 0.0
