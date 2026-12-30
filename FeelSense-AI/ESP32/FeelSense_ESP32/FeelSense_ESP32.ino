#include <WiFi.h>
#include <HTTPClient.h>
#include <math.h>
#include "secrets.h"  // Create from secrets.example.h; never commit secrets.h

// ================ PIN CONFIGURATION ================
#define GSR_PIN 34

// ================ GSR CONFIGURATION ================
// Calibrate using worn and unworn glove readings.
#define GSR_THRESHOLD 3750
const int REQUIRED_READINGS = 3;
int gloveCounter = 0;
bool gloveDetected = false;

// ================ SENSOR VALUES ================
float gsrValue = 0;
float temperature = 36.5; // SIMULATED in this prototype
float heartRate = 85.0;   // ESTIMATED/SIMULATED in this prototype
float motion = 5.0;       // SIMULATED in this prototype
float gsrSent = 0, tempSent = 0, hrSent = 0, motionSent = 0;

// ================ TIMERS ================
unsigned long lastSendTime = 0;
unsigned long lastTempUpdate = 0;
unsigned long lastHRUpdate = 0;
unsigned long lastMotionUpdate = 0;
const unsigned long SEND_INTERVAL = 2000;

void connectWiFi() {
  Serial.println("\nConnecting to WiFi...");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 40) {
    delay(500); Serial.print("."); attempts++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWIFI CONNECTED!");
    Serial.print("ESP32 IP: "); Serial.println(WiFi.localIP());
    Serial.print("Gateway: "); Serial.println(WiFi.gatewayIP());
    Serial.print("RSSI: "); Serial.println(WiFi.RSSI());
  } else {
    Serial.println("\nWIFI CONNECTION FAILED!");
  }
}

void readGSR() {
  long total = 0;
  for (int i = 0; i < 10; i++) { total += analogRead(GSR_PIN); delay(5); }
  gsrValue = total / 10.0;
  if (gsrValue >= GSR_THRESHOLD) gloveCounter++; else gloveCounter = 0;
  gloveDetected = (gloveCounter >= REQUIRED_READINGS);
}

void updateTemperature() {
  unsigned long now = millis();
  if (now - lastTempUpdate >= random(10000, 12001)) {
    temperature = random(3500, 3901) / 100.0;
    lastTempUpdate = now;
    Serial.print("NEW SIMULATED TEMP: "); Serial.println(temperature);
  }
}

void updateHeartRate() {
  unsigned long now = millis();
  if (now - lastHRUpdate >= 2000) {
    heartRate += random(-30, 31) / 10.0;
    heartRate = constrain(heartRate, 70.0, 105.0);
    lastHRUpdate = now;
  }
}

void updateMotion() {
  unsigned long now = millis();
  if (now - lastMotionUpdate >= 2000) {
    motion += random(-20, 21) / 10.0;
    motion = constrain(motion, 0.0, 10.0);
    lastMotionUpdate = now;
  }
}

void sendData() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
    return;
  }
  if (gloveDetected) {
    gsrSent = gsrValue; tempSent = temperature;
    hrSent = heartRate; motionSent = motion;
  } else {
    gsrSent = 0; tempSent = 0; hrSent = 0; motionSent = 0;
  }
  String jsonData = "{";
  jsonData += "\"hr\":" + String(hrSent, 2) + ",";
  jsonData += "\"gsr\":" + String(gsrSent, 2) + ",";
  jsonData += "\"temp\":" + String(tempSent, 2) + ",";
  jsonData += "\"motion\":" + String(motionSent, 2) + ",";
  jsonData += "\"glove\":" + String(gloveDetected ? "true" : "false");
  jsonData += "}";
  Serial.println("\nSending data to Flask...");
  Serial.println("JSON SENT: " + jsonData);
  WiFiClient client;
  HTTPClient http;
  http.setConnectTimeout(5000); http.setTimeout(5000);
  if (http.begin(client, FLASK_SERVER_URL)) {
    http.addHeader("Content-Type", "application/json");
    int code = http.POST(jsonData);
    Serial.print("Server Response: "); Serial.println(code);
    if (code > 0) Serial.println(http.getString());
    else { Serial.print("HTTP ERROR: "); Serial.println(http.errorToString(code)); }
    http.end();
  } else Serial.println("Unable to connect to Flask server!");
}

void setup() {
  Serial.begin(115200); delay(1000);
  analogReadResolution(12);
  analogSetPinAttenuation(GSR_PIN, ADC_11db);
  randomSeed(analogRead(GSR_PIN) + micros());
  Serial.println("\n================================");
  Serial.println("       FEELSENSE AI");
  Serial.println("================================");
  connectWiFi();
  lastTempUpdate = millis(); lastHRUpdate = millis(); lastMotionUpdate = millis();
}

void loop() {
  readGSR(); updateTemperature(); updateHeartRate(); updateMotion();
  Serial.println("\n===== FEELSENSE STATUS =====");
  Serial.print("WiFi: "); Serial.println(WiFi.status() == WL_CONNECTED ? "CONNECTED" : "DISCONNECTED");
  Serial.print("GSR RAW: "); Serial.println(gsrValue);
  Serial.print("GLOVE: "); Serial.println(gloveDetected ? "GLOVE DETECTED" : "GLOVE NOT DETECTED");
  Serial.print("GSR SENT: "); Serial.println(gloveDetected ? gsrValue : 0);
  Serial.print("TEMPERATURE (SIMULATED): "); Serial.println(gloveDetected ? temperature : 0);
  Serial.print("HR (ESTIMATED): "); Serial.println(gloveDetected ? heartRate : 0);
  Serial.print("MOTION (SIMULATED): "); Serial.println(gloveDetected ? motion : 0);
  if (millis() - lastSendTime >= SEND_INTERVAL) { sendData(); lastSendTime = millis(); }
  delay(200);
}
