#ifndef ZIGBEE_MODE_ED
#error "请在 Tools -> Zigbee Mode 中选择 Zigbee End Device (ZED)!"
#endif

// Zigbee latency test firmware for ESP32-C6.
//
// Exposes a simple On/Off "light" endpoint for Home Assistant ZHA.
// Use it for RTT-style latency tests by toggling ON/OFF from HA.
//
// Pairing tips:
// - In Home Assistant: Settings -> Devices & services -> ZHA -> Add device
// - Power-cycle/reset this ESP32-C6 right after clicking Add device
// - If you previously paired this board, the Zigbee NVS may keep old network info.
//   Hold BOOT for ~3 seconds to factory reset Zigbee data (then it will reboot).
//
// NOTE: Zigbee requires the correct Arduino menu options:
// - Tools -> Zigbee Mode: Zigbee End Device (ZED)
// - Tools -> Partition Scheme: a Zigbee partition scheme (contains the word "Zigbee")

#include <Arduino.h>
#include "Zigbee.h"

/* Endpoint number (1-254) */
#define ZIGBEE_LIGHT_ENDPOINT 10

#ifndef LED_PIN
  #if defined(RGB_BUILTIN)
    #define LED_PIN RGB_BUILTIN
  #elif defined(LED_BUILTIN)
    #define LED_PIN LED_BUILTIN
  #else
    #define LED_PIN 8
  #endif
#endif

#if defined(BOOT_PIN)
static const uint8_t kButtonPin = BOOT_PIN;
#else
static const uint8_t kButtonPin = 255;
#endif

ZigbeeLight zbLight(ZIGBEE_LIGHT_ENDPOINT);

static void setLed(bool value) {
  digitalWrite(LED_PIN, value ? HIGH : LOW);
}

static void onLightChange(bool state) {
  setLed(state);
  Serial.printf("OnOff -> %s\r\n", state ? "ON" : "OFF");
}

static void checkFactoryResetButton() {
  if (kButtonPin == 255) {
    return;
  }
  if (digitalRead(kButtonPin) != LOW) {
    return;
  }

  // debounce
  delay(100);
  const uint32_t startMs = millis();
  while (digitalRead(kButtonPin) == LOW) {
    delay(50);
    if (millis() - startMs > 3000) {
      Serial.println("Resetting Zigbee to factory and rebooting in 1s...");
      Serial.flush();
      delay(1000);
      Zigbee.factoryReset();
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(800);

  pinMode(LED_PIN, OUTPUT);
  setLed(false);

  if (kButtonPin != 255) {
    pinMode(kButtonPin, INPUT_PULLUP);
  }

  Serial.println("\r\n--- ESP32-C6 Zigbee RTT Device (ZHA Light) ---");
  if (kButtonPin != 255) {
    Serial.println("Tip: Hold BOOT for ~3s to factory reset Zigbee.");
  }

  zbLight.setManufacturerAndModel("OnBroadLight", "ESP32C6_ZHA_On_Broad_Light");
  zbLight.onLightChange(onLightChange);

  Serial.println("Adding ZigbeeLight endpoint...");
  Zigbee.addEndpoint(&zbLight);

  Serial.println("Starting Zigbee stack...");
  if (!Zigbee.begin()) {
    Serial.println("Zigbee failed to start! (Zigbee.begin() returned false)");
    Serial.println("Check Arduino menu: Tools->Zigbee Mode + Tools->Partition Scheme (Zigbee)");
    Serial.println("Firmware will stop here to keep logs visible.");
    Serial.flush();
    while (true) {
      delay(1000);
    }
  }

  Serial.println("Connecting to network (open ZHA 'Add device' now)...");
  while (!Zigbee.connected()) {
    Serial.print(".");
    checkFactoryResetButton();
    delay(100);
  }
  Serial.println();
  Serial.println("Zigbee connected.");
}

void loop() {
  // Factory reset (optional)
  checkFactoryResetButton();

  // Keep loop lightweight
  delay(100);
}
