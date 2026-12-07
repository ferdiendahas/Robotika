# Objek yang bisa dideteksi

Model `yolov8n.pt` sudah dilatih di dataset **COCO (80 kelas)**. Tanpa training ulang, robot langsung mengenali kelas berikut (nama Inggris = nama yang dipakai di `--stop` / `--avoid`).

## Peran default di `robot_hybrid.py`
| Peran | Kelas | Perilaku robot |
|---|---|---|
| **STOP** | person, dog, cat, bicycle, motorcycle, car | berhenti (`0`) bila objek dekat |
| **KANAN** | bottle (botol minum) | belok kanan (`3`), posisi di frame tidak berpengaruh |
| **KIRI** | cell phone (HP) | belok kiri (`2`), posisi di frame tidak berpengaruh |
| **HINDAR** | chair, couch, bench, potted plant, cup, backpack, suitcase, dining table, tv, laptop, bed, teddy bear | tengah → stop+belok kiri (`5`), kiri → belok kanan (`3`), kanan → belok kiri (`2`) |
| **PANTAU** | semua kelas lain | hanya dicatat (snapshot + log), robot tidak berubah gerak |

"Dekat" = luas kotak ≥ 12% frame (`--near`). Ubah peran lewat `--stop`, `--avoid`, `--kanan`, dan `--kiri`. Prioritas: STOP > KANAN/KIRI > HINDAR > maju. Bila botol dan HP terlihat bersamaan, yang kotaknya lebih besar (lebih dekat) menang.

## 80 kelas COCO
- **Orang & kendaraan:** person (orang), bicycle (sepeda), car (mobil), motorcycle (motor), airplane (pesawat), bus, train (kereta), truck (truk), boat (kapal)
- **Jalan & luar ruang:** traffic light (lampu lalu lintas), fire hydrant (hidran), stop sign (rambu stop), parking meter, bench (bangku)
- **Hewan:** bird, cat, dog, horse, sheep, cow, elephant, bear, zebra, giraffe
- **Barang bawaan:** backpack (ransel), umbrella (payung), handbag (tas tangan), tie (dasi), suitcase (koper)
- **Olahraga:** frisbee, skis, snowboard, sports ball (bola), kite (layang-layang), baseball bat, baseball glove, skateboard, surfboard, tennis racket
- **Dapur & makan:** bottle (botol), wine glass, cup (cangkir), fork, knife, spoon, bowl (mangkuk)
- **Makanan:** banana, apple, sandwich, orange, broccoli, carrot, hot dog, pizza, donut, cake
- **Furnitur:** chair (kursi), couch (sofa), potted plant (tanaman pot), bed (kasur), dining table (meja makan), toilet
- **Elektronik:** tv, laptop, mouse, remote, keyboard, cell phone (HP), microwave, oven, toaster, sink (wastafel), refrigerator (kulkas)
- **Lain-lain:** book (buku), clock (jam), vase (vas), scissors (gunting), teddy bear (boneka), hair drier, toothbrush

## Yang TIDAK bisa
**Tong sampah, galon, ember** tidak ada di COCO. Itu kelas custom pada paper contoh dosen (7 kelas: botol, kursi, manusia, pot, galon, tong sampah, ember). Untuk itu perlu dataset sendiri (±150 gambar/kelas, label di Roboflow) dan training YOLOv8n, lalu `--model best.pt`. Kalau tidak sempat, pakai kelas COCO yang paling dekat: `bottle`, `chair`, `potted plant`, `person`.

## Rekomendasi untuk demo di ruang kelas
person, bottle, cell phone, chair, cup, potted plant, backpack, laptop. Semuanya akurat untuk yv8n dan mudah disiapkan.
