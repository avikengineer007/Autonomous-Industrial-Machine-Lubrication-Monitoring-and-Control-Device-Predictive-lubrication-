# Stage 1: Parts List (Bill of Materials)

> **Note:** Prices are approximate USD estimates for benchtop prototyping.

| Category | Component | Suggested Spec / Model | Qty | Purpose | Est. Cost (USD) |
|---|---|---|---|---|---|
| **Compute** | Microcontroller | ESP32-DevKitC (Wi-Fi/BLE, dual-core, TWDT) | 1 | Sensor acquisition, edge features, pump control | \$10 |
| **Sensing** | 3-Axis Accelerometer | ADXL345 or ICM-42688-P (SPI, >= 3.2 kHz ODR) | 1 | High-frequency bearing vibration | \$8–15 |
| **Sensing** | Bearing Temp Sensor | DS18B20 (TO-92/probe) or MAX31865 + PT100 | 1 | Bearing outer-race temperature | \$5–12 |
| **Sensing** | Ambient Temp Sensor | BME280 or DHT22 | 1 | Ambient temperature compensation | \$5 |
| **Sensing** | Motor Current Sensor | INA219 (I2C) or ACS712-05B | 1 | Motor load/torque & stall detection | \$4 |
| **Sensing** | Shaft Speed Sensor | Hall-effect sensor (A3144) + magnet | 1 | RPM measurement (1 PPR) | \$3 |
| **Sensing** | Reservoir Level Sensor | Non-contact capacitive or mini float switch | 1 | Empty reservoir & leak detection | \$6 |
| **Sensing** | Inline Flow / Pressure | Micro pressure transducer or optical drop sensor | 1 | Blocked line & pump verification | \$12 |
| **Actuation** | Lubricant Pump | 12V Micro Peristaltic Pump (low-flow, ~1–10 mL/min) | 1 | Controlled micro-dosing | \$18 |
| **Actuation** | Pump Driver | Logic-level N-MOSFET (IRLZ44N) + flyback diode + 10k pull-down | 1 | Safe PWM/ON-OFF pump control | \$3 |
| **Rig** | Drive Motor + Controller | 12V/24V DC Gearmotor (500–1500 RPM) + PWM controller | 1 | Variable-speed shaft drive | \$25 |
| **Rig** | Bearings & Shaft | 2x Pillow block bearings (e.g., UCP202 / 608ZZ) + 8–15 mm steel shaft + coupling | 1 set | Test & support bearings | \$25 |
| **Rig** | Safety Guard & Tray | Clear polycarbonate sheet enclosure + aluminum drip tray | 1 | Guarded moving parts & spill containment | \$20 |
| **Safety** | E-Stop & Manual Override | Latching E-Stop mushroom button + momentary manual prime/stop | 1 set | Hardware power cut & manual control | \$10 |
| **Power** | Bench Power Supply | 12V 5A DC supply + 5V/3.3V buck converter | 1 | Isolated logic & actuator power | \$18 |
| **Total** | | | | | **~\$172–186** |
