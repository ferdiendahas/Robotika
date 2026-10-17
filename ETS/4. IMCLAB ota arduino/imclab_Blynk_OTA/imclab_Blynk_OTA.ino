/******************************************************************************
 * iMCLab + ESP32 + Blynk.Edgent (provisioning WiFi + OTA via Blynk.Air)
 *
 * Dasar: contoh resmi Blynk "Edgent_ESP32" (file BlynkEdgent.h, BlynkState.h,
 * ConfigMode.h, ConfigStore.h, Console.h, Indicator.h, OTA.h, ResetButton.h,
 * dan Settings.h disalin apa adanya dari contoh Blynk library 1.3.2 dan
 * diletakkan satu folder dengan sketch ini). Logika iMCLab (motor, RPM, PWM)
 * sama dengan imclab_Blynk.ino.
 *
 * Perbedaan dengan modul 3:
 *   - Tidak ada SSID/password/token di kode. WiFi dan token diisi lewat
 *     provisioning dari aplikasi Blynk (Add new device -> Find devices nearby).
 *   - BlynkEdgent.run() menggantikan Blynk.run().
 *   - BLYNK_FIRMWARE_VERSION dipakai Blynk.Air untuk OTA. Naikkan versi ini
 *     setiap membuat binary baru yang akan dikirim lewat OTA.
 *   - LED GPIO 2 tidak dipakai sebagai indikator Edgent pada konfigurasi
 *     ESP32 Dev Module, dan kanal PWM motor memakai kanal 4 (core 2.x).
 *
 * Datastream (sama dengan modul 3):
 *   V0 RPM | V1 PWM aktual | V2 PWM slider | V3 Switch ON/OFF
 *
 * Arduino IDE: Board "ESP32 Dev Module", Tools -> Partition Scheme ->
 * "RainMaker 4MB" (atau skema lain yang mempunyai OTA).
 * Library: Blynk (tidak perlu library tambahan).
 ******************************************************************************/

#define BLYNK_TEMPLATE_ID   "TMPL6ThEvq6GT"
#define BLYNK_TEMPLATE_NAME "IMCLabTest"

/* Versi firmware (dipakai untuk OTA). Ubah ke 0.2.0, 0.3.0, ... pada update berikutnya */
#define BLYNK_FIRMWARE_VERSION "0.1.0"

#define BLYNK_PRINT Serial

#include <Arduino.h>
#define APP_DEBUG
#define USE_ESP32_DEV_MODULE      // konfigurasi board di Settings.h

#include "BlynkEdgent.h"

// ---- Pin motor dan encoder ----
const int motor1Pin1 = 27;
const int motor1Pin2 = 26;
const int enable1Pin = 12;
const byte pin_rpm   = 13;

// ---- Sensor RPM ----
const int HOLES = 2;
volatile unsigned int rev = 0;
volatile unsigned long lastPulseTime = 0;
const unsigned long DEBOUNCE_US = 500;
float rpm = 0.0;
unsigned long old_time = 0;

// ---- PWM ----
const int freq = 30000;
const int pwmChannel = 4;     // core 2.x; kanal 0 dibiarkan untuk indikator Edgent
const int resolution = 8;
int dutyCycle = 200;
const int DUTY_MIN = 0;
const int DUTY_MAX = 255;

BlynkTimer timer;

void pwmSetup()
{
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(enable1Pin, freq, resolution);
#else
  ledcSetup(pwmChannel, freq, resolution);
  ledcAttachPin(enable1Pin, pwmChannel);
#endif
}

void pwmWrite(int duty)
{
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(enable1Pin, duty);
#else
  ledcWrite(pwmChannel, duty);
#endif
}

void IRAM_ATTR isr()
{
  unsigned long now = micros();
  if (now - lastPulseTime > DEBOUNCE_US)
  {
    rev++;
    lastPulseTime = now;
  }
}

void hitungRPM()
{
  unsigned long cur_time = millis();
  if (cur_time - old_time >= 1000)
  {
    detachInterrupt(digitalPinToInterrupt(pin_rpm));
    rpm = ((float)rev / (float)HOLES) * 60.0;
    rev = 0;
    attachInterrupt(digitalPinToInterrupt(pin_rpm), isr, FALLING);
    old_time = millis();
  }
}

void applyMotor()
{
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(dutyCycle);

  Blynk.virtualWrite(V1, dutyCycle);
  Blynk.virtualWrite(V2, dutyCycle);
  Blynk.virtualWrite(V3, dutyCycle > 0);
}

void kirimKeBlynk()
{
  Blynk.virtualWrite(V0, rpm);
  Blynk.virtualWrite(V1, dutyCycle);
  Blynk.virtualWrite(V2, dutyCycle);
  Blynk.virtualWrite(V3, dutyCycle > 0);
}

BLYNK_CONNECTED()
{
  Blynk.syncVirtual(V2);
  Blynk.syncVirtual(V3);
}

BLYNK_WRITE(V2)
{
  dutyCycle = constrain(param.asInt(), DUTY_MIN, DUTY_MAX);
  applyMotor();
  Serial.print("PWM dari Blynk = ");
  Serial.println(dutyCycle);
}

BLYNK_WRITE(V3)
{
  bool on = param.asInt();
  if (on) { if (dutyCycle == 0) dutyCycle = 200; }
  else    { dutyCycle = 0; }
  applyMotor();
  Serial.print("Motor ");
  Serial.println(on ? "ON" : "OFF");
}

void setup()
{
  Serial.begin(115200);
  delay(1000);
  Serial.println();
  Serial.print("iMCLab OTA firmware v");
  Serial.println(BLYNK_FIRMWARE_VERSION);

  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(enable1Pin, OUTPUT);
  pinMode(pin_rpm, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(pin_rpm), isr, FALLING);

  pwmSetup();
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(0);                 // motor mati saat start (dan setelah reboot OTA)
  old_time = millis();

  BlynkEdgent.begin();

  timer.setInterval(1000L, kirimKeBlynk);
}

void loop()
{
  BlynkEdgent.run();
  timer.run();
  hitungRPM();
  delay(1);
}
