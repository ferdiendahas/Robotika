//**************************************
// ROBOT BELA NEGARA BNU GEN 2
// Firmware dari dosen, hanya diperbaiki bagian PWM (LEDC) agar bisa
// di-compile di Arduino-ESP32 core 2.x MAUPUN 3.x. Logika perintah tidak diubah.
// Perintah serial (115200): 1=maju 2=kiri 3=kanan 4=mundur 5=stop+kiri 0=stop
//**************************************

char myData = 0;

// Motor Kiri
int motor1Pin1 = 22;
int motor1Pin2 = 23;
int enable1Pin = 21;

// Motor Kanan
int motor2Pin1 = 17;
int motor2Pin2 = 18;
int enable2Pin = 16;

// Setting PWM
const int freq = 30000;
const int pwmChannel = 0;   // dipakai core 2.x
const int pwmChanne2 = 1;   // dipakai core 2.x
const int resolution = 8;
const int dutyCycle = 215;

// Tulis PWM ke kedua motor
void pwmWrite(int duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(enable1Pin, duty);
  ledcWrite(enable2Pin, duty);
#else
  ledcWrite(pwmChannel, duty);
  ledcWrite(pwmChanne2, duty);
#endif
}

void setup() {
  Serial.begin(115200);
  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(enable1Pin, OUTPUT);
  pinMode(motor2Pin1, OUTPUT);
  pinMode(motor2Pin2, OUTPUT);
  pinMode(enable2Pin, OUTPUT);

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(enable1Pin, freq, resolution);
  ledcAttach(enable2Pin, freq, resolution);
#else
  ledcSetup(pwmChannel, freq, resolution);
  ledcSetup(pwmChanne2, freq, resolution);
  ledcAttachPin(enable1Pin, pwmChannel);
  ledcAttachPin(enable2Pin, pwmChanne2);
#endif
  pwmWrite(0);   // awal: motor diam
}

void loop() {
  if (!Serial.available()) return;     // jangan proses -1 tiap loop
  myData = Serial.read();

  if (myData == '1') {
    Serial.println("Robot Maju !!!");
    digitalWrite(motor1Pin1, HIGH); digitalWrite(motor1Pin2, LOW);
    digitalWrite(motor2Pin1, HIGH); digitalWrite(motor2Pin2, LOW);
    pwmWrite(dutyCycle);
  }
  else if (myData == '2') {
    Serial.println("Robot belok Kiri !!!");
    digitalWrite(motor1Pin1, LOW);  digitalWrite(motor1Pin2, HIGH);
    digitalWrite(motor2Pin1, HIGH); digitalWrite(motor2Pin2, LOW);
    pwmWrite(dutyCycle);
    delay(200);
  }
  else if (myData == '3') {
    Serial.println("Robot Belok Kanan !!!");
    digitalWrite(motor1Pin1, HIGH); digitalWrite(motor1Pin2, LOW);
    digitalWrite(motor2Pin1, LOW);  digitalWrite(motor2Pin2, HIGH);
    pwmWrite(dutyCycle);
    delay(200);
  }
  else if (myData == '4') {
    Serial.println("Robot Mundur !!!");
    digitalWrite(motor1Pin1, LOW); digitalWrite(motor1Pin2, HIGH);
    digitalWrite(motor2Pin1, LOW); digitalWrite(motor2Pin2, HIGH);
    pwmWrite(dutyCycle);
  }
  else if (myData == '5') {
    Serial.println("Robot Berhenti lalu belok kiri !!!");
    digitalWrite(motor1Pin1, LOW); digitalWrite(motor1Pin2, LOW);
    digitalWrite(motor2Pin1, LOW); digitalWrite(motor2Pin2, LOW);
    delay(200);
    digitalWrite(motor1Pin1, LOW);  digitalWrite(motor1Pin2, HIGH);
    digitalWrite(motor2Pin1, HIGH); digitalWrite(motor2Pin2, LOW);
    pwmWrite(dutyCycle);
    delay(200);
  }
  else if (myData == '0') {
    Serial.println("Robot Berhenti !!!");
    digitalWrite(motor1Pin1, LOW); digitalWrite(motor1Pin2, LOW);
    digitalWrite(motor2Pin1, LOW); digitalWrite(motor2Pin2, LOW);
    pwmWrite(0);
  }
}
