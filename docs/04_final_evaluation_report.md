# Stage 6: Final Evaluation Report

> **Scope:** Benchtop prototype simulation & unit-tested control/ML pipeline. Hardware rig tests pending physical assembly.

## 1. Run-Split ML Evaluation
Dataset: 12 independent simulated runs (`120` steps/run, `dt = 10 s`), split strictly by `run_id` (`9` train runs, `3` test runs — zero run leakage).

| Model | Accuracy | Macro-F1 | TTL MAE (min) | Decision |
|---|---:|---:|---:|---|
| **Gradient Boosting (HistGBDT)** | **0.969** | **0.491** | **6.18** | **Selected** (runs on host/edge) |
| TinyML Candidate (MLP 16-8) | 0.917 | 0.355 | N/A | **Not deployed** — lower accuracy & Macro-F1 than GBDT |

## 2. Closed-Loop Controller Comparison (30-min Run, 180 Steps)
| Controller | Total Lubricant Used (mL) | Missed Lubrication Steps | False Lubrication Events |
|---|---:|---:|---:|
| Fixed Schedule (`0.2 mL` / 5 min) | `1.20` | `0` | `0` |
| Threshold Controller | `0.40` | `22` | `0` |
| **Predictive GBDT + SafeDosingController** | **`0.40`** | **`17`** | **`0`** |

- **Lubricant Savings:** Predictive control used **66.7% less lubricant** (`0.40 mL` vs. `1.20 mL`) than the fixed schedule while reducing missed lubrication steps compared to the threshold baseline (`17` vs. `22`).
- **Safety & Faults:** Unit tests verified `0.05 mL/s` pump calibration, `0.30 mL` per-dose / `2.00 mL` per-day hard limits, `MECHANICAL_DAMAGE` dosing lockout + `MAINTENANCE_ALERT`, `BLOCKED_LINE` pressure-spike lockout, and `ESTOP` immediate pump-off.
- **Estimated Power Use (from BOM):** ESP32 + sensors (~1.5 W), 12V micro peristaltic pump (~3–5 W intermittent during 4 s doses), 12V drive motor (~15–25 W).
