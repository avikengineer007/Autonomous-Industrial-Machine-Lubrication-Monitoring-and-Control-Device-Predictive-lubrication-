# Stage 1: Hazard Analysis & FMEA

> **Scope:** Benchtop prototype with guarded moving parts. Not for production machinery.

| ID | Subsystem | Hazard / Failure Mode | Cause | Effect | Severity (1-5) | Likelihood (1-5) | Mitigation & Safety Interlock |
|---|---|---|---|---|---|---|---|
| H1 | Mechanical | Entanglement / pinch from rotating shaft & coupling | Exposed rotating parts during operation | Personal injury | 5 | 2 | Full **clear polycarbonate guard** enclosing shaft, bearings, and coupling; interlock switch cuts motor power if guard opens. |
| H2 | Mechanical | Bearing seizure / overheating | Starvation, excessive load, or mechanical damage | Smoke, part failure, fire risk | 4 | 2 | Thermal cutoff on bearing housing (`> 85 °C` -> motor & pump OFF); motor overcurrent trip; **no dosing** on mechanical damage. |
| H3 | Fluidic | Over-lubrication (churning, seal blowout, mess) | False-positive prediction or stuck-ON pump | Bearing overheating, slip hazard on bench | 3 | 3 | **Hard limits** per dose (`0.3 mL`) & per day (`2.0 mL`); `SOAK_VERIFY` wait; hardware watchdog; drip tray under rig. |
| H4 | Fluidic | Blocked lubrication line | Dried grease/oil, kinked tube, clogged nozzle | Pump overpressure, tube burst, starved bearing | 3 | 3 | Inline pressure/flow check; timeout on pump run; `FAULT_LOCKOUT` + alert on block detection. |
| H5 | Fluidic | Lubricant leak | Loose fitting, cracked tubing | Slip hazard, reservoir depletion | 2 | 3 | Leak detection (level vs. commanded volume); secondary containment drip tray; chemical-resistant PTFE/silicone tubing. |
| H6 | Fluidic | Empty reservoir | Unmonitored depletion | Dry running, pump cavitation/damage | 3 | 4 | Low-level float/capacitive sensor; inhibit pump & raise `EMPTY_RESERVOIR` alert before air ingestion. |
| H7 | Electrical | ESP32 hang / brownout while pump is ON | Firmware bug, EMI from motor, power dip | Continuous uncontrolled pumping | 4 | 2 | **Hardware watchdog** + pull-down resistor on pump MOSFET gate (defaults **OFF**); flyback diode on pump & motor. |
| H8 | Electrical | Short circuit / overcurrent | Wiring fault, stalled motor | Component damage, fire risk | 4 | 2 | Inline fuse on 12V/24V rail; current-limited bench power supply; physical **E-Stop** button cutting actuator power. |
| H9 | ML / Control | Misclassifying mechanical damage as dry friction | Model error or sensor drift | Repeated dosing into damaged bearing | 3 | 3 | Post-dose `SOAK_VERIFY` check: if vibration/temp does not improve after 2 doses, latch `MAINTENANCE_ALERT` and lock out pump. |
