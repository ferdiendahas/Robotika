# Robot BNU Gen 2 — AI Kendali + Surveillance dengan YOLOv8

Tugas UAS Robotika (UPN "Veteran" Jawa Timur). Robot mendeteksi objek lewat webcam memakai **YOLOv8n**, lalu:

- **AI untuk Kendali**: robot berhenti, belok, atau maju sesuai kelas objek yang terlihat.
- **AI untuk Surveillance**: objek dihitung per kelas, foto dan log disimpan saat objek baru muncul.

```
Webcam laptop → YOLOv8n → keputusan (aturan per kelas) → USB serial → ESP32 → L298N → motor
                       ↘ surveillance: hitung objek, snapshot, log CSV
```

## Isi folder

```
firmware/Robot/Robot.ino     firmware ESP32 (dari dosen; PWM diperbaiki agar jalan di core 2.x dan 3.x)
scripts/robot_hybrid.py      program utama: kendali + surveillance
scripts/robot_yolo_stop.py   versi sederhana: ada objek → stop, tidak ada → maju
scripts/manual_control.py    tes firmware lewat keyboard (tanpa YOLO)
OBJEK.md                     daftar objek yang bisa dideteksi dan perannya
requirements.txt             dependensi Python
logs/  snapshots/            hasil run (CSV dan foto)
```

## Perangkat

| Komponen | Keterangan |
|---|---|
| Robot | BNU Gen 2 (ESP32 + driver L298N + 2 motor DC) |
| Pin motor | kiri: IN1=22, IN2=23, ENA=21. Kanan: IN1=17, IN2=18, ENB=16 |
| Kabel | USB data ESP32 ↔ laptop. GND baterai, L298N, dan ESP32 disatukan |
| Webcam | bawaan laptop atau USB |

Cocokkan pin dengan kabel di robot sebelum menyalakan motor.

## Instalasi

**1. Firmware.** Arduino IDE → buka `firmware/Robot/Robot.ino` → Board **ESP32 Dev Module** → pilih port → Upload. Setelah itu **tutup Serial Monitor**.

**2. Python.**

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Model `yolov8n.pt` terunduh otomatis saat pertama dijalankan (butuh internet sekali). macOS: izinkan kamera untuk Terminal (System Settings → Privacy & Security → Camera).

## Cara penggunaan

Ikuti urutannya. Pada langkah 1 sampai 3, **angkat robot sampai roda tidak menyentuh lantai**.

**1. Tes tanpa robot (dry-run).** Tidak butuh ESP32, hanya webcam.

```bash
python scripts/robot_hybrid.py --port none --near 0.05
```
Jendela webcam muncul dengan bounding box. Tekan **q** untuk keluar.

**2. Tes firmware** (ESP32 terhubung).

```bash
python scripts/manual_control.py
```
Ketik `1` maju, `2` kiri, `3` kanan, `4` mundur, `0` stop, `q` keluar.

**3. Jalankan dengan robot** (roda terangkat).

```bash
python scripts/robot_hybrid.py --near 0.05
python scripts/robot_hybrid.py --port /dev/cu.usbserial-0001 --near 0.05    # port manual (Windows: COM11)
```

**4. Robot di lantai.** Jalur kosong, siap menekan **q** atau mematikan baterai.

Saat keluar, robot otomatis dikirimi perintah STOP dan ringkasan objek dicetak di terminal.

### Aturan keputusan

Hanya objek "dekat" (luas kotak ≥ `--near` dari frame) yang memengaruhi gerak robot.

| Objek | Perintah | Aksi robot |
|---|---|---|
| person, dog, cat, bicycle, motorcycle, car | `0` | berhenti |
| bottle (botol minum) | `3` | belok kanan |
| cell phone (HP) | `2` | belok kiri |
| chair, couch, bench, potted plant, cup, backpack, dll. | `5` / `3` / `2` | tengah: berhenti lalu belok kiri. Kiri: belok kanan. Kanan: belok kiri |
| tidak ada objek dekat | `1` | maju |

Prioritas: STOP > botol/HP > HINDAR > maju; `--prio belok` menukar dua yang pertama. Dalam satu peran, objek terdekat (kotak terbesar) yang menang. Objek lain tetap dipantau (surveillance) tanpa mengubah gerak.

Operator yang memegang botol/HP otomatis terdeteksi sebagai `person` dan memicu STOP, sehingga belok tidak pernah jalan. Untuk demo, abaikan operator:

```bash
python scripts/robot_hybrid.py --abaikan person --near 0.12 --near-belok 0.04
```

Label tiap kotak menampilkan luas kotak dalam persen untuk mengkalibrasi `--near` dan `--near-belok` langsung dari jendela webcam. Detail kelas: [OBJEK.md](OBJEK.md).

### Opsi

| Opsi | Default | Fungsi |
|---|---|---|
| `--port` | `auto` | `auto`, `none` (dry-run), atau nama port |
| `--source` | `0` | indeks kamera atau path video |
| `--conf` | `0.5` | ambang keyakinan deteksi |
| `--near` | `0.12` | luas kotak minimal agar dianggap dekat |
| `--near-belok` | `0.04` | ambang dekat khusus kelas belok (botol/HP kotaknya kecil) |
| `--abaikan` | kosong | kelas yang tidak memengaruhi gerak, tetap dicatat surveillance |
| `--prio` | `stop` | `stop` = STOP menang. `belok` = botol/HP menang walau ada orang di frame |
| `--hold` | `3` | frame berurutan sebelum ganti perintah (anti-kedip) |
| `--stop`, `--avoid` | lihat `OBJEK.md` | daftar kelas, pisah koma |
| `--kanan`, `--kiri` | `bottle`, `cell phone` | kelas pemicu belok |
| `--model` | `yolov8n.pt` | ganti ke model custom (`best.pt`) |
| `--gap` | `3.0` | detik tanpa objek sebelum dianggap muncul lagi |

## Hasil run

- `logs/hybrid_<waktu>.csv`: waktu, FPS, latensi, jumlah objek, kelas, perintah, alasan
- `logs/events_<waktu>.csv`: kejadian objek muncul (surveillance)
- `snapshots/*.jpg`: foto saat objek baru muncul

## Masalah umum

| Gejala | Solusi |
|---|---|
| `Resource busy` / port tidak bisa dibuka | Tutup Serial Monitor Arduino |
| `Port robot tidak ketemu` | Pakai kabel USB data, pasang driver CP210x/CH340, atau `--port` manual |
| Kamera tidak terbuka | Cek izin kamera, tutup aplikasi lain, coba `--source 1` |
| Robot tidak bergerak padahal perintah terkirim | Cek GND bersama, baterai motor, kabel ENA/ENB |
| Robot kedip jalan–berhenti | Naikkan `--hold`, turunkan `--conf` |
| HP atau botol tidak terdeteksi | Dekatkan ke kamera (30–50 cm), turunkan `--conf 0.4` |
| **Perintah cuma `1` dan `0`, tidak pernah belok** | Anda ikut terlihat kamera, `person` ada di daftar STOP dan STOP menang atas belok. Pakai `--abaikan person` (operator diabaikan) atau `--prio belok`. Angka `%` di label kotak = luas kotak; kalau botol di bawah `--near-belok`, dekatkan atau turunkan nilainya |

## Keselamatan

Firmware tidak punya failsafe: bila program Python berhenti mendadak, robot melanjutkan perintah terakhir. Perintah belok berlangsung sampai ada perintah baru. Uji pertama selalu dengan roda terangkat.

## Catatan

- Model `yolov8n.pt` dilatih di COCO (80 kelas) dan dipakai apa adanya, tanpa training ulang. Tong sampah, galon, dan ember tidak termasuk.
- `Robot.ino` aslinya memakai `ledcSetup/ledcAttachPin` (core 2.x) sehingga gagal compile di core 3.x. Logika perintah tidak diubah.
- Script contoh dosen memanggil `ser.write` di dalam loop tiap kotak dan tidak mengirim apa pun saat tidak ada objek. Keduanya diperbaiki di versi ini.
