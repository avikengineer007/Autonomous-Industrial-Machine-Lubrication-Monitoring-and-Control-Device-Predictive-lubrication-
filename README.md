# Autonomous Industrial Machine Lubrication Monitoring and Control Device

> **Scope & Safety Notice:** This project is a **benchtop prototype only**, designed with guarded moving parts. It is **not** intended for use on production machinery without proper industrial validation, certification, and safety-rated hardware.

## Overview
An edge-intelligent mechatronic system that monitors a motor-driven bearing rig using vibration, temperature, motor current, and reservoir level sensors, separates **lubrication starvation** from **mechanical bearing damage**, predicts **Time-to-Lubrication (TTL)**, and dispenses calibrated micro-doses of lubricant via a controlled pump with strict safety interlocks.

## Project Stages
1. **Stage 1 (Current):** Design document, hazard analysis, and parts list
2. **Stage 2:** Physics-informed simulator and baseline controllers (fixed schedule, threshold)
3. **Stage 3:** ESP32 sensor firmware and data collection pipeline
4. **Stage 4:** Prediction models (Gradient Boosting vs. baselines, optional TinyML evaluation)
5. **Stage 5:** Pump calibration and safe dosing control state machine
6. **Stage 6:** Python dashboard, benchtop rig tests, and final evaluation report

## Documentation (Stage 1)
- [Design Document](docs/01_design_document.md)
- [Hazard Analysis (FMEA)](docs/02_hazard_analysis.md)
- [Parts List (BOM)](docs/03_parts_list.md)
