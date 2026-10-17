# Laporan Riset Eksperimen: Modul 4

**Pemrograman OTA Berbasis Blynk (Blynk.Air) pada iMCLab**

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

1. Memahami konsep Over-The-Air (OTA) update firmware ESP32 melalui Blynk.
1. Menyiapkan firmware iMCLab berbasis Blynk.Edgent yang mendukung OTA.
1. Melakukan pembaruan firmware dari versi 0.1.0 ke 0.2.0 tanpa kabel USB dan memverifikasi hasilnya.

## 2. Dasar Teori

### 2.1 OTA update

OTA memungkinkan firmware diperbarui melalui jaringan tanpa menyambungkan perangkat ke komputer lewat kabel. Pada ESP32 firmware baru ditulis ke partisi cadangan, lalu perangkat reboot dan menjalankan versi baru.

### 2.2 Blynk.Edgent dan Blynk.Air

Blynk.Edgent adalah kerangka firmware dari Blynk yang menangani provisioning WiFi (diisi dari aplikasi Blynk, tanpa SSID dan password di kode), pembuatan token, penyambungan ulang, dan penerimaan OTA. Blynk.Air adalah layanan pengiriman firmware (OTA shipment) dari Blynk Console ke perangkat. Perangkat melaporkan versi firmware lewat `BLYNK_FIRMWARE_VERSION`, dan versi pada berkas baru harus berbeda dari yang sedang berjalan.

### 2.3 Perbedaan dengan Modul 3

| Aspek | Modul 3 (BlynkSimpleEsp32) | Modul 4 (Blynk.Edgent) |
| --- | --- | --- |
| Konfigurasi WiFi | SSID/password di kode | Provisioning dari aplikasi Blynk |
| Koneksi | `Blynk.begin(auth, ssid, pass)` | `BlynkEdgent.begin()` |
| Loop | `Blynk.run()` | `BlynkEdgent.run()` |
| OTA | Tidak ada | Blynk.Air (butuh `BLYNK_FIRMWARE_VERSION`) |
| LED GPIO 2 | Indikator motor | Tidak dipakai (indikator Edgent tidak dikonfigurasi pada ESP32 Dev Module) |

## 3. Alat dan Bahan

- Kit iMCLab, kabel USB (hanya untuk upload pertama), jaringan WiFi 2,4 GHz dengan akses internet.
- Akun Blynk, template "IMCLab Test" dengan datastream V0 sampai V3 (sama seperti Modul 3), aplikasi Blynk di ponsel.
- Arduino IDE 2.x, paket esp32, library Blynk 1.4.0. Berkas pendukung Edgent (versi contoh Blynk 1.3.2) disertakan satu folder dengan sketch.
- Pengaturan Arduino IDE: Tools → Partition Scheme → **RainMaker 4MB** (tersedia dua partisi aplikasi untuk OTA).

## 4. Langkah Percobaan

### 4.1 Upload pertama (v0.1.0)

1. Buka `imclab_Blynk_OTA.ino`; berkas pendukung Edgent (`BlynkEdgent.h`, `Settings.h`, `OTA.h`, dan lainnya) harus berada di folder yang sama. Pilih board ESP32 Dev Module dan Partition Scheme yang mendukung OTA.
1. Pastikan `BLYNK_FIRMWARE_VERSION` bernilai "0.1.0", pilih partition scheme RainMaker 4MB, lalu upload lewat USB.
1. Sambungkan HP ke WiFi setup yang dibuat ESP32 (Blynk-…), buka `blynk.setup`, lalu isi WiFi 2,4 GHz dan Auth Token device (token device yang sama dari Modul 3, karena templatenya sama).
1. Pastikan perangkat berstatus online dan kontrol motor serta pembacaan RPM berfungsi seperti Modul 3.

Setelah upload, Serial Monitor menampilkan banner dengan versi firmware 0.1.0 dan Blynk library 1.4.0. Keadaan Edgent mulai dari `WAIT_CONFIG` (ESP32 membuka WiFi setup `blynk.setup`), lalu setelah WiFi dan token diisi menjadi `CONNECTING_NET`, `CONNECTING_CLOUD`, dan `RUNNING`.

![Gambar 1. Banner Serial Monitor: firmware 0.1.0 pada Blynk library 1.4.0](gambar/percobaan-4/gambar1.png)

*Gambar 1. Banner Serial Monitor: firmware 0.1.0 pada Blynk library 1.4.0*

![Gambar 2. Log koneksi ke WiFi YELLOW 4G, Blynk cloud, dan perintah dari dashboard](gambar/percobaan-4/gambar2.png)

*Gambar 2. Log koneksi ke WiFi YELLOW 4G, Blynk cloud, dan perintah dari dashboard*

Perangkat tampil Online pada aplikasi Blynk di HP. Mobile Dashboard berisi Switch (V3), Slider (V2), serta dua gauge untuk RPM (V0) dan PWM (V1).

![Gambar 3. Perangkat iMCLab ESP32 Online pada aplikasi Blynk](gambar/percobaan-4/gambar3.png)

*Gambar 3. Perangkat iMCLab ESP32 Online pada aplikasi Blynk*

![Gambar 4. Mobile dashboard saat motor OFF (slider 0)](gambar/percobaan-4/gambar4.png)

*Gambar 4. Mobile dashboard saat motor OFF (slider 0)*

![Gambar 5. Slider 101: PWM aktual 101, RPM 0 (motor belum berputar)](gambar/percobaan-4/gambar5.png)

*Gambar 5. Slider 101: PWM aktual 101, RPM 0 (motor belum berputar)*

![Gambar 6. Slider 181: PWM aktual 181, RPM terbaca 300](gambar/percobaan-4/gambar6.png)

*Gambar 6. Slider 181: PWM aktual 181, RPM terbaca 300*

### 4.2 Membuat versi baru (v0.2.0)

1. Ubah `BLYNK_FIRMWARE_VERSION` menjadi "0.2.0" dan buat satu perubahan yang mudah dilihat, misalnya mengubah teks banner pada `setup()`. Perubahan yang dilakukan: teks banner di `setup()` menjadi "iMCLab OTA firmware (UPDATE OTA) v" dan `BLYNK_FIRMWARE_VERSION` menjadi "0.2.0".
1. Compile, lalu Sketch → Export Compiled Binary. Gunakan berkas `.ino.bin` biasa (bukan yang bernama `with_bootloader` atau `merged`).

### 4.3 Mengirim OTA

1. Di Blynk Console, buka menu firmware OTA/shipment (nama menu dapat berbeda antar versi Console), buat pengiriman baru, unggah berkas `.bin`, dan pilih perangkat tujuan.
1. Mulai pengiriman, lalu amati status unduhan dan reboot perangkat.
1. Setelah perangkat online kembali, periksa Serial Monitor atau info perangkat: versi harus 0.2.0 dan perubahan terlihat.

Pada Blynk.Air (Developer Zone → Blynk.Air (OTA)), shipment baru dibuat untuk template IMCLabTest dengan target device iMCLab ESP32 dan berkas `imclab_Blynk_OTA.ino.bin`. Informasi firmware: versi 0.2.0, build 9:59 PM, hardware ESP32. Pilihan "Apply update if the device has: Lower firmware version" membuat update hanya diterapkan pada device berversi lebih rendah.

![Gambar 7. Pengiriman OTA dimulai di Blynk.Air (Shipping In Progress)](gambar/percobaan-4/gambar7.png)

*Gambar 7. Pengiriman OTA dimulai di Blynk.Air (Shipping In Progress)*

![Gambar 8. Daftar shipment Blynk.Air: shipment 51129 berstatus Live, firmware 0.2.0](gambar/percobaan-4/gambar8.png)

*Gambar 8. Daftar shipment Blynk.Air: shipment 51129 berstatus Live, firmware 0.2.0*

Setelah perangkat mengambil firmware dan reboot, Serial Monitor menampilkan teks baru "iMCLab OTA firmware (UPDATE OTA) v0.2.0" dengan firmware 0.2.0 (build Oct 17 2026 21:59:41), dan perangkat kembali ke keadaan RUNNING.

![Gambar 9. Serial Monitor setelah OTA: versi 0.2.0 dan teks banner baru](gambar/percobaan-4/gambar9.png)

*Gambar 9. Serial Monitor setelah OTA: versi 0.2.0 dan teks banner baru*

## 5. Source Code

*Listing 1. imclab_Blynk_OTA.ino (berkas pendukung Edgent disalin dari contoh Edgent_ESP32 Blynk library 1.3.2)*

```cpp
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
```

## 6. Hasil dan Pembahasan

### 6.1 Perubahan terhadap Modul 3

- Token, SSID, dan password dihapus dari kode karena diisi saat provisioning.
- `Blynk.begin()` diganti `BlynkEdgent.begin()` dan `Blynk.run()` diganti `BlynkEdgent.run()`.
- Logika motor, PWM, RPM, `BLYNK_WRITE(V2)`, `BLYNK_WRITE(V3)`, dan pengiriman data tetap sama dengan Modul 3.
- LED indikator motor pada GPIO 2 dihapus agar tidak bentrok dengan Edgent. Kanal PWM motor memakai kanal 4 pada core 2.x.
- Motor diatur duty 0 saat start, sehingga motor tidak langsung berputar setelah reboot akibat OTA, kecuali nilai terakhir di server memulihkannya lewat `BLYNK_CONNECTED()`.

### 6.2 Hasil pengujian

| No | Pengujian | Hasil |
| --- | --- | --- |
| 1 | Upload USB v0.1.0 berhasil | Ya; banner v0.1.0 tampil (Gambar 1) |
| 2 | Provisioning WiFi dan token melalui `blynk.setup` | Berhasil; WAIT_CONFIG → CONNECTING_NET → CONNECTING_CLOUD → RUNNING (Gambar 2) |
| 3 | Perangkat online, kontrol dan RPM bekerja | Online; Switch dan Slider mengubah PWM, RPM terbaca 300 pada slider 181 (Gambar 3 sampai 6) |
| 4 | OTA shipment v0.2.0 terkirim | Shipment 51129 dibuat 10:09 PM dan berstatus Live (Gambar 7 dan 8) |
| 5 | Perangkat reboot dan melaporkan v0.2.0 | Ya; banner v0.2.0 dengan teks baru (Gambar 9) |
| 6 | Perangkat kembali Online setelah OTA | Ya; WiFi, Blynk cloud, dan keadaan RUNNING tercapai, motor OFF (duty 0) setelah reboot |

### 6.3 Analisis

1. **Versi harus berbeda.** OTA hanya bermakna jika versi berkas baru berbeda dari versi yang berjalan; karena itu `BLYNK_FIRMWARE_VERSION` dinaikkan setiap kali membuat binary baru.
1. **Partisi.** OTA membutuhkan dua partisi aplikasi pada flash. Partition scheme default Arduino pada beberapa board tidak menyisakan ruang OTA yang cukup, sehingga dipakai skema "RainMaker 4MB" sesuai petunjuk contoh Edgent.
1. **Keamanan fisik.** Reboot akibat OTA berarti motor berhenti sesaat dan duty diset ulang 0. Sebelum pengujian, pastikan motor tidak berbahaya jika berputar kembali setelah sinkronisasi nilai dari server.
1. **Tanpa kredensial di kode.** Provisioning membuat kode yang sama dapat dipakai di banyak perangkat tanpa mengubah SSID atau token, dan perubahan WiFi tidak membutuhkan upload ulang.
1. **Ketergantungan jaringan.** OTA membutuhkan koneksi internet stabil selama unduhan; pemutusan tengah jalan dapat menggagalkan pembaruan. Pada percobaan, perangkat tidak langsung menerapkan update: pengiriman perlu beberapa menit sampai perangkat melaporkan versi 0.2.0, dan status shipment di Console masih Live ketika perangkat sudah menjalankan firmware baru.

## 7. Kesimpulan

- Firmware iMCLab berhasil diadaptasi ke Blynk.Edgent sehingga mendukung provisioning WiFi dan OTA. Provisioning melalui `blynk.setup` dan OTA lewat Blynk.Air berhasil pada percobaan ini.
- Pembaruan dari v0.1.0 ke v0.2.0 dilakukan tanpa kabel USB: perangkat melaporkan firmware 0.2.0 dengan teks banner baru setelah pengiriman dari Blynk.Air.
