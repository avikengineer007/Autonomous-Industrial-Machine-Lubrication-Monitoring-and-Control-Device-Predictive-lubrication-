"""Stage 5 tests: Pump calibration and safe dosing state machine."""

from src.control.pump_calibration import PumpCalibrator
from src.control.dosing_controller import SafeDosingController, ControllerState


def test_pump_calibration():
    cal = PumpCalibrator()
    rate = cal.fit([2.0, 4.0, 6.0], [0.10, 0.20, 0.30])
    assert abs(rate - 0.05) < 1e-4
    assert abs(cal.duration_for_ml(0.20) - 4.0) < 1e-4


def test_dosing_hard_limits_and_mechanical_damage_lockout():
    ctrl = SafeDosingController()
    # Mechanical damage should NOT trigger dosing
    dose = ctrl.request_dose(10.0, "MECHANICAL_DAMAGE", hf_power=1.0, reservoir_ml=40.0)
    assert dose == 0.0
    assert ctrl.maintenance_alert is True

    ctrl.reset_fault()
    # Normal lubrication request
    dose1 = ctrl.request_dose(20.0, "NEEDS_LUBRICATION", hf_power=1.0, reservoir_ml=40.0)
    assert dose1 == 0.20
    assert ctrl.state == ControllerState.SOAK_VERIFY


def test_blocked_line_and_estop():
    ctrl = SafeDosingController()
    dose = ctrl.request_dose(10.0, "NEEDS_LUBRICATION", hf_power=1.0, reservoir_ml=40.0)
    assert dose > 0.0
    ctrl.verify_pump_feedback(line_pressure_kpa=180.0, dose_commanded_ml=dose)
    assert ctrl.state == ControllerState.FAULT_LOCKOUT
    assert ctrl.active_fault == "BLOCKED_LINE"

    ctrl.reset_fault()
    ctrl.estop()
    assert ctrl.state == ControllerState.FAULT_LOCKOUT
    assert ctrl.active_fault == "ESTOP"
