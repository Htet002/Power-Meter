#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <INA226_WE.h>
#include <Wire.h>

namespace {

constexpr uint8_t SDA_PIN = 4;
constexpr uint8_t SCL_PIN = 5;
constexpr uint8_t INA226_ADDRESS = 0x40;
constexpr uint8_t OLED_ADDRESS = 0x3C;
constexpr uint8_t OLED_WIDTH = 128;
constexpr uint8_t OLED_HEIGHT = 64;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t SAMPLE_INTERVAL_MS = 1000;

// Set these to the shunt fitted to your INA226 module and your expected range.
constexpr float SHUNT_RESISTOR_OHMS = 0.01f;
constexpr float MAX_EXPECTED_CURRENT_A = 5.0f;

INA226_WE ina226(INA226_ADDRESS);
Adafruit_SSD1306 display(OLED_WIDTH, OLED_HEIGHT, &Wire, -1);
bool displayReady = false;
uint32_t lastSampleMs = 0;
float energyWh = 0.0f;

void showStatus(const __FlashStringHelper *message) {
  if (!displayReady) {
    return;
  }
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(F("Power Meter"));
  display.println(message);
  display.display();
}

void displayReading(float voltageV, float currentMA, float powerMW) {
  if (!displayReady) {
    return;
  }

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(F("ESP32-C3 Power Meter"));
  display.print(F("Voltage: "));
  display.print(voltageV, 3);
  display.println(F(" V"));
  display.print(F("Current: "));
  display.print(currentMA, 1);
  display.println(F(" mA"));
  display.print(F("Power:   "));
  display.print(powerMW / 1000.0f, 3);
  display.println(F(" W"));
  display.print(F("Energy:  "));
  display.print(energyWh, 5);
  display.println(F(" Wh"));
  display.display();
}

void emitReading(uint32_t uptimeMs, float voltageV, float currentMA,
                 float powerMW) {
  Serial.printf("DATA,%lu,%.3f,%.3f,%.3f,%.6f\n",
                static_cast<unsigned long>(uptimeMs), voltageV, currentMA,
                powerMW, energyWh);
}

}  // namespace

void setup() {
  Serial.begin(SERIAL_BAUD);
  Wire.begin(SDA_PIN, SCL_PIN);

  displayReady = display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDRESS);
  if (!displayReady) {
    Serial.println(F("ERROR,SSD1306 not detected; check wiring and address"));
  }
  showStatus(F("Starting..."));

  if (!ina226.init()) {
    Serial.println(F("ERROR,INA226 not detected; check wiring and address"));
    showStatus(F("INA226 not found"));
    while (true) {
      delay(1000);
    }
  }

  ina226.setResistorRange(SHUNT_RESISTOR_OHMS, MAX_EXPECTED_CURRENT_A);
  ina226.waitUntilConversionCompleted();
  lastSampleMs = millis();
  Serial.println(F("# Power meter ready; records use the DATA CSV format"));
}

void loop() {
  const uint32_t now = millis();
  const uint32_t elapsedMs = now - lastSampleMs;
  if (elapsedMs < SAMPLE_INTERVAL_MS) {
    delay(10);
    return;
  }
  lastSampleMs = now;

  ina226.readAndClearFlags();
  const float voltageV = ina226.getBusVoltage_V();
  const float currentMA = ina226.getCurrent_mA();
  const float powerMW = ina226.getBusPower();

  if (ina226.overflow) {
    Serial.println(F("ERROR,INA226 overflow; check shunt and current range"));
    showStatus(F("Sensor overflow"));
    return;
  }

  if (powerMW > 0.0f) {
    energyWh += powerMW * static_cast<float>(elapsedMs) / 3600000000.0f;
  }

  displayReading(voltageV, currentMA, powerMW);
  emitReading(now, voltageV, currentMA, powerMW);
}
