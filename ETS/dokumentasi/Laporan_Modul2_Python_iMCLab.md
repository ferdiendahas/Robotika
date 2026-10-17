# Laporan Riset Eksperimen: Modul 2

**Pemrograman Robotika dengan Kit iMCLab Menggunakan Python**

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

1. Mengendalikan motor DC pada kit iMCLab dari program Python melalui komunikasi serial.
1. Mendeteksi port ESP32 secara otomatis sehingga program tidak bergantung pada nomor COM tertentu.
1. Mengatur kecepatan motor (PWM) dengan perintah naik, turun, dan set nilai langsung.
1. Menganalisis protokol perintah antara Python dan ESP32 serta perilaku motor terhadap perubahan duty cycle.

## 2. Dasar Teori

### 2.1 PySerial dan pencarian port

PySerial menyediakan `serial.Serial` untuk membuka port dan `serial.tools.list_ports.comports()` untuk mendaftar port yang tersedia. Setiap port memiliki deskripsi dan pasangan VID:PID dari chip USB-UART. Board ESP32 pada kit ini memakai chip Silicon Labs CP210x dengan VID:PID 10C4:EA60, sehingga dapat dikenali tanpa harus mengetahui nomor COM-nya.

### 2.2 Reset otomatis ESP32 saat port dibuka

Pada banyak board ESP32, membuka port serial memicu reset melalui jalur DTR/RTS. Karena itu program Python menunggu 2 detik setelah port dibuka agar ESP32 selesai boot sebelum perintah pertama dikirim.

### 2.3 Protokol perintah

Pada Modul 1 perintah berupa satu karakter. Pada modul ini firmware `imclab_naik_turun.ino` membaca satu baris penuh (diakhiri newline), sehingga Python menambahkan karakter newline pada setiap perintah.

| Perintah | Fungsi |
| --- | --- |
| `1` | Motor ON; jika duty = 0 maka dipakai nilai default 200 |
| `0` | Motor OFF (duty = 0) |
| `+` | Duty naik 10 (maksimum 255) |
| `-` | Duty turun 10 (minimum 0) |
| `PWM:xxx` | Set duty langsung, dibatasi 0 sampai 255 |

## 3. Alat dan Bahan

- Kit iMCLab (ESP32, driver motor, motor DC) dan kabel USB.
- Arduino IDE 2.x, paket board esp32 (core 2.x atau 3.x), driver CP210x.
- Python 3 dengan paket `pyserial` (di macOS dipasang dalam virtual environment), Jupyter Notebook atau skrip .py.

## 4. Langkah Percobaan

1. Upload `on_off_Motor.ino` ke ESP32, lalu jalankan notebook `Tes_IMCLab_pilih_port_otomatis.ipynb` (Percobaan A).
1. Upload `imclab_naik_turun.ino` ke ESP32, lalu jalankan notebook `Tes_IMCLab_naik_turun.ipynb` (Percobaan B).
1. Tutup Serial Monitor Arduino IDE sebelum menjalankan notebook, karena port tidak bisa dipakai bersamaan.
1. Catat keluaran notebook, perilaku motor, dan ambil gambar sebagai bukti.

![Gambar 1. Set up percobaan modul 2: laptop, USB hub, dan kit iMCLab](gambar/percobaan-2/gambar1.jpg)

*Gambar 1. Set up percobaan modul 2: laptop, USB hub, dan kit iMCLab*

## 5. Percobaan A: Pemilihan Port Otomatis

### 5.1 Source code Python

*Listing 1. Tes_IMCLab_pilih_port_otomatis.ipynb*

```python
# ============================================================
# Program Kontrol Motor ESP32 via Serial (Auto-Detect Port)
# Mengirim '1' untuk memutar motor, '0' untuk mematikan motor
# ============================================================

import serial
import serial.tools.list_ports
import time
import sys

# ============================================
# KONFIGURASI
# ============================================
BAUDRATE = 115200  # Harus sama dengan Serial.begin() di ESP32

# Kata kunci pada deskripsi port yang menandakan ESP32 / USB-UART
ESP32_KEYWORDS = [
    "cp210", "cp2102", "cp210x",       # Silicon Labs (umum di ESP32 DevKit)
    "ch340", "ch341", "ch34x",         # WCH (umum di ESP32 clone)
    "ftdi", "ft232",                   # FTDI
    "usb-serial", "usb serial",
    "usb uart", "uart bridge",
    "silicon labs",
    "espressif", "esp32",
]

# (VID, PID) yang umum untuk USB-to-UART ESP32
ESP32_VID_PID = {
    (0x10C4, 0xEA60),  # Silicon Labs CP210x
    (0x10C4, 0xEA70),  # Silicon Labs CP2105
    (0x1A86, 0x7523),  # WCH CH340
    (0x1A86, 0x55D4),  # WCH CH9102
    (0x0403, 0x6001),  # FTDI FT232
    (0x0403, 0x6015),  # FTDI FT231X
    (0x303A, 0x1001),  # Espressif USB JTAG/Serial
}

# ============================================
# Fungsi untuk melihat daftar port yang tersedia
# ============================================
def list_serial_ports():
    """Menampilkan semua port serial yang terdeteksi."""
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("Tidak ada port serial yang terdeteksi.")
        return []
    print("Port serial yang tersedia:")
    for p in ports:
        vid_pid = ""
        if p.vid is not None and p.pid is not None:
            vid_pid = f" [VID:PID={p.vid:04X}:{p.pid:04X}]"
        print(f"  - {p.device} : {p.description}{vid_pid}")
    return list(ports)

# ============================================
# Fungsi auto-detect port ESP32
# ============================================
def deteksi_port_esp32(verbose=True):
    """
    Mendeteksi port serial ESP32 secara otomatis.
    Return: nama port (str) atau None jika tidak ditemukan.
    """
    ports = serial.tools.list_ports.comports()
    if not ports:
        if verbose:
            print("[!] Tidak ada port serial yang terdeteksi.")
        return None

    kandidat = []

    for p in ports:
        desc = (p.description or "").lower()
        mfg = (p.manufacturer or "").lower()
        hwid = (p.hwid or "").lower()
        teks = f"{desc} {mfg} {hwid}"

        skor = 0

        # 1) Cocokkan VID:PID
        if p.vid is not None and p.pid is not None:
            if (p.vid, p.pid) in ESP32_VID_PID:
                skor += 100

        # 2) Cocokkan kata kunci deskripsi/manufacturer
        for kw in ESP32_KEYWORDS:
            if kw in teks:
                skor += 50
                break

        # 3) Hindari port Bluetooth (sering muncul di Windows)
        if "bluetooth" in teks:
            skor -= 200

        if skor > 0:
            kandidat.append((skor, p))

    if not kandidat:
        # Fallback: kalau cuma ada 1 port non-bluetooth, pakai itu
        non_bt = [p for p in ports
                  if "bluetooth" not in (p.description or "").lower()]
        if len(non_bt) == 1:
            if verbose:
                print(f"[i] Tidak ada ciri ESP32 yang cocok, "
                      f"tapi hanya ada 1 port non-Bluetooth: {non_bt[0].device}")
            return non_bt[0].device

        if verbose:
            print("[!] Port ESP32 tidak dapat dideteksi otomatis.")
            print("    Silakan tentukan PORT secara manual.")
        return None

    # Urutkan berdasarkan skor tertinggi
    kandidat.sort(key=lambda x: x[0], reverse=True)

    if verbose:
        print("Kandidat port ESP32 (skor tertinggi = paling mungkin):")
        for skor, p in kandidat:
            print(f"  [{skor:>4}] {p.device} : {p.description}")

    return kandidat[0][1].device

# ============================================
# Membuka koneksi serial
# ============================================
def buka_koneksi(port, baudrate=115200):
    """Membuka koneksi serial ke ESP32."""
    try:
        ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)  # Tunggu ESP32 reset setelah koneksi dibuka
        print(f"Terhubung ke ESP32 di {port} @ {baudrate} baud")
        return ser
    except serial.SerialException as e:
        print(f"Gagal membuka port {port}: {e}")
        return None

# ============================================
# Fungsi kirim perintah ke ESP32
# ============================================
def kirim_perintah(ser, perintah: str):
    """
    Mengirim perintah ke ESP32.
    perintah: '1' untuk ON, '0' untuk OFF
    """
    if perintah not in ('0', '1'):
        raise ValueError("Perintah harus '0' atau '1'")

    ser.write(perintah.encode('utf-8'))
    ser.flush()
    time.sleep(0.1)

    # Baca balasan dari ESP32 (opsional)
    if ser.in_waiting > 0:
        balasan = ser.readline().decode('utf-8', errors='ignore').strip()
        if balasan:
            print(f"ESP32: {balasan}")

def motor_on(ser):
    """Menyalakan motor (kirim '1')."""
    print(">> Mengirim '1' : Motor ON")
    kirim_perintah(ser, '1')

def motor_off(ser):
    """Mematikan motor (kirim '0')."""
    print(">> Mengirim '0' : Motor OFF")
    kirim_perintah(ser, '0')

# ============================================
# PROGRAM UTAMA
# ============================================
if __name__ == "__main__":

    # 1) Tampilkan port yang tersedia
    print("=" * 50)
    list_serial_ports()
    print("=" * 50)

    # 2) Auto-detect port ESP32
    PORT = deteksi_port_esp32()
    if PORT is None:
        print("Program dihentikan: port ESP32 tidak ditemukan.")
        sys.exit(1)

    print(f"\n>> Port ESP32 terpilih: {PORT}")

    # 3) Buka koneksi serial
    esp32 = buka_koneksi(PORT, BAUDRATE)

    if esp32 is None:
        print("Koneksi gagal. Periksa kembali PORT dan kabel USB.")
    else:
        try:
            # 4) Contoh urutan kontrol motor
            print("\n--- Mulai urutan kontrol motor ---")

            motor_on(esp32)
            time.sleep(3)        # Motor berputar 3 detik

            motor_off(esp32)
            time.sleep(1)        # Jeda 1 detik

            motor_on(esp32)
            time.sleep(2)        # Motor berputar 2 detik

            motor_off(esp32)
            print("--- Urutan kontrol selesai ---\n")

            # 5) Mode interaktif (opsional)
            print("Mode interaktif: ketik '1'=ON, '0'=OFF, 'q'=keluar")
            while True:
                cmd = input("Perintah: ").strip()
                if cmd == 'q':
                    break
                elif cmd in ('0', '1'):
                    kirim_perintah(esp32, cmd)
                else:
                    print("Perintah tidak valid! Gunakan '1', '0', atau 'q'.")

        except KeyboardInterrupt:
            print("\nDihentikan oleh pengguna.")

        finally:
            # 6) Pastikan motor mati & tutup koneksi
            try:
                motor_off(esp32)
            except Exception:
                pass
            esp32.close()
            print("Koneksi serial ditutup.")
```

### 5.2 Cara kerja

Fungsi `deteksi_port_esp32()` memberi skor pada setiap port: +100 jika VID:PID cocok dengan daftar chip USB-UART umum, +50 jika deskripsi memuat kata kunci seperti "cp210" atau "silicon labs", dan -200 jika deskripsi memuat "bluetooth". Port dengan skor tertinggi dipilih. Jika tidak ada kandidat tetapi hanya ada satu port non-Bluetooth, port itu dipakai (fallback).

### 5.3 Hasil

| Port | Deskripsi | Hasil seleksi |
| --- | --- | --- |
| COM11 | Silicon Labs CP210x USB to UART Bridge [10C4:EA60] | Skor 150 (100 + 50): terpilih |
| COM7 | Standard Serial over Bluetooth link | Skor negatif: diabaikan |
| COM6 | Standard Serial over Bluetooth link | Skor negatif: diabaikan |

Setelah terhubung ke COM11 pada 115200 baud, program menjalankan urutan ON 3 detik, OFF 1 detik, ON 2 detik, OFF, lalu masuk ke mode interaktif. Balasan ESP32 yang terekam: "Testing DC Motor...LED is on !!!" pada perintah pertama, kemudian "LED is off !!!" dan "LED is on !!!" bergantian sesuai perintah. Pada mode interaktif, perintah `1`, `0`, lalu `q` menghasilkan balasan yang sama. Setelah `q`, blok `finally` mengirim `0` sekali lagi sehingga motor dipastikan mati sebelum port ditutup.

Pada macOS (Gambar 2), daftar port memuat empat entri; hanya `/dev/cu.usbserial-0001` (CP2102, VID:PID 10C4:EA60) yang mendapat skor 150 dan dipilih. Program terhubung pada 115200 baud lalu menjalankan urutan `1`, `0`, `1`, `0` dan masuk ke mode interaktif.

![Gambar 2. Keluaran pilih_port_otomatis.py: deteksi port dan urutan ON/OFF](gambar/percobaan-2/gambar2.png)

*Gambar 2. Keluaran pilih_port_otomatis.py: deteksi port dan urutan ON/OFF*

## 6. Percobaan B: Kontrol Naik/Turun Kecepatan

### 6.1 Source code ESP32

*Listing 2. imclab_naik_turun.ino (kode dosen + pembungkus PWM untuk core 2.x/3.x)*

```cpp
// ============================================================
// Kontrol Motor DC + LED dengan PWM via Serial
// Perintah:
//   '1'        -> Motor ON (duty terakhir / default)
//   '0'        -> Motor OFF
//   '+'        -> Naikkan kecepatan (+10)
//   '-'        -> Turunkan kecepatan (-10)
//   'PWM:xxx'  -> Set duty cycle langsung (0-255)
// ============================================================

int ledPin = 2;
char myData = 0;

int motor1Pin1 = 27;
int motor1Pin2 = 26;
int enable1Pin = 12;

// Setting PWM properties
const int freq = 30000;
const int pwmChannel = 0;
const int resolution = 8;
int dutyCycle = 200;         // duty cycle awal
const int DUTY_STEP = 10;    // langkah naik/turun
const int DUTY_MIN  = 0;
const int DUTY_MAX  = 255;

String inputString = "";     // buffer untuk perintah "PWM:xxx"

// ------------------------------------------------------------
// Penyesuaian: pembungkus PWM agar jalan di Arduino-ESP32 core 2.x
// (ledcSetup/ledcAttachPin/ledcWrite kanal) maupun core 3.x
// (ledcAttach/ledcWrite pin). Logika program tidak diubah.
// ------------------------------------------------------------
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

void setup()
{
  pinMode(ledPin, OUTPUT);
  Serial.begin(115200);

  pinMode(motor1Pin1, OUTPUT);
  pinMode(motor1Pin2, OUTPUT);
  pinMode(enable1Pin, OUTPUT);

  // konfigurasi PWM
  pwmSetup();

  // pastikan motor mati saat start
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(0);

  Serial.println("ESP32 Motor Controller siap.");
  Serial.println("Perintah: 1=ON, 0=OFF, +=naik, -=turun, PWM:xxx=set");
}

void applyMotor()
{
  // Terapkan dutyCycle ke driver motor
  digitalWrite(motor1Pin1, HIGH);
  digitalWrite(motor1Pin2, LOW);
  pwmWrite(dutyCycle);

  // LED indikator: nyala kalau motor bergerak
  digitalWrite(ledPin, dutyCycle > 0 ? HIGH : LOW);
}

void MotorOn()
{
  // Kalau duty masih 0, pakai default 200
  if (dutyCycle == 0) dutyCycle = 200;
  applyMotor();
  Serial.print("Motor ON, duty = ");
  Serial.println(dutyCycle);
}

void MotorOff()
{
  dutyCycle = 0;
  applyMotor();
  Serial.println("Motor OFF, duty = 0");
}

void naikkanKecepatan()
{
  dutyCycle += DUTY_STEP;
  if (dutyCycle > DUTY_MAX) dutyCycle = DUTY_MAX;
  applyMotor();
  Serial.print("Kecepatan NAIK, duty = ");
  Serial.println(dutyCycle);
}

void turunkanKecepatan()
{
  dutyCycle -= DUTY_STEP;
  if (dutyCycle < DUTY_MIN) dutyCycle = DUTY_MIN;
  applyMotor();
  Serial.print("Kecepatan TURUN, duty = ");
  Serial.println(dutyCycle);
}

void setDuty(int val)
{
  if (val < DUTY_MIN) val = DUTY_MIN;
  if (val > DUTY_MAX) val = DUTY_MAX;
  dutyCycle = val;
  applyMotor();
  Serial.print("Set duty = ");
  Serial.println(dutyCycle);
}

void loop()
{
  while (Serial.available() > 0)
  {
    char c = Serial.read();

    // Cek perintah "PWM:xxx"
    if (c == '\n' || c == '\r')
    {
      inputString.trim();
      if (inputString.startsWith("PWM:"))
      {
        int val = inputString.substring(4).toInt();
        setDuty(val);
      }
      else if (inputString.length() > 0)
      {
        // perintah satu karakter
        char cmd = inputString.charAt(0);
        if (cmd == '1')      MotorOn();
        else if (cmd == '0') MotorOff();
        else if (cmd == '+') naikkanKecepatan();
        else if (cmd == '-') turunkanKecepatan();
        else {
          Serial.print("Perintah tidak dikenal: ");
          Serial.println(inputString);
        }
      }
      inputString = "";
    }
    else
    {
      inputString += c;
    }
  }
}
```

### 6.2 Source code Python

*Listing 3. naik_turun.py (dari Tes_IMCLab_naik_turun.ipynb)*

```python
# ============================================================
# Program Kontrol Motor ESP32 via Serial (Auto-Detect Port)
# Fitur: ON/OFF + Naik/Turun kecepatan (PWM)
# ============================================================

import serial
import serial.tools.list_ports
import time
import sys

# ============================================
# KONFIGURASI
# ============================================
BAUDRATE = 115200

ESP32_KEYWORDS = [
    "cp210", "cp2102", "cp210x",
    "ch340", "ch341", "ch34x",
    "ftdi", "ft232",
    "usb-serial", "usb serial",
    "usb uart", "uart bridge",
    "silicon labs",
    "espressif", "esp32",
]

ESP32_VID_PID = {
    (0x10C4, 0xEA60), (0x10C4, 0xEA70),
    (0x1A86, 0x7523), (0x1A86, 0x55D4),
    (0x0403, 0x6001), (0x0403, 0x6015),
    (0x303A, 0x1001),
}

DUTY_STEP = 10   # selisih kenaikan/penurunan di sisi Python (informatif)

# ============================================
# Auto-detect port ESP32
# ============================================
def list_serial_ports():
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("Tidak ada port serial yang terdeteksi.")
        return []
    print("Port serial yang tersedia:")
    for p in ports:
        vid_pid = ""
        if p.vid is not None and p.pid is not None:
            vid_pid = f" [VID:PID={p.vid:04X}:{p.pid:04X}]"
        print(f"  - {p.device} : {p.description}{vid_pid}")
    return list(ports)

def deteksi_port_esp32(verbose=True):
    ports = serial.tools.list_ports.comports()
    if not ports:
        if verbose:
            print("[!] Tidak ada port serial yang terdeteksi.")
        return None

    kandidat = []
    for p in ports:
        desc = (p.description or "").lower()
        mfg  = (p.manufacturer or "").lower()
        hwid = (p.hwid or "").lower()
        teks = f"{desc} {mfg} {hwid}"

        skor = 0
        if p.vid is not None and p.pid is not None:
            if (p.vid, p.pid) in ESP32_VID_PID:
                skor += 100
        for kw in ESP32_KEYWORDS:
            if kw in teks:
                skor += 50
                break
        if "bluetooth" in teks:
            skor -= 200

        if skor > 0:
            kandidat.append((skor, p))

    if not kandidat:
        non_bt = [p for p in ports
                  if "bluetooth" not in (p.description or "").lower()]
        if len(non_bt) == 1:
            if verbose:
                print(f"[i] Hanya ada 1 port non-Bluetooth: {non_bt[0].device}")
            return non_bt[0].device
        if verbose:
            print("[!] Port ESP32 tidak dapat dideteksi otomatis.")
        return None

    kandidat.sort(key=lambda x: x[0], reverse=True)
    if verbose:
        print("Kandidat port ESP32 (skor tertinggi = paling mungkin):")
        for skor, p in kandidat:
            print(f"  [{skor:>4}] {p.device} : {p.description}")
    return kandidat[0][1].device

# ============================================
# Koneksi serial
# ============================================
def buka_koneksi(port, baudrate=115200):
    try:
        ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)
        print(f"Terhubung ke ESP32 di {port} @ {baudrate} baud")
        return ser
    except serial.SerialException as e:
        print(f"Gagal membuka port {port}: {e}")
        return None

# ============================================
# Kirim perintah & baca balasan
# ============================================
def kirim_perintah(ser, perintah: str):
    """
    Mengirim perintah ke ESP32 (diakhiri newline).
    Perintah valid: '0', '1', '+', '-', 'PWM:xxx'
    """
    ser.write((perintah + "\n").encode("utf-8"))
    ser.flush()
    time.sleep(0.15)

    # Baca semua baris balasan yang tersedia
    while ser.in_waiting > 0:
        balasan = ser.readline().decode("utf-8", errors="ignore").strip()
        if balasan:
            print(f"ESP32: {balasan}")
        time.sleep(0.05)

# Wrapper perintah
def motor_on(ser):
    print(">> Motor ON")
    kirim_perintah(ser, "1")

def motor_off(ser):
    print(">> Motor OFF")
    kirim_perintah(ser, "0")

def kecepatan_naik(ser, step=DUTY_STEP):
    """Naikkan kecepatan motor sebanyak `step` (default 10)."""
    print(f">> Kecepatan +{step}")
    kirim_perintah(ser, "+")

def kecepatan_turun(ser, step=DUTY_STEP):
    """Turunkan kecepatan motor sebanyak `step` (default 10)."""
    print(f">> Kecepatan -{step}")
    kirim_perintah(ser, "-")

def set_pwm(ser, duty: int):
    """Set duty cycle langsung (0-255)."""
    duty = max(0, min(255, int(duty)))
    print(f">> Set PWM = {duty}")
    kirim_perintah(ser, f"PWM:{duty}")

# ============================================
# PROGRAM UTAMA
# ============================================
if __name__ == "__main__":
    print("=" * 50)
    list_serial_ports()
    print("=" * 50)

    PORT = deteksi_port_esp32()
    if PORT is None:
        print("Program dihentikan: port ESP32 tidak ditemukan.")
        sys.exit(1)
    print(f"\n>> Port ESP32 terpilih: {PORT}")

    esp32 = buka_koneksi(PORT, BAUDRATE)

    if esp32 is None:
        print("Koneksi gagal. Periksa kembali PORT dan kabel USB.")
    else:
        try:
            # ---- Demo urutan kontrol motor ----
            print("\n--- Mulai urutan kontrol motor ---")

            motor_on(esp32)
            time.sleep(2)

            # Naikkan kecepatan 3x
            for _ in range(3):
                kecepatan_naik(esp32)
                time.sleep(1)

            # Turunkan kecepatan 2x
            for _ in range(2):
                kecepatan_turun(esp32)
                time.sleep(1)

            # Set PWM langsung
            set_pwm(esp32, 150)
            time.sleep(2)

            motor_off(esp32)
            print("--- Urutan kontrol selesai ---\n")

            # ---- Mode interaktif ----
            print("Mode interaktif:")
            print("  '1'   = Motor ON")
            print("  '0'   = Motor OFF")
            print("  '+'   = Naikkan kecepatan (+10)")
            print("  '-'   = Turunkan kecepatan (-10)")
            print("  'p'   = Set PWM langsung (mis. p150)")
            print("  'q'   = Keluar")

            while True:
                cmd = input("Perintah: ").strip()

                if cmd == "q":
                    break
                elif cmd == "1":
                    motor_on(esp32)
                elif cmd == "0":
                    motor_off(esp32)
                elif cmd == "+":
                    kecepatan_naik(esp32)
                elif cmd == "-":
                    kecepatan_turun(esp32)
                elif cmd.lower().startswith("p") and cmd[1:].isdigit():
                    set_pwm(esp32, int(cmd[1:]))
                else:
                    print("Perintah tidak valid! Gunakan 1/0/+/-/p<angka>/q.")

        except KeyboardInterrupt:
            print("\nDihentikan oleh pengguna.")

        finally:
            try:
                motor_off(esp32)
            except Exception:
                pass
            esp32.close()
            print("Koneksi serial ditutup.")
```

### 6.3 Cara kerja

Firmware mengumpulkan karakter yang diterima ke dalam sebuah `String` sampai bertemu newline, lalu memproses perintahnya. Setiap perubahan duty dibatasi 0 sampai 255 dan diterapkan lewat `applyMotor()`, yang juga menyalakan LED jika duty lebih dari 0. Python mengirim perintah beserta newline, menunggu 0,15 detik, lalu membaca semua baris balasan yang tersedia.

### 6.4 Hasil urutan otomatis

Jejak duty cycle yang diharapkan dari urutan demonstrasi (dihitung dari logika firmware). Keluaran terminal pada Gambar 3 sesuai dengan jejak ini. Persentase dihitung dengan nilai/255.

| No | Perintah (balasan ESP32) | Duty | % (≈) | Catatan |
| --- | --- | --- | --- | --- |
| 1 | ON (Motor ON, duty = 200) | 200 | 78,4 |  |
| 2 | +10 (NAIK) | 210 | 82,4 |  |
| 3 | +10 (NAIK) | 220 | 86,3 |  |
| 4 | +10 (NAIK) | 230 | 90,2 |  |
| 5 | -10 (TURUN) | 220 | 86,3 |  |
| 6 | -10 (TURUN) | 210 | 82,4 |  |
| 7 | PWM:150 | 150 | 58,8 | set langsung |
| 8 | OFF (Motor OFF) | 0 | 0 |  |

### 6.5 Hasil mode interaktif

Hasil mode interaktif (balasan dari terminal pada Gambar 3 dan pengamatan motor):

| No | Perintah | Duty / balasan ESP32 | Pengamatan motor |
| --- | --- | --- | --- |
| 1 | `0` lalu `+` (saat motor OFF) | Duty = 10 | Motor diam |
| 2 | `1` | Motor ON, duty = 10 (nilai duty yang ada dipakai, bukan 200) | Motor diam |
| 3 | `+` | Duty = 20 | Motor diam |
| 4 | `p200` | Set duty = 200 | Motor diam (belum berputar pada 200) |
| 5 | `+` tiga kali | Duty 210, 220, 230 | Motor diam pada 210 dan 220, mulai berputar pada 230 |
| 6 | `-` tiga kali | Duty 220, 210, 200 | Motor tetap berputar sampai duty 200 (belum mencapai ambang berhenti) |
| 7 | `p100`, `p150`, `p200` | Set duty = 100, 150, 200 | Motor tidak berputar pada ketiga perintah `p` |
| 8 | `0` | Motor OFF, duty = 0 | Motor diam |
| 9 | `q` | Motor OFF, duty = 0, koneksi serial ditutup | Program keluar |

![Gambar 3. Keluaran kontrol naik/turun kecepatan](gambar/percobaan-2/gambar3.png)

*Gambar 3. Keluaran kontrol naik/turun kecepatan*

![Gambar 4. Kit saat motor ON (LED biru menyala); tambahkan foto per nilai duty jika ada](gambar/percobaan-2/gambar4.jpg)

*Gambar 4. Kit saat motor ON (LED biru menyala); tambahkan foto per nilai duty jika ada*

Tabel pengamatan perilaku motor (isi dari percobaan):

| Duty | Motor berputar? | Pengamatan |
| --- | --- | --- |
| 10 | Tidak | Diamati pada langkah 1 sampai 2 |
| 50 | Tidak | Tidak diuji langsung; di bawah ambang |
| 100 | Tidak | Diamati pada langkah 7 |
| 150 | Tidak | Diamati pada langkah 7 (di bawah ambang mulai 200) |
| 200 | Bergantung arah | Berputar saat naik bertahap dari 0 (6.6); diam saat diset langsung dari duty rendah (langkah 4); tetap berputar saat turun dari 230 (langkah 6) |
| 230 | Ya | Mulai berputar pada langkah 5 |
| 255 | Tidak diuji | Di atas ambang mulai; tidak diukur langsung |

### 6.6 Pengukuran dead zone dan histeresis

Dengan firmware `imclab_naik_turun.ino` yang benar, duty diubah melalui Serial Monitor sambil mengamati putaran motor. Pengukuran dilakukan satu kali (tanpa pengulangan), dengan daya motor dari USB.

| Pengukuran | Duty | % (≈) | Cara |
| --- | --- | --- | --- |
| Motor **mulai berputar** saat duty dinaikkan dari 0 | 200 | 78,4 | naik dari 0 |
| Motor **mulai berputar** pada percobaan interaktif (6.5) | 230 | 90,2 | dari duty 20, `p200`, lalu `+` tiga kali |
| Motor **berhenti** saat duty diturunkan dari 200 | 130 | 51,0 | turun dari 200 |

Ambang mulai berputar tidak tetap: 200 pada pengukuran awal dan 230 pada percobaan interaktif, karena nilai itu bergantung pada kondisi awal dan tegangan suplai dari USB. Selisih ambang mulai (200) dan ambang berhenti (130) adalah 70 satuan duty (sekitar 27% dari skala 0 sampai 255). Pada pengujian lain, perintah `PWM:150` yang diberikan langsung saat motor berputar pada duty 200 membuat motor berhenti. Hal ini lebih tinggi daripada ambang 130 yang didapat dengan menurunkan duty bertahap, sehingga ambang berhenti dapat bergantung pada cara duty diturunkan dan pada tegangan suplai. LED GPIO 2 tetap menyala selama duty lebih dari 0 karena LED mengikuti nilai duty, bukan putaran motor.

### 6.7 Uji ketidakcocokan firmware dan skrip

Pada salah satu sesi, `naik_turun.py` dijalankan ketika ESP32 masih memuat firmware Modul 1 (`on_off_Motor`), bukan `imclab_naik_turun.ino`. Hasilnya berguna untuk memahami protokol: ESP32 hanya membalas "LED is on !!!" atau "LED is off !!!", dan tidak pernah membalas "Kecepatan NAIK, duty = ...".

![Gambar 5. Urutan otomatis `naik_turun.py` terhadap firmware on_off_Motor](gambar/percobaan-2/gambar5.png)

*Gambar 5. Urutan otomatis `naik_turun.py` terhadap firmware on_off_Motor*

![Gambar 6. Mode interaktif `naik_turun.py` terhadap firmware on_off_Motor](gambar/percobaan-2/gambar6.png)

*Gambar 6. Mode interaktif `naik_turun.py` terhadap firmware on_off_Motor*

| Dikirim Python | Dibaca firmware (per karakter) | Balasan terekam |
| --- | --- | --- |
| `1` + newline | `1` | LED is on !!! |
| `+` / `-` + newline | `+` / `-` (tidak dikenal) | tidak ada balasan |
| `PWM:150` + newline | `1`, `5`, `0` (dan huruf lain diabaikan) | LED is on !!! lalu LED is off !!! |
| `PWM:100` + newline | `1`, `0`, `0` | LED is on !!! lalu LED is off !!! dua kali |
| `PWM:200` + newline | `2`, `0`, `0` | LED is off !!! dua kali |
| `0` + newline | `0` | LED is off !!! |

Firmware Modul 1 memproses setiap karakter yang masuk secara terpisah. Karakter `1` memicu ON dan `0` memicu OFF, sehingga angka di dalam `PWM:150` ikut terbaca sebagai perintah. Karakter `+`, `-`, huruf, dan newline tidak dikenali dan diabaikan. Jadi balasan "Kecepatan NAIK, duty = ..." dapat dipakai sebagai penanda bahwa firmware `imclab_naik_turun.ino` benar-benar berjalan di ESP32. Hasil Percobaan B yang valid diambil setelah firmware itu diunggah.

## 7. Analisis

1. **Protokol berbasis baris.** Firmware Modul 1 membaca satu karakter, sedangkan firmware Modul 2 membaca satu baris. Karena itu Python menambahkan newline pada setiap perintah. Perintah multi-karakter seperti `PWM:150` hanya dapat dibedakan dengan cara ini.
1. **Banner awal muncul terlambat.** Baris "ESP32 Motor Controller siap." dan petunjuk perintah baru terbaca bersama balasan perintah pertama, karena ESP32 reset saat port dibuka dan balasannya baru dibaca setelah perintah dikirim.
1. **Duty 10 setelah `+` saat motor OFF.** Pada mode interaktif, perintah `+` ketika motor mati menaikkan duty dari 0 ke 10 dan langsung menerapkannya. Selanjutnya perintah `1` tidak mengembalikan duty ke 200, karena `MotorOn()` hanya menetapkan 200 jika duty bernilai 0; hasil yang diharapkan "Motor ON, duty = 10" (cocokkan dengan keluaran kamu). Ini perilaku firmware yang perlu dicatat: `+` berfungsi sebagai penyalaan motor pada duty rendah. Perbaikan yang mungkin: abaikan `+` dan `-` saat motor OFF, atau gunakan nilai awal 200 pada perintah `+`.
1. **Parameter `step` di Python hanya informatif.** Fungsi `kecepatan_naik(ser, step)` hanya mencetak nilai step, sedangkan yang dikirim selalu `+`, dan besar langkah ditentukan firmware (`DUTY_STEP = 10`). Mengubah `step` di Python tidak mengubah kecepatan.
1. **Sumber kebenaran ada di ESP32.** Python tidak menyimpan nilai duty; nilai sebenarnya hanya diketahui dari teks balasan. Pengembangan lanjutan dapat mengurai balasan "duty = ..." agar Python bisa menampilkan atau mencatat duty secara terstruktur.
1. **Perbedaan versi core ESP32.** Kode dosen memakai `ledcSetup()`, `ledcAttachPin()`, dan `ledcWrite(kanal, nilai)` yang hanya ada di Arduino-ESP32 core 2.x. Pada core 3.x fungsinya diganti `ledcAttach(pin, freq, resolusi)` dan `ledcWrite(pin, nilai)`, sehingga kode asli gagal dikompilasi (error "too few arguments"). Untuk itu ditambahkan fungsi `pwmSetup()` dan `pwmWrite()` yang memilih API sesuai versi core; logika kendali tidak berubah.
1. **Batas 0 sampai 255.** `constrain` pada kode dan pembatasan `max(0, min(255, ...))` di Python mencegah nilai di luar rentang 8 bit.
1. **Keamanan saat keluar.** Blok `finally` selalu mengirim `0` sebelum menutup port, sehingga motor tidak tetap berputar bila program dihentikan dengan Ctrl-C atau perintah `q`.
1. **Hubungan duty dan putaran.** Pada duty rendah (misalnya 10 sampai 40) motor DC umumnya belum cukup bertenaga untuk mulai berputar. Pengukuran pada bagian 6.6 mendukung hal ini: motor baru mulai berputar pada duty 200 saat dinaikkan dari 0, tetapi setelah berputar baru berhenti pada duty 130 saat diturunkan. Perbedaan dua ambang (histeresis) sesuai dengan gesekan statis yang lebih besar daripada gesekan kinetis, dan ambangnya juga dipengaruhi tegangan suplai; dengan daya dari USB tegangan efektif ke motor relatif kecil. Pada duty di antara dua ambang, motor dapat berputar atau diam tergantung kondisi sebelumnya.

## 8. Kesimpulan

- Motor DC iMCLab berhasil dikendalikan dari Python; port ESP32 (COM11) terdeteksi otomatis dan port Bluetooth diabaikan.
- Perintah `1`, `0`, `+`, `-`, dan `PWM:xxx` berjalan sesuai rancangan: duty berubah 200 → 230 → 210 → 150 → 0.
- Motor mulai berputar pada duty 200 sampai 230 (naik) dan berhenti pada duty 130 (turun dari 200), menunjukkan dead zone dan histeresis.
- Temuan: perintah `+` saat motor OFF menyalakan duty rendah dan parameter `step` di Python tidak berpengaruh; keduanya dapat diperbaiki pada pengembangan berikutnya.
