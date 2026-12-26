"""Stage 6: End-to-end closed-loop evaluation script."""

import numpy as np
import pandas as pd

from src.sim.rig_simulator import BearingRigSimulator, RigConfig, HealthState
from src.baselines.controllers import FixedScheduleController, ThresholdController
from src.models.features import extract_vibration_features, FEATURE_COLUMNS
from src.models.train_eval import generate_multi_run_dataset, train_and_evaluate
from src.control.dosing_controller import SafeDosingController


def eval_closed_loop(controller_type: str, gb_cls=None, n_steps: int = 180) -> dict:
    sim = BearingRigSimulator(RigConfig(dt_sec=10.0), seed=99)
    sim.reset(rpm=1100.0, load_n=130.0, ambient_temp_c=25.0, lubrication_film=0.55)

    fixed = FixedScheduleController(interval_sec=300.0, dose_ml=0.20)
    thresh = ThresholdController(dose_ml=0.20, cooldown_sec=180.0)
    safe = SafeDosingController()

    total_dosed = 0.0
    missed_lub = 0
    false_lub = 0
    hf_drops = []
    pending_dose = 0.0

    for _ in range(n_steps):
        obs = sim.step(pending_dose)
        feats = extract_vibration_features(obs.vibration, sim.cfg.sample_rate_hz, obs.rpm)
        if pending_dose > 0.0 and len(hf_drops) < 20:
            hf_drops.append(feats["band_hf_friction"])

        if obs.health_state == HealthState.NEEDS_LUBRICATION:
            missed_lub += 1

        if controller_type == "fixed":
            pending_dose = fixed.decide_dose(obs)
        elif controller_type == "threshold":
            pending_dose = thresh.decide_dose(obs)
        else:
            row = pd.DataFrame([{
                **feats,
                "rpm": obs.rpm,
                "load_n": obs.load_n,
                "ambient_temp_c": obs.ambient_temp_c,
                "temp_delta": obs.bearing_temp_c - obs.ambient_temp_c,
                "motor_current_a": obs.motor_current_a,
            }])[FEATURE_COLUMNS]
            pred_state = str(gb_cls.predict(row)[0])
            pending_dose = safe.request_dose(
                obs.time_sec, pred_state, feats["band_hf_friction"], obs.reservoir_ml
            )
            if pending_dose > 0.0 and obs.health_state == HealthState.HEALTHY:
                false_lub += 1
        total_dosed += pending_dose

    return {
        "controller": controller_type,
        "total_dosed_ml": round(total_dosed, 3),
        "missed_lub_steps": missed_lub,
        "false_lub_events": false_lub,
    }


def main():
    df = generate_multi_run_dataset(n_runs=12, steps_per_run=120, seed=42)
    ml_res = train_and_evaluate(df)
    print("=== ML Evaluation (Run-Split) ===")
    print(f"Train runs: {len(ml_res['train_runs'])}, Test runs: {len(ml_res['test_runs'])}")
    print(f"GBDT Accuracy: {ml_res['gb_cls_accuracy']:.3f}, Macro-F1: {ml_res['gb_cls_macro_f1']:.3f}")
    print(f"GBDT TTL MAE: {ml_res['gb_ttl_mae_min']:.2f} min")
    print(f"TinyML MLP Accuracy: {ml_res['tiny_mlp_accuracy']:.3f}, Macro-F1: {ml_res['tiny_mlp_macro_f1']:.3f}")

    print("\n=== Closed-Loop Simulation (30 min = 180 steps) ===")
    for c in ["fixed", "threshold", "predictive"]:
        res = eval_closed_loop(c, gb_cls=ml_res["gb_cls_model"])
        print(res)


if __name__ == "__main__":
    main()
