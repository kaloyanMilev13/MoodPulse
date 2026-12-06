//the .ino file gets this include for free, but .cpp files dont, so every .cpp has to include it to use millis(), Serial and so on
#include <Arduino.h>
#include <Wire.h>

#include <MAX30105.h>
#include "heartRate.h" //algorithm library for checkForBeat()

#include "config.h"
#include "heart_sensor.h"

//static means only this file can see them, so nobody else can change them by accident
static MAX30105 particleSensor;
static bool sensorReady = false;

//median of the last N accepted beats, one wrong beat can't move it
static float bpmHistory[BPM_MEDIAN_SIZE];
static uint8_t bpmCount = 0;
static uint8_t bpmIdx = 0;
static unsigned long lastGoodBeatTime = 0;

bool initHeartSensor() {
  //MAX30102 Init and Start
  //Wire.begin() is not here, it is in setup() because the i2c bus belongs to the whole project and not only to this sensor
  if (particleSensor.begin(Wire, I2C_SPEED_FAST) == false) {
    return false;
  }

  //particleSensor.setup();
  particleSensor.setup(0x2F, 4, 2, 400, 411, 4096); //red + IR mode 
  sensorReady = true;
  return true;
}

bool heartSensorReady() {
  return sensorReady;
}


static float medianBpm() {
  float tmp[BPM_MEDIAN_SIZE];
  for (uint8_t i = 0; i < bpmCount; i++) tmp[i] = bpmHistory[i];
  for (uint8_t i = 1; i < bpmCount; i++) { //small insertion sort
    float v = tmp[i];
    int j = i - 1;
    while (j >= 0 && tmp[j] > v) { tmp[j + 1] = tmp[j]; j--; }
    tmp[j + 1] = v;
  }
  return tmp[bpmCount / 2];
}

void getHeart(HeartMeasurements *heart_mes) {

  static float beatsPerMinute = 40;

#if SIMULATE_SENSOR
  if (beatsPerMinute >= 180) {
    beatsPerMinute = 40;
  }
  beatsPerMinute++;
  if (beatsPerMinute <= 255 && beatsPerMinute > 0) {
    heart_mes->beatsPerMinute = beatsPerMinute;
  }
#else
  if (!sensorReady) return;

  heart_mes->irValue = particleSensor.getIR();
  heart_mes->redValue = particleSensor.getRed();

  if (heart_mes->irValue < POOR_CONTACT_IR_THRESHOLD) {
    heart_mes->poorContact = true;
    heart_mes->beatsPerMinute = 0;
    heart_mes->lastBeat = 0;
    bpmCount = 0; //forget the history, it belongs to a different contact
    bpmIdx = 0;
    return;
  }
  heart_mes->poorContact = false;

  unsigned long now = millis();

  if (checkForBeat(heart_mes->irValue)) {
    unsigned long delta = now - heart_mes->lastBeat;

    if (heart_mes->lastBeat != 0 && delta >= MIN_BEAT_MS && delta <= MAX_BEAT_MS) {
      bpmHistory[bpmIdx] = 60000.0f / delta;
      bpmIdx = (bpmIdx + 1) % BPM_MEDIAN_SIZE;
      if (bpmCount < BPM_MEDIAN_SIZE) bpmCount++;

      heart_mes->beatsPerMinute = medianBpm();
      lastGoodBeatTime = now;
    }
    //always update, so the next gap is measured from the latest beat
    heart_mes->lastBeat = now;
  }

  //no good beat for a while -> report 0 (the backend discards it) instead of a stale value
  if (lastGoodBeatTime != 0 && now - lastGoodBeatTime > BPM_HOLD_MS) {
    heart_mes->beatsPerMinute = 0;
    bpmCount = 0;
    bpmIdx = 0;
  }
#endif
}
