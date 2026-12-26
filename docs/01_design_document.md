# Stage 1: System Design Document

## 1. System Architecture
The system is divided into four subsystems:
1. **Mechanical & Fluidic Rig (Benchtop):**
   - Variable-speed DC or BLDC motor driving a steel shaft supported by two pillow-block/ball bearings (one test bearing, one support bearing) inside a **clear polycarbonate safety guard**.
   - Adjustable radial load mechanism (e.g., spring-loaded or deadweight lever arm) to simulate varying load conditions.
   - Reservoir with level sensor, micro peristaltic (or micro gear) pump, inline check valve, and PTFE/silicone tubing routed to the test bearing's lubrication port.
2. **Sensing & Embedded Node (ESP32):**
   - **3-Axis MEMS Accelerometer (SPI/I2C, >= 3.2 kHz ODR):** Mounted rigidly on the test bearing housing for high-frequency vibration capture.
   - **Bearing & Ambient Temperature Sensors:** Contact thermistor/RTD (or DS18B20/MAX31865) on the bearing outer race + ambient temperature sensor.
   - **Motor Current Sensor:** Hall-effect or shunt-based current sensor (e.g., INA219 / ACS712) to infer torque/load and detect mechanical binding.
   - **Shaft Speed Sensor:** Optical/Hall-effect tachometer (1 pulse/rev) for RPM measurement and order/band normalization.
   - **Reservoir Level & Line Pressure/Flow:** Float/ultrasonic/capacitive level sensor + inline pressure or optical drop/flow sensor to detect empty reservoir, blocked line, or leaks.
3. **Actuation & Safety Hardware:**
   - MOSFET/H-bridge pump driver with hardware enable/disable.
   - **Hardware E-Stop / Stop Button** (cuts pump and motor power directly).
   - **Hardware Watchdog** (ESP32 TWDT + external RC/supervisor) ensuring pump defaults to **OFF** on any firmware hang or fault.
4. **Host / Dashboard & ML Pipeline (Python):**
   - Serial/Wi-Fi telemetry ingestion, SQLite/Parquet logging (split by run ID).
   - Feature extraction, model training/evaluation, and real-time visualization dashboard.

## 2. Sensing & Signal Processing Pipeline
- **Sampling:**
  - Accelerometer: `3200 Hz` (or `4000 Hz`) burst windows (e.g., `1024` or `2048` samples per window every `1–5 s`).
  - Slow channels (bearing temp, ambient temp, motor current, RPM, reservoir level): `10 Hz` averaged to `1 Hz`.
- **Vibration Features:**
  - **RMS:** Overall vibration energy.
  - **Kurtosis:** Impulsiveness (sensitive to early spalling/pitting and dry-friction impacts).
  - **Crest Factor:** Peak-to-RMS ratio (early-stage impact indicator).
  - **Frequency Bands (FFT):**
    - Band 1: `1x–3x` shaft rotational frequency (unbalance/misalignment).
    - Band 2: Bearing fault frequencies (BPFO, BPFI, BSF, FTF) & harmonics.
    - Band 3: High-frequency lubrication/friction band (`500 Hz – 1.5 kHz`+ depending on ODR) where dry friction / boundary lubrication elevates broadband noise.
- **Operating-Condition Normalization:**
  - Vibration amplitude and bearing temperature naturally scale with **RPM**, **load**, and **ambient temperature**.
  - Features are normalized against a baseline model $f_{\text{base}}(\text{RPM}, I_{\text{motor}}, T_{\text{amb}})$ or passed alongside operating context to the ML model.

## 3. Prediction & Fault Separation Strategy
- **Core Principle:** *More lubricant must NEVER be the response to mechanical damage.*
- **Two-Stage / Multi-Class Output:**
  1. **Health State Classification:**
     - `HEALTHY`: Normal lubrication & mechanics.
     - `NEEDS_LUBRICATION`: Elevated high-frequency friction band + mild temperature rise, without deterministic bearing-fault harmonics.
     - `MECHANICAL_DAMAGE`: Strong periodic fault harmonics (BPFO/BPFI), high kurtosis/crest factor that **persists or worsens** after a test dose, or excessive motor current. Triggers **MAINTENANCE_ALERT** and locks out dosing.
     - `SENSOR_OR_RIG_FAULT`: Out-of-range readings, stuck values, or E-stop active.
  2. **Time-to-Lubrication (TTL) Regression:**
     - Estimates remaining operating minutes/hours until lubrication is required.
- **Model Comparison Plan (Stage 4):**
  - Baseline 1: Fixed-schedule timer.
  - Baseline 2: Rule-based thresholds (speed/temp-adjusted RMS & kurtosis).
  - Candidate 1: Gradient Boosting (LightGBM / XGBoost / HistGradientBoosting) on engineered features.
  - Candidate 2: TinyML (e.g., compact MLP / 1D-CNN quantized to int8 via TFLite Micro) — **only** deployed to ESP32 if it measurably outperforms GBDT/thresholds and fits within ESP32 RAM/flash/latency budgets.

## 4. Dispensing Control & Safety State Machine
- **States:** `IDLE` -> `MONITORING` -> `DOSING` -> `SOAK_VERIFY` -> `COOLDOWN` | `FAULT_LOCKOUT`
- **Controlled Dosing:**
  - Dispense a small calibrated dose (e.g., `0.1–0.2 mL`), then enter `SOAK_VERIFY` (wait `60–180 s` for lubricant distribution).
  - Verify response: friction-band vibration and temperature delta should trend downward.
  - If no improvement after `N` (e.g., 2) doses, classify as `MECHANICAL_DAMAGE` or `BLOCKED_LINE`, raise alert, and **lock out** further dosing.
- **Hard Limits:**
  - Max dose per event (e.g., `0.3 mL`).
  - Max total lubricant per 24h (e.g., `2.0 mL`).
  - Minimum cooldown between doses (e.g., `15 min` unless overridden).
- **Fault Detection:**
  - **Empty Reservoir:** Level sensor below minimum threshold.
  - **Blocked Line:** Inline pressure spike or zero flow during pump-on.
  - **Leak:** Reservoir level drops faster than commanded dispense volume, or no pressure rise when expected.
  - **Pump Failure:** Pump current/tachometer mismatch when commanded ON.
  - **Any Fault / E-Stop / Watchdog:** Immediate `PUMP_OFF`, latching `FAULT_LOCKOUT` until manual reset.
