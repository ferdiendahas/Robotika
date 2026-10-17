# Laporan Riset Eksperimen: Modul 1

**Pemrograman Basic Robotika dengan Kit iMCLab: Kontrol ON/OFF Motor DC via Serial**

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

1. Memahami pengendalian motor DC dengan ESP32 melalui pin arah (IN1, IN2) dan pin enable berbasis PWM.
1. Memahami komunikasi serial antara komputer dan ESP32 menggunakan perintah satu karakter (`1` untuk ON, `0` untuk OFF).
1. Menguji source code awal dari dosen pada kit iMCLab dan menyesuaikannya dengan versi board package yang dipakai.

## 2. Dasar Teori

### 2.1 Motor DC dan driver

Motor DC tidak dapat dihubungkan langsung ke pin ESP32 karena kebutuhan arusnya melebihi kemampuan pin. Motor digerakkan lewat rangkaian driver (H-bridge). Pada program ini arah putar ditentukan oleh dua pin (`motor1Pin1` dan `motor1Pin2`), sedangkan kecepatan ditentukan oleh sinyal PWM pada pin enable (`enable1Pin`). Kombinasi `Pin1 = HIGH` dan `Pin2 = LOW` dipakai sebagai arah putar maju.

### 2.2 PWM pada ESP32 (LEDC)

PWM mengatur daya rata-rata ke motor dengan mengubah lebar pulsa pada frekuensi tetap. Program memakai frekuensi 30 kHz dan resolusi 8 bit, sehingga nilai duty cycle berada pada rentang 0 sampai 255. Persentase duty cycle dapat didekati dengan nilai/255 × 100%. Dengan demikian nilai 250 setara sekitar 98% dan nilai 0 setara 0% (motor tidak mendapat daya).

### 2.3 Komunikasi serial

ESP32 berkomunikasi dengan komputer melalui UART yang dijembatani chip USB-UART. Kecepatan komunikasi (baud rate) di kedua sisi harus sama, yaitu 115200. Perintah dikirim dari Serial Monitor Arduino IDE sebagai karakter `1` atau `0`.

## 3. Alat dan Bahan

- Kit iMCLab (ESP32, driver motor, motor DC dengan piringan encoder) dan kabel USB.
- Komputer macOS dengan USB hub.
- Arduino IDE 2.x, paket board esp32 (core 3.3.12), board terpilih **DOIT ESP32 DEVKIT V1**, port `/dev/cu.usbserial-0001`.

## 4. Konfigurasi Pin

| GPIO | Nama variabel | Fungsi |
| --- | --- | --- |
| 2 | ledPin | LED indikator pada board |
| 27 | motor1Pin1 | Input arah motor (IN1) |
| 26 | motor1Pin2 | Input arah motor (IN2) |
| 12 | enable1Pin | Enable driver, dikendalikan PWM (30 kHz, 8 bit) |
| 13 | pin_rpm | Input encoder (INPUT_PULLUP); pada modul ini belum dipakai karena interrupt di-comment |

![Gambar 1. Set up percobaan: laptop, USB hub, dan kit iMCLab](gambar/percobaan-1/gambar1.jpg)

*Gambar 1. Set up percobaan: laptop, USB hub, dan kit iMCLab*

## 5. Langkah Percobaan

1. Buka sketch `on_off_Motor.ino` di Arduino IDE, pilih board DOIT ESP32 DEVKIT V1 dan port `/dev/cu.usbserial-0001`.
1. Sesuaikan fungsi PWM dengan core 3.x (lihat bagian Analisis), lalu compile dan upload.
1. Buka Serial Monitor pada 115200 baud.
1. Kirim karakter `1` dan `0` secara bergantian.
1. Amati LED dan teks balasan di Serial Monitor, serta kondisi motor.

## 6. Source Code

Program berikut adalah kode dosen yang disesuaikan dengan core ESP32 3.x (pemanggilan `ledcAttach` dan `ledcWrite` memakai nomor pin) dan duty saat motor ON diubah menjadi 250.

*Listing 1. on_off_Motor.ino*

```cpp
int ledPin = 2;  
char myData = 0;

int motor1Pin1 = 27;
int motor1Pin2 = 26;
int enable1Pin = 12;

// Setting PWM properties
const int freq = 30000;
const int pwmChannel = 0;
const int resolution = 8;
int dutyCycle = 200;

const byte pin_rpm = 13;
int volatile rev = 0;
//int rpm = 0;

void setup()
{
  pinMode(ledPin, OUTPUT);  
  Serial.begin(115200);
  // sets the pins
  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(enable1Pin, OUTPUT);
  pinMode(pin_rpm, INPUT_PULLUP);
  //  pinMode(pin_rpm, INPUT);
  //attachInterrupt(digitalPinToInterrupt(pin_rpm), isr, RISING);

  // attach the channel to the GPIO to be controlled
  ledcAttach(enable1Pin, freq, resolution);

  // testing
  Serial.print("Testing DC Motor...");

}

void MotorOn()
{
  // Motor On - Move DC motor forward
  dutyCycle = 250;
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  ledcWrite(enable1Pin, 250);
}

void MotorOff()
{
  dutyCycle = 0;
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  ledcWrite(enable1Pin, dutyCycle);
}

void loop()
{
myData = int(Serial.read());

if (myData == '1'){  
  Serial.println("LED is on !!!");  
  digitalWrite(ledPin, HIGH);
  MotorOn();
}
else if (myData == '0'){  
  Serial.println("LED is off !!!");  
  digitalWrite(ledPin, LOW);
  MotorOff();
}
}
```

## 7. Hasil dan Pembahasan

### 7.1 Cara kerja program

Pada `setup()`, ESP32 mengatur pin sebagai output, membuka serial 115200, mengonfigurasi PWM pada pin enable, lalu mencetak teks "Testing DC Motor...". Pada `loop()`, program membaca satu byte dari serial. Jika byte bernilai `1`, program mencetak "LED is on !!!", menyalakan LED, dan memanggil `MotorOn()` (duty 250, sekitar 98%). Jika byte bernilai `0`, program mencetak "LED is off !!!", mematikan LED, dan memanggil `MotorOff()` (duty 0).

| Perintah | Balasan serial (dari kode) | Aksi |
| --- | --- | --- |
| `1` | LED is on !!! | LED menyala, duty = 250 (± 98%) |
| `0` | LED is off !!! | LED padam, duty = 0 |
| karakter lain | (tidak ada balasan) | Diabaikan |

### 7.2 Upload program

Program berhasil di-compile dan diunggah ke ESP32 pada board DOIT ESP32 DEVKIT V1. Log upload menunjukkan "Wrote 280704 bytes (162584 compressed) ... in 2.5 seconds" dan "Hash of data verified", yang menandakan data yang tertulis di flash sama dengan berkas yang dikirim.

![Gambar 2. Upload program berhasil di Arduino IDE](gambar/percobaan-1/gambar2.png)

*Gambar 2. Upload program berhasil di Arduino IDE*

### 7.3 Pengujian lewat Serial Monitor

Perintah `1` dan `0` dikirim bergantian dari Serial Monitor. ESP32 membalas lima kali berturut-turut dengan urutan: "LED is off !!!", "LED is on !!!", "LED is off !!!", "LED is on !!!", "LED is off !!!". Baris paling atas berisi karakter acak; ini umumnya pesan boot ESP32 yang dikirim pada baud rate berbeda sehingga tidak terbaca pada 115200, dan wajar muncul saat board di-reset.

![Gambar 3. Balasan ESP32 pada Serial Monitor](gambar/percobaan-1/gambar3.png)

*Gambar 3. Balasan ESP32 pada Serial Monitor*

### 7.4 Kondisi kit

Pada foto, LED biru pada ESP32 (GPIO 2) menyala saat program berada pada kondisi ON dan padam saat OFF, sesuai balasan serial. LED hijau pada modul sensor encoder menyala pada kedua kondisi dan LED merah pada ESP32 adalah indikator daya.

![Gambar 4. Kondisi kit saat perintah 0 (LED biru padam)](gambar/percobaan-1/gambar4.jpg)

*Gambar 4. Kondisi kit saat perintah 0 (LED biru padam)*

![Gambar 5. Kondisi kit saat perintah 1 (LED biru menyala)](gambar/percobaan-1/gambar5.jpg)

*Gambar 5. Kondisi kit saat perintah 1 (LED biru menyala)*

| Uji | Perintah | Pengamatan LED / motor | Keterangan |
| --- | --- | --- | --- |
| 1 | `1` | LED biru menyala; motor: berputar | Sesuai: motor berputar saat perintah 1 |
| 2 | `0` | LED biru padam; motor: berhenti | Sesuai: motor diam saat perintah 0 |
| 3 | `1` lalu `0` berulang | Balasan serial sesuai urutan | Sesuai (lihat Gambar 3) |

### 7.5 Kendala dan penyelesaian

1. **Error kompilasi `ledcAttach`.** Pada core ESP32 3.3.12 muncul pesan "too few arguments to function 'bool ledcAttach(uint8_t, uint32_t, uint8_t)'" karena kode dosen (core 2.x) memakai `ledcSetup()` dan `ledcAttachPin()` yang sudah tidak ada. Penyelesaian: dua pemanggilan itu diganti satu `ledcAttach(enable1Pin, freq, resolution)`, dan `ledcWrite()` memakai nomor pin (`enable1Pin`) sebagai argumen pertama, bukan nomor kanal.
1. **Perbedaan port.** Contoh dosen memakai `COM11` (Windows), sedangkan pada macOS port berbentuk `/dev/cu.usbserial-0001`.
1. **Motor.** Pada percobaan awal LED dan balasan serial sudah sesuai tetapi motor belum berputar. Pada percobaan akhir (17 Oktober 2026) motor berputar saat perintah `1` dan diam saat perintah `0`.

### 7.6 Analisis

1. **Teks tanpa baris baru.** `Serial.print("Testing DC Motor...")` pada `setup()` tidak diakhiri newline, sehingga teks tersebut menempel dengan balasan pertama. Teks itu tampil saat board reset, misalnya ketika port dibuka.
1. **Pembacaan serial tanpa pengecekan.** `Serial.read()` mengembalikan -1 saat tidak ada data. Nilai itu disimpan ke `myData` dan tidak cocok dengan `1` maupun `0`, sehingga tidak berdampak. Praktik yang lebih baik adalah memeriksa `Serial.available()` lebih dulu.
1. **Nilai duty.** `MotorOn()` pada program ini memakai duty 250 (sekitar 98%), lebih tinggi daripada 205 (sekitar 80%) pada kode dosen, sehingga daya ke motor lebih besar. Variabel `dutyCycle` diinisialisasi 200, tetapi nilai itu selalu ditimpa pada `MotorOn()`, jadi nilai awal 200 tidak pernah dipakai.
1. **Cara mematikan motor.** `MotorOff()` hanya mengubah duty menjadi 0 dan tidak mengubah pin arah, sehingga motor berhenti karena daya dilepas (tanpa pengereman aktif).
1. **Perintah berulang.** Perintah yang sama dikirim berulang menghasilkan balasan berulang tanpa perubahan kondisi, karena tidak ada pengecekan status sebelumnya.
1. **Perbedaan API LEDC.** Core 2.x memakai kanal (`ledcSetup`, `ledcAttachPin`, `ledcWrite(kanal, nilai)`), core 3.x memakai pin (`ledcAttach`, `ledcWrite(pin, nilai)`). Variabel `pwmChannel` pada kode menjadi tidak terpakai di core 3.x.

## 8. Kesimpulan

- Program ON/OFF berhasil diunggah ke kit iMCLab dan merespons perintah `1` dan `0` dari Serial Monitor dengan balasan serta LED yang sesuai.
- Kode dosen perlu disesuaikan dengan API LEDC pada core ESP32 3.x agar dapat dikompilasi.
- Kecepatan pada modul ini tetap (duty 250, sekitar 98%) dan belum dapat diatur; pengaturan kecepatan dibahas pada Modul 2.
- Motor berputar saat perintah `1` dan berhenti saat perintah `0`.
