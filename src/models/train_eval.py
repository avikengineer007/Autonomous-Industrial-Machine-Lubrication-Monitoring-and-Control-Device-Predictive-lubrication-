"""Stage 4: Run-split dataset generation, GBDT training, and TinyML comparison."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

from src.sim.rig_simulator import BearingRigSimulator, RigConfig
from src.models.features import extract_vibration_features, FEATURE_COLUMNS


def generate_multi_run_dataset(n_runs: int = 12, steps_per_run: int = 150, seed: int = 42) -> pd.DataFrame:
    """Simulate multiple independent runs with varied speed, load, temp, and damage."""
    rng = np.random.default_rng(seed)
    rows = []
    for run_idx in range(n_runs):
        sim = BearingRigSimulator(RigConfig(dt_sec=10.0), seed=seed + run_idx)
        rpm = float(rng.uniform(600, 1450))
        load_n = float(rng.uniform(80, 180))
        amb_temp = float(rng.uniform(18, 32))
        damage = float(rng.uniform(0.45, 0.85)) if (run_idx % 4 == 3) else 0.0
        init_film = float(rng.uniform(0.55, 0.95))

        sim.reset(
            rpm=rpm,
            load_n=load_n,
            ambient_temp_c=amb_temp,
            lubrication_film=init_film,
            mechanical_damage=damage,
        )
        for _ in range(steps_per_run):
            obs = sim.step(0.0)
            feats = extract_vibration_features(obs.vibration, sim.cfg.sample_rate_hz, obs.rpm)
            rows.append(
                {
                    "run_id": f"run_{run_idx:02d}",
                    **feats,
                    "rpm": obs.rpm,
                    "load_n": obs.load_n,
                    "ambient_temp_c": obs.ambient_temp_c,
                    "temp_delta": obs.bearing_temp_c - obs.ambient_temp_c,
                    "motor_current_a": obs.motor_current_a,
                    "health_state": obs.health_state.value,
                    "ttl_min": obs.ttl_min,
                }
            )
    return pd.DataFrame(rows)


def train_and_evaluate(df: pd.DataFrame) -> dict:
    """Split strictly by run_id, train GBDT + TinyML candidate, and return metrics."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(df, groups=df["run_id"]))
    train_df = df.iloc[train_idx]
    test_df = df.iloc[test_idx]

    X_train, y_train_cls = train_df[FEATURE_COLUMNS], train_df["health_state"]
    X_test, y_test_cls = test_df[FEATURE_COLUMNS], test_df["health_state"]

    # 1. Gradient Boosting Classifier & Regressor
    gb_cls = HistGradientBoostingClassifier(max_depth=5, random_state=42)
    gb_cls.fit(X_train, y_train_cls)
    gb_pred = gb_cls.predict(X_test)

    gb_reg = HistGradientBoostingRegressor(max_depth=5, random_state=42)
    gb_reg.fit(X_train, train_df["ttl_min"])
    ttl_pred = np.clip(gb_reg.predict(X_test), 0.0, None)

    # 2. Compact MLP (TinyML candidate)
    tiny_mlp = make_pipeline(
        StandardScaler(),
        MLPClassifier(hidden_layer_sizes=(16, 8), max_iter=300, random_state=42),
    )
    tiny_mlp.fit(X_train, y_train_cls)
    mlp_pred = tiny_mlp.predict(X_test)

    return {
        "train_runs": sorted(train_df["run_id"].unique().tolist()),
        "test_runs": sorted(test_df["run_id"].unique().tolist()),
        "gb_cls_accuracy": float(accuracy_score(y_test_cls, gb_pred)),
        "gb_cls_macro_f1": float(f1_score(y_test_cls, gb_pred, average="macro")),
        "gb_ttl_mae_min": float(mean_absolute_error(test_df["ttl_min"], ttl_pred)),
        "tiny_mlp_accuracy": float(accuracy_score(y_test_cls, mlp_pred)),
        "tiny_mlp_macro_f1": float(f1_score(y_test_cls, mlp_pred, average="macro")),
        "gb_cls_model": gb_cls,
        "gb_reg_model": gb_reg,
    }
