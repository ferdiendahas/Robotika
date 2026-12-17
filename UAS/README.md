# Robot BNU Gen 2 — AI Kendali + Surveillance dengan YOLOv8

Tugas UAS Robotika (UPN "Veteran" Jawa Timur). Robot mendeteksi objek lewat webcam memakai **YOLOv8n**, lalu:

- **AI untuk Kendali**: robot berhenti, belok, atau maju sesuai kelas objek yang terlihat.
- **AI untuk Surveillance**: objek dihitung per kelas, foto dan log disimpan saat objek baru muncul.

```
Webcam laptop → YOLOv8n → keputusan (aturan per kelas) → USB serial → ESP32 → L298N → motor
                       ↘ surveillance: hitung objek, snapshot, log CSV
```

## Dokumen & demo

Draf paper, slide presentasi, dan video demo ada di Google Drive:

**https://drive.google.com/drive/folders/1qIaO4xcx1JsC5DZA-v7pQyAJ-z7hAAih**

| Isi folder Drive | Keterangan |
|---|---|
| Draf paper | laporan tugas UAS (format paper) |
| Slide presentasi | bahan presentasi di kelas |
| Video demo | rekaman robot berjalan: stop, belok kanan/kiri, mode cepat |

Dipakai sebagai cadangan kalau berkasnya tidak bisa dibuka langsung dari repo ini (GitHub tidak menampilkan pratinjau PPT dan menolak memutar video besar).

## Daftar isi

- [Isi folder](#isi-folder)
- [Perangkat](#perangkat)
- [Instalasi](#instalasi)
- [Cara penggunaan](#cara-penggunaan) — [kamera HP](#memakai-kamera-hp), [jarak berhenti](#mengatur-jarak-berhenti), [kecepatan adaptif](#kecepatan-adaptif), [aturan keputusan](#aturan-keputusan), [opsi](#opsi)
- [Hasil run](#hasil-run)
- [Masalah umum](#masalah-umum)
- [Keselamatan](#keselamatan)
- [Catatan](#catatan)

## Isi folder

```
firmware/Robot/Robot.ino     firmware ESP32 (dari dosen; PWM diperbaiki agar jalan di core 2.x dan 3.x)
scripts/robot_hybrid.py      program utama: kendali + surveillance
scripts/robot_yolo_stop.py   versi sederhana: ada objek → stop, tidak ada → maju
scripts/manual_control.py    tes firmware lewat keyboard (tanpa YOLO)
OBJEK.md                     daftar objek yang bisa dideteksi dan perannya
requirements.txt             dependensi Python (ffmpeg dipakai untuk --source berbasis nama)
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

Firmware harus di-upload ulang kalau sebelumnya memakai versi lama: perintah `6` (PWM normal) dan `7` (PWM cepat) baru ditambahkan untuk fitur `--ngebut`. Tanpa upload ulang, ESP32 mengabaikan kedua perintah itu dan robot tetap jalan di kecepatan tetap — tidak error, hanya tidak bertambah cepat.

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
Jendela webcam muncul dengan bounding box. Tekan **q** untuk keluar, **c** untuk ganti kamera.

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

### Memakai kamera HP

**Pakai nama kamera, bukan indeks.** OpenCV di macOS hanya melihat sebagian perangkat (di laptop ini 1 dari 3), sehingga iPhone sering tidak pernah muncul sebagai indeks. Karena itu `--source` juga menerima potongan nama, dan frame diambil lewat ffmpeg yang melihat semua perangkat AVFoundation:

```bash
python scripts/robot_hybrid.py --list-kamera      # lihat nama perangkat yang ada
python scripts/robot_hybrid.py --source hp        # iPhone (alias untuk "iphone")
```

`hp` dan `phone` otomatis dipetakan ke `iphone`. Nama lain boleh ditulis sebagian, misalnya `--source "Desk View"`. Angka tetap berarti indeks OpenCV (`--source 0` = kamera laptop), dan path file tetap dibaca sebagai video.

Syarat agar iPhone muncul: Continuity Camera aktif (iPhone → Settings → General → AirPlay & Continuity), Apple ID sama, Wi-Fi + Bluetooth hidup, iPhone landscape, terkunci, diam, dekat laptop. Pastikan namanya sudah terlihat di `--list-kamera` sebelum menjalankan robot.

Catatan jalur ffmpeg: resolusi dibaca apa adanya dari perangkat (iPhone/webcam Mac sering portrait, misalnya 1080x1920 — tidak masalah untuk YOLO), dan 12 frame pertama dibuang karena auto-exposure masih gelap. Tombol `c` hanya berlaku untuk sumber indeks OpenCV, tidak untuk sumber berbasis nama.


### Mengatur jarak berhenti

Secara default "dekat" diukur dari luas kotak (`--near`). Supaya bisa diatur dalam sentimeter, jarak diperkirakan dari tinggi kotak dan tinggi nyata objek (orang 1,70 m, botol 25 cm, HP 15 cm, dst.).

```bash
python scripts/robot_hybrid.py --jarak-stop 80                  # berhenti bila orang < 80 cm
python scripts/robot_hybrid.py --jarak-stop 80 --jarak-belok 60  # + botol/HP memicu belok di bawah 60 cm
```

Label kotak otomatis berubah dari persen menjadi `person 74cm`, jadi ambangnya bisa dicocokkan sambil melihat jendela.

**Kalibrasi** (sekali saja, agar angka cm-nya akurat). Taruh satu objek yang tinggi nyatanya ada di tabel, misalnya botol, tepat 100 cm dari kamera, lalu:

```bash
python scripts/robot_hybrid.py --port none --kalibrasi 100
```
Tekan `q`, lalu pakai angka yang disarankan di setiap run berikutnya: `--fokus 540`.

Perkiraan jarak ini monokuler, jadi akurasinya terbatas: objek yang terpotong tepi frame terbaca lebih jauh dari seharusnya, dan objek yang ukurannya tidak standar (anak kecil, botol 1,5 L) akan menyimpang. Untuk kelas yang tinggi nyatanya tidak ada di tabel, ambang luas `--near` tetap dipakai. Jangan jadikan ini satu-satunya pengaman tabrakan.

### Kecepatan adaptif

PWM tidak lagi melompat antara dua nilai. Targetnya ditentukan oleh seberapa dekat objek terdekat (`prox`: 0 = tidak ada objek, 1 = sudah di ambang `--near` atau `--jarak-stop`), lalu perubahannya dibatasi `--ramp` PWM per detik:

| Keadaan | Target PWM |
|---|---|
| jalur kosong ≥ `--ngebut` detik | 255 |
| objek terlihat, luas kotak 2% dari ambang | 248 |
| objek di 50% ambang | 235 |
| objek di 75% ambang | 225 |
| objek mencapai ambang, atau robot berhenti/belok | 215 |

Jadi robot melambat **sebelum** objeknya cukup dekat untuk memicu perintah berhenti. Dengan `--ramp 80`, perjalanan 255 → 215 memakan sekitar setengah detik; pakai `--ramp 40` kalau ingin lebih landai.

Mode cepat hanya aktif saat jalur kosong, dan PWM dikembalikan ke `--pwm-normal` begitu ada objek atau saat program keluar.

### Aturan keputusan

Hanya objek "dekat" (luas kotak ≥ `--near` dari frame) yang memengaruhi gerak robot.

| Objek | Perintah | Aksi robot |
|---|---|---|
| **person** | `0` / `3` / `2` | tengah: berhenti. Kanan: belok kanan. Kiri: belok kiri (mengikuti orang) |
| dog, cat, bicycle, motorcycle, car | `0` | berhenti |
| bottle (botol minum) | `3` | belok kanan |
| cell phone (HP) | `2` | belok kiri |
| chair, couch, bench, potted plant, cup, backpack, dll. | `5` / `3` / `2` | tengah: berhenti lalu belok kiri. Kiri: belok kanan. Kanan: belok kiri |
| tidak ada objek dekat | `1` | maju |
| jalur kosong > `--ngebut` detik | `v255` | PWM naik bertahap ke `--pwm-cepat` |
| objek mulai terlihat dan mendekat | `v2xx` | PWM turun bertahap, makin dekat makin pelan |
| berhenti atau belok | `v215` | PWM kembali ke `--pwm-normal` |

Prioritas: IKUT > STOP > botol/HP > HINDAR > maju; `--prio belok` menukar STOP dengan botol/HP. Dalam satu peran, objek terdekat (kotak terbesar) yang menang. Objek lain tetap dipantau (surveillance) tanpa mengubah gerak.

Operator yang memegang botol/HP otomatis terdeteksi sebagai `person` dan memicu STOP, sehingga belok tidak pernah jalan. Untuk demo, abaikan operator:

```bash
python scripts/robot_hybrid.py --abaikan person --near 0.12 --near-belok 0.04
```

Label tiap kotak menampilkan luas kotak dalam persen untuk mengkalibrasi `--near` dan `--near-belok` langsung dari jendela webcam. Detail kelas: [OBJEK.md](OBJEK.md).

### Opsi

| Opsi | Default | Fungsi |
|---|---|---|
| `--port` | `auto` | `auto`, `none` (dry-run), atau nama port |
| `--baud` | `115200` | baud rate serial, harus sama dengan firmware |
| `--source` | `0` | indeks OpenCV, nama kamera (`hp`, `"Desk View"`), atau path video |
| `--list-kamera` | — | tampilkan indeks kamera **dan** nama perangkat ffmpeg, lalu keluar |
| `--conf` | `0.5` | ambang keyakinan deteksi |
| `--near` | `0.12` | luas kotak minimal agar dianggap dekat |
| `--near-belok` | `0.04` | ambang dekat khusus kelas belok (botol/HP kotaknya kecil) |
| `--jarak-stop` | `0` | berhenti bila objek STOP lebih dekat dari N cm (0 = pakai `--near`) |
| `--jarak-belok` | `0` | belok bila botol/HP lebih dekat dari N cm |
| `--fov` | `60` | sudut pandang horizontal kamera, dasar perhitungan jarak |
| `--fokus` | `0` | panjang fokus piksel hasil `--kalibrasi`, menimpa `--fov` |
| `--kalibrasi` | `0` | mode kalibrasi: objek ditaruh tepat N cm, program cetak `--fokus` |
| `--abaikan` | kosong | kelas yang tidak memengaruhi gerak, tetap dicatat surveillance |
| `--prio` | `stop` | `stop` = STOP menang. `belok` = botol/HP menang walau ada orang di frame |
| `--hold` | `3` | frame berurutan sebelum ganti perintah (anti-kedip) |
| tombol `c` | — | ganti kamera saat program berjalan (hanya untuk sumber kamera) |
| `--stop`, `--avoid` | lihat `OBJEK.md` | daftar kelas, pisah koma |
| `--kanan`, `--kiri` | `bottle`, `cell phone` | kelas pemicu belok |
| `--ikut` | `person` | kelas IKUT: tengah berhenti, kanan belok kanan, kiri belok kiri |
| `--ngebut` | `2.0` | detik jalur kosong sebelum PWM dinaikkan. `0` = matikan |
| `--pwm-normal` | `215` | PWM saat ada objek, berhenti, atau belok |
| `--pwm-cepat` | `255` | PWM saat jalur benar-benar kosong |
| `--ramp` | `80` | batas perubahan PWM per detik; kecilkan agar makin halus |
| `--model` | `yolov8n.pt` | ganti ke model custom (`best.pt`) |
| `--gap` | `3.0` | detik tanpa objek sebelum dianggap muncul lagi |

## Hasil run

- `logs/hybrid_<waktu>.csv`: waktu, FPS, latensi, jumlah objek, kelas, perintah, alasan, perubahan kecepatan
- `logs/events_<waktu>.csv`: kejadian objek muncul (surveillance)
- `snapshots/*.jpg`: foto saat objek baru muncul

## Masalah umum

| Gejala | Solusi |
|---|---|
| `Resource busy` / port tidak bisa dibuka | Tutup Serial Monitor Arduino |
| `Port robot tidak ketemu` | Pakai kabel USB data, pasang driver CP210x/CH340, atau `--port` manual |
| Kamera tidak terbuka | Cek izin kamera, tutup aplikasi lain, coba `--source 1` |
| `Hanya kamera indeks 0 yang tersedia` saat tekan `c` | OpenCV memang hanya melihat sebagian perangkat. Jangan pakai indeks untuk HP — pakai `--source hp` |
| `Kamera 'hp' tidak ada` | iPhone belum terdaftar di macOS. `--list-kamera` akan memperlihatkan perangkat apa saja yang ffmpeg lihat; kalau iPhone tidak ada di situ, masalahnya di sisi iPhone (Continuity Camera mati, beda Apple ID, Bluetooth mati, iPhone tidak landscape/terkunci), bukan di kode |
| **Yang terbuka kamera iPhone, bukan kamera laptop** | Continuity Camera macOS mendaftarkan iPhone sebagai webcam dan bisa merebut indeks `0`. Jalankan `--list-kamera` lalu pilih indeks kamera laptop, atau matikan di iPhone: Settings → General → AirPlay & Continuity → **Continuity Camera** off |
| Robot tidak bergerak padahal perintah terkirim | Cek GND bersama, baterai motor, kabel ENA/ENB |
| Robot kedip jalan–berhenti | Naikkan `--hold`, turunkan `--conf` |
| HP atau botol tidak terdeteksi | Dekatkan ke kamera (30–50 cm), turunkan `--conf 0.4` |
| **Botol/HP tidak pernah memicu belok** | Anda ikut terlihat kamera dan `person` berperan IKUT yang prioritasnya di atas botol/HP. Pakai `--abaikan person` saat mendemokan botol/HP. Angka `%` atau `cm` di label kotak menunjukkan kenapa objek belum dianggap dekat |

## Keselamatan

Mode cepat hanya aktif saat jalur kosong. Tetap uji pertama dengan roda terangkat, karena robot jadi lebih cepat justru ketika tidak melihat apa-apa.

Firmware tidak punya failsafe: bila program Python berhenti mendadak, robot melanjutkan perintah terakhir. Perintah belok berlangsung sampai ada perintah baru. Uji pertama selalu dengan roda terangkat.

## Catatan

- Model `yolov8n.pt` dilatih di COCO (80 kelas) dan dipakai apa adanya, tanpa training ulang. Tong sampah, galon, dan ember tidak termasuk.
- `Robot.ino` aslinya memakai `ledcSetup/ledcAttachPin` (core 2.x) sehingga gagal compile di core 3.x. Logika perintah tidak diubah.
- Script contoh dosen memanggil `ser.write` di dalam loop tiap kotak dan tidak mengirim apa pun saat tidak ada objek. Keduanya diperbaiki di versi ini.
