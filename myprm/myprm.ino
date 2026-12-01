#include "myLEDMatrix.h"
#include "myPulse.h"
#include "myServer.h"

uint8_t pulseRate = 0;

void setup() {
  Serial.begin(9600);
  initLEDMatrix();
  initServer();
}

void loop() {
  pulseRate = rate();
  updateDisplay((int)pulseRate);
  handleClientRequest((double)pulseRate);
}
