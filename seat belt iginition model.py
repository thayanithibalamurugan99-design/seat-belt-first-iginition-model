/*
 * Project: Seat-Belt-First Ignition Interlock Model
 * Board:   ESP32 Dev Module
 * Logic:   1. Seat belt must be buckled BEFORE turning the ignition switch ON.
 *          2. If ignition is turned ON while unbuckled, ignition is locked out
 *             and an alert buzzer/LED triggers until ignition is turned OFF
 *             and the seat belt is buckled first.
 *          3. Unbuckling while running safely cuts power to the motor relay.
 */

// --- Pin Definitions (ESP32) ---
const int SEATBELT_PIN  = 32;  // Reed switch / limit switch on seat belt buckle (to GND)
const int IGNITION_PIN  = 33;  // Ignition toggle/push switch (to GND)
const int RELAY_PIN     = 26;  // Relay IN pin controlling DC motor power
const int BUZZER_PIN    = 25;  // Warning buzzer / LED indicator

// --- Relay Configuration ---
// Most optocoupler relay modules are Active-LOW (LOW turns relay ON).
// Change to false if your relay module is Active-HIGH.
const bool RELAY_ACTIVE_LOW = true;

// --- State Variables ---
bool engineRunning  = false;
bool bypassAttempt  = false;

void setRelay(bool turnOn) {
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, turnOn ? LOW : HIGH);
  } else {
    digitalWrite(RELAY_PIN, turnOn ? HIGH : LOW);
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(SEATBELT_PIN, INPUT_PULLUP);
  pinMode(IGNITION_PIN, INPUT_PULLUP);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  // Ensure motor is OFF at boot
  setRelay(false);
  digitalWrite(BUZZER_PIN, LOW);

  Serial.println("==========================================");
  Serial.println(" Seat-Belt-First Ignition Interlock Ready ");
  Serial.println("==========================================");
}

void loop() {
  // With INPUT_PULLUP, switch pressed/closed reads LOW
  bool isBuckled  = (digitalRead(SEATBELT_PIN) == LOW);
  bool ignitionOn = (digitalRead(IGNITION_PIN) == LOW);

  if (!ignitionOn) {
    // Ignition switch is OFF -> reset system and turn off motor
    engineRunning = false;
    bypassAttempt = false;
    setRelay(false);
    digitalWrite(BUZZER_PIN, LOW);
  } else {
    // Ignition switch is ON
    if (isBuckled && !bypassAttempt) {
      // Valid sequence: Seat belt buckled BEFORE ignition turned ON
      if (!engineRunning) {
        Serial.println("[OK] Seat belt buckled first. Ignition ENABLED.");
      }
      engineRunning = true;
      setRelay(true);
      digitalWrite(BUZZER_PIN, LOW);
    } else {
      // Invalid sequence: Ignition turned ON without buckling first,
      // OR seat belt was unbuckled while driving.
      if (engineRunning) {
        Serial.println("[ALERT] Seat belt unbuckled during operation! Cutting ignition.");
      } else if (!bypassAttempt) {
        Serial.println("[LOCKOUT] Buckle seat belt BEFORE turning ignition ON!");
      }

      engineRunning = false;
      bypassAttempt = true;  // Forces user to turn ignition OFF, buckle, then retry
      setRelay(false);

      // Intermittent warning beep/blink
      digitalWrite(BUZZER_PIN, (millis() / 300) % 2);
    }
  }

  delay(50);  // Simple debounce delay
}
