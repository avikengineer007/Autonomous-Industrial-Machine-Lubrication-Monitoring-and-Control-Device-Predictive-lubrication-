/*
 * ESP32 Autonomous Lubrication Monitoring & Control Node (Stage 3 Firmware)
 * Benchtop prototype only - guarded moving parts required.
 */

#include <Arduino.h>
#include <esp_task_wdt.h>

#define PIN_PUMP_MOSFET 25
#define PIN_ESTOP       26
#define PIN_TACH_HALL   27
#define PIN_TEMP_BEAR   34
#define PIN_TEMP_AMB    35
#define PIN_CURR_SENSE  32
#define PIN_RES_LEVEL   33
#define PIN_LINE_PRESS  39

#define WDT_TIMEOUT_SEC 5
#define MAX_DOSE_ML     0.30f
#define MAX_DAILY_ML    2.00f
#define PUMP_ML_PER_SEC 0.05f  // Calibrated flow rate

volatile bool estop_triggered = false;
bool fault_lockout = false;
float daily_dosed_ml = 0.0f;

void IRAM_ATTR isr_estop() {
  estop_triggered = true;
  digitalWrite(PIN_PUMP_MOSFET, LOW);
}

void pump_off() {
  digitalWrite(PIN_PUMP_MOSFET, LOW);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PUMP_MOSFET, OUTPUT);
  pump_off();  // Safe default

  pinMode(PIN_ESTOP, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ESTOP), isr_estop, FALLING);

  esp_task_wdt_init(WDT_TIMEOUT_SEC, true);
  esp_task_wdt_add(NULL);
}

void handle_command(const String& cmd) {
  if (cmd == "STOP") {
    pump_off();
    fault_lockout = true;
    Serial.println("{\"ack\":\"STOP\",\"fault_lockout\":true}");
    return;
  }
  if (cmd == "RESET_FAULT" && !estop_triggered && digitalRead(PIN_ESTOP) == HIGH) {
    fault_lockout = false;
    Serial.println("{\"ack\":\"RESET_FAULT\",\"fault_lockout\":false}");
    return;
  }
  if (cmd.startsWith("DOSE:")) {
    if (estop_triggered || fault_lockout) {
      pump_off();
      Serial.println("{\"ack\":\"DOSE_DENIED\",\"reason\":\"FAULT_LOCKOUT\"}");
      return;
    }
    float req_ml = cmd.substring(5).toFloat();
    if (req_ml <= 0.0f || req_ml > MAX_DOSE_ML || (daily_dosed_ml + req_ml) > MAX_DAILY_ML) {
      Serial.println("{\"ack\":\"DOSE_DENIED\",\"reason\":\"LIMIT_EXCEEDED\"}");
      return;
    }
    unsigned long duration_ms = (unsigned long)((req_ml / PUMP_ML_PER_SEC) * 1000.0f);
    digitalWrite(PIN_PUMP_MOSFET, HIGH);
    unsigned long t0 = millis();
    while (millis() - t0 < duration_ms) {
      esp_task_wdt_reset();
      if (estop_triggered || digitalRead(PIN_ESTOP) == LOW) {
        pump_off();
        fault_lockout = true;
        Serial.println("{\"ack\":\"DOSE_ABORTED\",\"reason\":\"ESTOP\"}");
        return;
      }
      delay(10);
    }
    pump_off();
    daily_dosed_ml += req_ml;
    Serial.printf("{\"ack\":\"DOSE_OK\",\"dosed_ml\":%.3f,\"daily_ml\":%.3f}\n", req_ml, daily_dosed_ml);
  }
}

void loop() {
  esp_task_wdt_reset();

  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    handle_command(cmd);
  }

  // Simulated/placeholder ADC reads for benchtop telemetry
  float bear_temp = 24.0f + (analogRead(PIN_TEMP_BEAR) / 4095.0f) * 40.0f;
  float amb_temp  = 22.0f + (analogRead(PIN_TEMP_AMB)  / 4095.0f) * 15.0f;
  float current_a = (analogRead(PIN_CURR_SENSE) / 4095.0f) * 5.0f;
  float res_pct   = (analogRead(PIN_RES_LEVEL)  / 4095.0f) * 100.0f;

  Serial.printf(
    "{\"ts_ms\":%lu,\"bearing_temp_c\":%.2f,\"ambient_temp_c\":%.2f,\"motor_current_a\":%.2f,\"reservoir_pct\":%.1f,\"estop\":%s,\"fault_lockout\":%s}\n",
    millis(), bear_temp, amb_temp, current_a, res_pct,
    estop_triggered ? "true" : "false",
    fault_lockout ? "true" : "false"
  );

  delay(1000);
}
