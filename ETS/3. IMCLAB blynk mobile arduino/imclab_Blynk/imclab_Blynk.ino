/*********************************************************
 * iMCLab + ESP32 + Blynk IoT
 * Monitoring RPM dan kontrol PWM motor DC
 *
 * Versi dirapikan dari imclab_Blynk_kelas.ino (dosen).
 * Logika program TIDAK diubah; perubahan hanya:
 *   - kode yang di-comment dibuang
 *   - SSID/password WiFi dijadikan placeholder
 *   - pembungkus PWM agar kompatibel Arduino-ESP32 core 2.x dan 3.x
 *
 * Datastream Blynk:
 *   V0 = RPM (float, device -> app)
 *   V1 = PWM aktual (int 0-255, device -> app)
 *   V2 = PWM slider (int 0-255, app <-> device)
 *   V3 = Switch ON/OFF (0/1, app <-> device)
 *********************************************************/

#define BLYNK_TEMPLATE_ID   "TMPL6ThEvq6GT"
#define BLYNK_TEMPLATE_NAME "IMCLabTest"
#define BLYNK_AUTH_TOKEN    "ISI_AUTH_TOKEN_DEVICE_KAMU"

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

// ---- Konfigurasi WiFi (isi sendiri) ----
char auth[] = BLYNK_AUTH_TOKEN;
char ssid[] = "nama_wifi";
char pass[] = "password";

// ---- Pin ----
const int ledPin      = 2;
const int motor1Pin1  = 27;
const int motor1Pin2  = 26;
const int enable1Pin  = 12;
const byte pin_rpm    = 13;

// ---- Sensor RPM ----
const int HOLES = 2;                         // jumlah lubang pada piringan encoder
volatile unsigned int rev = 0;
volatile unsigned long lastPulseTime = 0;
const unsigned long DEBOUNCE_US = 500;
float rpm = 0.0;
unsigned long old_time = 0;

// ---- PWM ----
const int freq = 30000;
const int pwmChannel = 0;                    // dipakai pada core 2.x
const int resolution = 8;
int dutyCycle = 200;
const int DUTY_STEP = 10;
const int DUTY_MIN = 0;
const int DUTY_MAX = 255;
bool motorEnable = false;

String inputString = "";
BlynkTimer timer;

// ---- Pembungkus PWM (core 2.x vs 3.x) ----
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

// ---- ISR encoder ----
void IRAM_ATTR isr()
{
  unsigned long now = micros();
  if (now - lastPulseTime > DEBOUNCE_US)
  {
    rev++;
    lastPulseTime = now;
  }
}

// ---- Sinkronisasi setelah (re)connect ----
BLYNK_CONNECTED()
{
  Blynk.syncVirtual(V2);
  Blynk.syncVirtual(V3);
}

// ---- Hitung RPM tiap 1 detik ----
void hitungRPM()
{
  unsigned long cur_time = millis();
  if (cur_time - old_time >= 1000)
  {
    detachInterrupt(digitalPinToInterrupt(pin_rpm));
    float rot_per_sec = (float)rev / (float)HOLES;
    rpm = rot_per_sec * 60.0;
    rev = 0;
    attachInterrupt(digitalPinToInterrupt(pin_rpm), isr, FALLING);
    old_time = millis();
  }
}

// ---- Terapkan PWM ke motor ----
void applyMotor()
{
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(dutyCycle);
  digitalWrite(ledPin, dutyCycle > 0);

  Blynk.virtualWrite(V1, dutyCycle);
  Blynk.virtualWrite(V2, dutyCycle);
  Blynk.virtualWrite(V3, dutyCycle > 0);
}

void tampilkanStatus(const char* aksi)
{
  Serial.print(aksi);
  Serial.print(" | PWM=");
  Serial.print(dutyCycle);
  Serial.print(" | RPM=");
  Serial.println(rpm, 1);
}

// ---- Kirim data periodik ke Blynk ----
void kirimKeBlynk()
{
  Blynk.virtualWrite(V0, rpm);
  Blynk.virtualWrite(V1, dutyCycle);
  Blynk.virtualWrite(V2, dutyCycle);
  Blynk.virtualWrite(V3, dutyCycle > 0);
}

// ---- Slider PWM (V2) ----
BLYNK_WRITE(V2)
{
  dutyCycle = constrain(param.asInt(), DUTY_MIN, DUTY_MAX);
  motorEnable = (dutyCycle > 0);
  applyMotor();
  Serial.print("PWM dari Blynk = ");
  Serial.println(dutyCycle);
}

// ---- Tombol ON/OFF (V3) ----
BLYNK_WRITE(V3)
{
  motorEnable = param.asInt();
  if (motorEnable)
  {
    if (dutyCycle == 0) dutyCycle = 200;
  }
  else
  {
    dutyCycle = 0;
  }
  applyMotor();
  Serial.print("Motor ");
  Serial.println(motorEnable ? "ON" : "OFF");
}

// ---- Perintah dari Serial ----
void prosesPerintah(String cmdStr)
{
  if (cmdStr.startsWith("PWM:"))
  {
    dutyCycle = constrain(cmdStr.substring(4).toInt(), DUTY_MIN, DUTY_MAX);
    motorEnable = (dutyCycle > 0);
    applyMotor();
    tampilkanStatus("Set PWM");
    return;
  }

  char cmd = cmdStr.charAt(0);
  if (cmd == '1')
  {
    if (dutyCycle == 0) dutyCycle = 200;
    motorEnable = true;
    applyMotor();
    tampilkanStatus("Motor ON");
  }
  else if (cmd == '0')
  {
    dutyCycle = 0;
    motorEnable = false;
    applyMotor();
    Serial.println("Motor OFF");
  }
  else if (cmd == '+')
  {
    dutyCycle = min(dutyCycle + DUTY_STEP, DUTY_MAX);
    motorEnable = true;
    applyMotor();
    tampilkanStatus("PWM NAIK");
  }
  else if (cmd == '-')
  {
    dutyCycle = max(dutyCycle - DUTY_STEP, DUTY_MIN);
    motorEnable = (dutyCycle > 0);
    applyMotor();
    tampilkanStatus("PWM TURUN");
  }
  else if (cmd == 'R' || cmd == 'r')
  {
    Serial.print("RPM = ");
    Serial.print(rpm, 1);
    Serial.print(" | PWM = ");
    Serial.println(dutyCycle);
  }
}

void setup()
{
  Serial.begin(115200);

  pinMode(ledPin, OUTPUT);
  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(enable1Pin, OUTPUT);
  pinMode(pin_rpm, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(pin_rpm), isr, FALLING);

  pwmSetup();

  // motor mati saat start
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(0);

  old_time = millis();

  Blynk.begin(auth, ssid, pass);       // blocking sampai terhubung
  timer.setInterval(1000L, kirimKeBlynk);

  Serial.println("================================");
  Serial.println("iMCLab + Blynk Ready");
  Serial.println("================================");
  Serial.println("1 = ON | 0 = OFF | + / - = PWM naik/turun");
  Serial.println("PWM:200 = set langsung | R = lihat RPM");
}

void loop()
{
  Blynk.run();
  timer.run();
  hitungRPM();

  while (Serial.available() > 0)
  {
    char c = Serial.read();
    if (c == '\n' || c == '\r')
    {
      inputString.trim();
      if (inputString.length() > 0) prosesPerintah(inputString);
      inputString = "";
    }
    else
    {
      inputString += c;
    }
  }
}
