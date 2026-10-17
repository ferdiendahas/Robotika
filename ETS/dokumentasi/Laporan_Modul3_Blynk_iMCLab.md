# Laporan Riset Eksperimen: Modul 3

**Pemrograman iMCLab Berbasis Blynk: Monitoring RPM dan Kontrol PWM**

| Keterangan | Isi |
| --- | --- |
| Mata Kuliah | Robotika |
| Nama | Ferdi |
| NIM | 23081010165 |
| Program Studi | Informatika |
| Perguruan Tinggi | Universitas Pembangunan Nasional "Veteran" Jawa Timur |
| Dosen Pengampu | Dr. Basuki Rahmad, S.Si., MT |
| Tanggal Percobaan | 17 Oktober 2026 |
| Perangkat | Kit iMCLab (ESP32) |

## 1. Tujuan

1. Menghubungkan ESP32 pada kit iMCLab ke Blynk IoT melalui WiFi.
1. Memantau kecepatan putar motor (RPM) dari sensor encoder pada dashboard Blynk.
1. Mengendalikan motor (ON/OFF dan PWM) dari dashboard Blynk dan dari Serial Monitor.
1. Menganalisis cara kerja perhitungan RPM dan alur data antara perangkat dan Blynk.

## 2. Dasar Teori

### 2.1 Blynk IoT dan datastream

Blynk IoT menghubungkan perangkat dengan aplikasi dashboard melalui cloud. Data dipertukarkan lewat virtual pin yang dipetakan ke datastream pada template. Fungsi `BLYNK_WRITE(Vx)` dipanggil ketika dashboard mengubah nilai pin virtual, sedangkan `Blynk.virtualWrite(Vx, nilai)` mengirim nilai dari perangkat ke dashboard.

| Pin | Nama | Arah | Keterangan |
| --- | --- | --- | --- |
| V0 | RPM | Perangkat → dashboard | Nilai RPM hasil hitung (float) |
| V1 | PWM aktual | Perangkat → dashboard | Duty cycle yang sedang dipakai (0 sampai 255) |
| V2 | PWM slider | Dua arah | Slider pengatur duty cycle (0 sampai 255) |
| V3 | Switch ON/OFF | Dua arah | Tombol motor; 1 = ON, 0 = OFF |

### 2.2 Pengukuran RPM dengan encoder

Piringan encoder memiliki 2 lubang (`HOLES = 2`). Setiap lubang menghasilkan satu pulsa pada tepi turun (FALLING) yang dihitung oleh interrupt service routine (`isr`). Pulsa yang datang lebih cepat dari 500 µs sejak pulsa sebelumnya dianggap derau dan diabaikan (debounce). Setiap 1 detik, jumlah pulsa dibagi jumlah lubang untuk mendapat putaran per detik, lalu dikali 60 menjadi RPM:

RPM = (jumlah pulsa / HOLES) × 60

## 3. Alat dan Bahan

- Kit iMCLab (ESP32, driver motor, motor DC, encoder) dan kabel USB.
- Akun Blynk, template "IMCLabTest", dan aplikasi/web dashboard Blynk.
- Jaringan WiFi 2,4 GHz.
- Arduino IDE 2.x, paket esp32, library **Blynk** (Volodymyr Shymanskyy). Kode versi rapi memakai API yang kompatibel dengan core 2.x dan 3.x.

## 4. Konfigurasi

Pin perangkat keras sama dengan Modul 1 (GPIO 27 dan 26 untuk arah, GPIO 12 untuk enable/PWM, GPIO 2 untuk LED), ditambah GPIO 13 sebagai input encoder dengan INPUT_PULLUP.

Template **IMCLabTest** (ID `TMPL6ThEvq6GT`) dibuat sendiri di Blynk Console dengan empat datastream bertipe Integer: V0 RPM (0 sampai 300), V1 PWM Aktual (0 sampai 255), V2 PWM Slider (0 sampai 255), dan V3 Motor Switch (0 sampai 1). Dashboard **iMCLab Motor Control** berisi widget Switch (V3), Slider (V2), Label RPM (V0), dan Label PWM (V1). Dari template dibuat device **iMCLab ESP32**, yang menghasilkan Auth Token untuk kode.

![Gambar 1. Datastream V0 sampai V3 pada template IMCLabTest](gambar/percobaan-3/gambar1.png)

*Gambar 1. Datastream V0 sampai V3 pada template IMCLabTest*

![Gambar 2. Device iMCLab ESP32 berstatus Online di Blynk Console](gambar/percobaan-3/gambar2.png)

*Gambar 2. Device iMCLab ESP32 berstatus Online di Blynk Console*

## 5. Langkah Percobaan

1. Buat template dan datastream V0 sampai V3 di Blynk Console, buat dashboard, lalu buat device dari template untuk mendapatkan Auth Token.
1. Salin `BLYNK_TEMPLATE_ID`, `BLYNK_TEMPLATE_NAME`, dan `BLYNK_AUTH_TOKEN` ke kode.
1. Isi `ssid` dan `pass` WiFi pada kode, lalu compile dan upload `imclab_Blynk.ino`.
1. Buka Serial Monitor (115200 baud) dan pastikan muncul "iMCLab + Blynk Ready".
1. Uji kontrol dari dashboard: tombol ON/OFF dan slider PWM.
1. Uji kontrol dari Serial Monitor: `1`, `0`, `+`, `-`, `PWM:xxx`, dan `R`.
1. Catat RPM pada beberapa nilai PWM.

## 6. Source Code

*Listing 1. imclab_Blynk.ino (dirapikan dari imclab_Blynk_kelas.ino milik dosen; logika tidak diubah)*

```cpp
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
```

## 7. Hasil dan Pembahasan

### 7.1 Alur program

- `setup()` mengonfigurasi pin, interrupt encoder, PWM, memastikan motor mati (duty 0), lalu memanggil `Blynk.begin()` yang menunggu sampai WiFi dan Blynk terhubung.
- `loop()` menjalankan `Blynk.run()`, `timer.run()`, `hitungRPM()`, dan membaca perintah dari Serial.
- Timer mengirim V0 sampai V3 ke dashboard setiap 1 detik (`kirimKeBlynk`).
- Saat slider (V2) atau tombol (V3) diubah, `BLYNK_WRITE` memperbarui duty cycle dan memanggil `applyMotor()`.
- Setelah terhubung (kembali), `BLYNK_CONNECTED()` meminta nilai terakhir V2 dan V3 dari server.

### 7.2 Hasil pengujian

Setelah diupload, Serial Monitor menampilkan log boot ESP32, lalu "PWM dari Blynk = 0" (nilai terakhir V2 yang disinkronkan saat terhubung), banner "iMCLab + Blynk Ready", dan "Motor OFF" (nilai terakhir V3). Status device di Blynk berubah menjadi Online.

![Gambar 3. Serial Monitor setelah terhubung ke Blynk](gambar/percobaan-3/gambar3.png)

*Gambar 3. Serial Monitor setelah terhubung ke Blynk*

Dashboard saat motor OFF menampilkan Switch mati, Slider 0, RPM 0, dan PWM 0.

![Gambar 4. Dashboard saat motor OFF](gambar/percobaan-3/gambar4.png)

*Gambar 4. Dashboard saat motor OFF*

Saat Switch ON dan slider di 179, motor berputar, RPM terbaca 300, dan PWM aktual 179 sesuai nilai slider. LED biru (GPIO 2) dan LED hijau pada modul encoder menyala.

![Gambar 5. Kit dan dashboard saat motor ON (slider 179, RPM 300)](gambar/percobaan-3/gambar5.jpg)

*Gambar 5. Kit dan dashboard saat motor ON (slider 179, RPM 300)*

| No | PWM (V2) | RPM (V0) | Pengamatan |
| --- | --- | --- | --- |
| 1 | 0 | 0 | Switch OFF; motor diam |
| 2 | 179 | 300 | Switch ON; motor berputar; PWM aktual (V1) sama dengan slider |

Pengukuran pada tabel hanya mencakup dua kondisi. RPM 300 sama dengan batas atas datastream V0 (0 sampai 300), sehingga nilai itu dapat terpotong oleh batas tersebut; nilai RPM sebenarnya perlu diverifikasi dengan batas yang lebih tinggi. Motor berputar pada duty 179 yang lebih rendah daripada ambang mulai 200 sampai 230 pada Modul 2, karena motor sudah berputar lebih dulu dan slider diturunkan (histeresis).

### 7.2.1 Kendala

1. **Template ID tidak cocok.** Kode masih memakai Template ID milik dosen (`TMPL6jLq3Gllc`) sementara template dan device dibuat sendiri (`TMPL6ThEvq6GT`), sehingga device tidak dapat Online. Setelah ID diganti, device Online.
1. **Nilai RPM dan PWM tampil "—".** Widget Label awalnya memakai Aggregation Type Average pada rentang waktu dashboard, dan data source "All devices". Setelah data source diarahkan ke device iMCLab ESP32 dan agregasi diatur ke nilai terakhir, nilai tampil.
1. **WiFi.** ESP32 hanya mendukung WiFi 2,4 GHz. Konfigurasi awal memakai jaringan berlabel 5G, lalu diganti ke jaringan 2,4 GHz sehingga ESP32 dapat terhubung.

### 7.3 Analisis

1. **Resolusi RPM kasar.** Karena jumlah pulsa dihitung pada jendela 1 detik dan dibagi 2 lubang, satu pulsa setara 30 RPM. RPM yang terbaca berupa kelipatan sekitar 30. Pada 3000 RPM selisih satu pulsa sekitar 1%, sedangkan pada 300 RPM sekitar 10%, sehingga ketelitian lebih rendah pada kecepatan rendah. Peningkatan resolusi dapat dilakukan dengan menambah lubang encoder, memperpanjang jendela hitung, atau mengukur periode antar pulsa.
1. **Jendela waktu tidak dinormalisasi.** `hitungRPM()` menyetel ulang hitungan setiap kali `millis()` melewati 1000 ms, tetapi rumus mengasumsikan jendela tepat 1 detik. Jika loop tertunda, nilai RPM sedikit menyimpang. Pembagian dengan selisih waktu sebenarnya akan memperbaikinya.
1. **Debounce 500 µs.** Pulsa yang lebih cepat dari 500 µs diabaikan, yaitu batas atas 2000 pulsa/detik atau 60.000 RPM untuk 2 lubang. Batas ini jauh di atas kecepatan motor, sehingga tidak membatasi pengukuran.
1. **Sinkronisasi dua arah.** `applyMotor()` mengirim V1, V2, dan V3 setiap kali duty berubah sehingga dashboard selalu mengikuti perintah dari Serial. Pengiriman periodik 1 detik menjaga dashboard tetap sinkron.
1. **Pemulihan nilai saat terhubung.** `BLYNK_CONNECTED()` memanggil `syncVirtual(V2)` dan `syncVirtual(V3)`. Jika nilai terakhir di server adalah ON, motor dapat menyala otomatis setelah ESP32 reboot atau terhubung ulang. Pada pengujian sebaiknya pastikan motor aman saat board dinyalakan.
1. **Blynk.begin() bersifat blocking.** Jika WiFi tidak tersedia, program berhenti menunggu koneksi dan perintah Serial belum bisa diproses. Motor tetap aman karena duty sudah diset 0 sebelum `Blynk.begin()`.
1. **Dua jalur kendali.** Motor dapat dikontrol dari dashboard dan Serial secara bersamaan; perintah terakhir yang diterima yang berlaku.

## 8. Kesimpulan

- ESP32 pada iMCLab dapat terhubung ke Blynk untuk memantau RPM dan mengontrol motor dari dashboard. Pada percobaan, device Online, Switch dan Slider mengendalikan motor, dan RPM serta PWM tampil pada dashboard.
- RPM dihitung dari pulsa encoder per 1 detik dengan resolusi sekitar 30 RPM per pulsa.
- Pada PWM 179 motor berputar dan RPM terbaca 300 (kemungkinan terbatas oleh batas atas datastream); pada OFF, RPM dan PWM 0.
