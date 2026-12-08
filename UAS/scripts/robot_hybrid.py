"""Hybrid: AI untuk Kendali + AI untuk Surveillance, satu pipeline YOLOv8.

  Kendali      : YOLO -> aturan per kelas + posisi (kiri/tengah/kanan) + dekat/jauh -> perintah robot
  Surveillance : YOLO -> hitung objek per kelas, snapshot + log kejadian saat objek baru muncul

Aturan kendali (hanya objek yang "dekat": luas kotak >= --near dari frame):
  kelas STOP  (mis. person)         -> '0' berhenti
  kelas KANAN (bottle)              -> '3' belok kanan   (botol minum)
  kelas KIRI  (cell phone)          -> '2' belok kiri    (HP)
  kelas AVOID (mis. chair)          -> tengah '5' (berhenti lalu belok kiri), kiri '3' (belok kanan), kanan '2' (belok kiri)
  selain itu / tidak ada objek      -> '1' maju
Kelas lain tetap dipantau (surveillance) tapi tidak mengubah gerak robot.

  python scripts/robot_hybrid.py --port none                 # dry-run, webcam
  python scripts/robot_hybrid.py --port none --source video.mp4
  python scripts/robot_hybrid.py                              # robot, auto port
"""
import argparse, contextlib, csv, math, os, re, subprocess, sys, time
from collections import defaultdict

STOP_DEFAULT = {"dog", "cat", "bicycle", "motorcycle", "car"}
FOLLOW_DEFAULT = {"person"}       # tengah -> berhenti, kanan -> belok kanan, kiri -> belok kiri
AVOID_DEFAULT = {"chair", "couch", "bench", "potted plant", "cup", "backpack", "suitcase",
                 "dining table", "tv", "laptop", "bed", "teddy bear"}
RIGHT_DEFAULT = {"bottle"}        # botol minum -> belok KANAN ('3')
LEFT_DEFAULT = {"cell phone"}     # HP          -> belok KIRI  ('2')


# Tinggi nyata objek (meter) untuk memperkirakan jarak dari tinggi kotak.
# Angka rata-rata; jarak hasilnya perkiraan, bukan ukuran presisi.
HEIGHT_M = {
    "person": 1.70, "dog": 0.50, "cat": 0.30, "bicycle": 1.05, "motorcycle": 1.10,
    "car": 1.50, "bus": 3.00, "bottle": 0.25, "cell phone": 0.15, "cup": 0.10,
    "chair": 0.90, "couch": 0.80, "bench": 0.85, "potted plant": 0.40, "backpack": 0.45,
    "suitcase": 0.60, "dining table": 0.75, "tv": 0.55, "laptop": 0.25,
    "bed": 0.55, "teddy bear": 0.30,
}


def focal_px(w, fov_deg):
    """Panjang fokus dalam piksel dari lebar frame dan sudut pandang horizontal."""
    return 0.5 * w / math.tan(math.radians(fov_deg) / 2)


def distance_cm(name, box_h_px, f_px):
    """Perkiraan jarak objek (cm) dari tinggi kotaknya. None kalau tinggi nyatanya tak diketahui."""
    hm = HEIGHT_M.get(name)
    if not hm or box_h_px <= 0 or not f_px:
        return None
    return 100.0 * hm * f_px / box_h_px


def zone(cx, w):
    return "kiri" if cx < w / 3 else "kanan" if cx > 2 * w / 3 else "tengah"


@contextlib.contextmanager
def quiet():
    """Bungkam fd 2: backend AVFoundation menulis error indeks kosong langsung ke sana."""
    sys.stderr.flush()
    saved, null = os.dup(2), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 2); os.close(null)
    try:
        yield
    finally:
        sys.stderr.flush(); os.dup2(saved, 2); os.close(saved)


# ---- Sumber lewat ffmpeg -------------------------------------------------
# OpenCV di macOS hanya melihat sebagian perangkat AVFoundation (kamera built-in).
# Continuity Camera / Desk View sering tidak muncul sebagai indeks OpenCV, padahal
# ffmpeg bisa membukanya. Jalur ini memilih kamera berdasarkan namanya.

def ff_devices():
    """{indeks: nama} perangkat video AVFoundation menurut ffmpeg."""
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-f", "avfoundation",
                              "-list_devices", "true", "-i", ""],
                             capture_output=True, text=True, timeout=30).stderr
    except Exception:
        return {}
    dev = {}
    for line in out.splitlines():
        if "audio devices" in line:
            break                                     # berhenti sebelum daftar mikrofon
        m = re.search(r"\[(\d+)\] (.+?)(?:\s+\[uid:|$)", line)
        if m:
            dev[int(m.group(1))] = m.group(2).strip()
    return dev


def ff_size(idx, fps=30):
    """Resolusi asli perangkat, supaya geometri (dan perkiraan jarak) tidak melenceng."""
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-f", "avfoundation",
                              "-framerate", str(fps), "-i", str(idx),
                              "-frames:v", "1", "-f", "null", "-"],
                             capture_output=True, text=True, timeout=30).stderr
    except Exception:
        return None
    m = re.search(r"Stream #0:0.*?[,\s](\d{3,5})x(\d{3,5})", out)
    if not m:
        m = re.search(r"(\d{3,5})x(\d{3,5})@", out)   # dari daftar "Supported modes"
    return (int(m.group(1)), int(m.group(2))) if m else None


class FFCapture:
    """Pengganti cv2.VideoCapture yang membaca frame mentah dari ffmpeg."""

    def __init__(self, idx, fps=30):
        import numpy as np
        self.np = np
        size = ff_size(idx, fps)
        if not size:
            sys.exit(f"Tidak bisa membaca resolusi perangkat ffmpeg [{idx}].")
        self.w, self.h = size
        self.nbytes = self.w * self.h * 3
        self.p = subprocess.Popen(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "avfoundation",
             "-framerate", str(fps), "-video_size", f"{self.w}x{self.h}", "-i", str(idx),
             "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=self.nbytes)
        for _ in range(12):                            # frame awal gelap, auto-exposure belum stabil
            if not self.read()[0]:
                break

    def isOpened(self):
        return self.p.poll() is None

    def read(self):
        buf = self.p.stdout.read(self.nbytes)          # read() penuh: frame tidak boleh separuh
        if len(buf) < self.nbytes:
            return False, None
        return True, self.np.frombuffer(buf, self.np.uint8).reshape(self.h, self.w, 3).copy()

    def release(self):
        if self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.p.kill(); self.p.wait()           # tanpa wait, poll() tetap None
        if self.p.stdout:
            self.p.stdout.close()


def resolve_source(src):
    """Return (cap, keterangan). src: indeks OpenCV, path video, atau nama kamera (mis. 'hp')."""
    import cv2
    if src.isdigit():
        cap = open_camera(int(src))
        return cap, f"kamera OpenCV indeks {src}"
    if os.path.exists(src):
        return cv2.VideoCapture(src), f"file {src}"
    key = {"hp": "iphone", "phone": "iphone"}.get(src.lower(), src.lower())
    dev = ff_devices()
    for i, nama in sorted(dev.items()):
        if key in nama.lower():
            cap = FFCapture(i)
            return cap, f"ffmpeg [{i}] {nama} {cap.w}x{cap.h}"
    tersedia = ", ".join(f"[{i}] {n}" for i, n in sorted(dev.items())) or "(ffmpeg tidak menemukan apa pun)"
    sys.exit(f"Kamera '{src}' tidak ada. Perangkat AVFoundation: {tersedia}")


def open_camera(i):
    """Buka kamera indeks i. Return cap kalau berhasil, None kalau indeks itu kosong."""
    import cv2
    with quiet():
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            return cap
        cap.release()
    return None


def next_camera(cur, cap, n=5):
    """Pindah ke kamera berikutnya yang bisa dibuka. Return (cap, indeks) -- tetap kalau cuma ada satu."""
    for off in range(1, n):
        j = (cur + off) % n
        new = open_camera(j)
        if new:
            cap.release()                 # lepas yang lama hanya setelah yang baru dapat
            return new, j
    return cap, cur


def list_cameras(n=5):
    """Cetak indeks kamera yang bisa dibuka, untuk dipakai di --source."""
    import cv2
    print(f"Kamera yang terbaca (indeks 0..{n - 1}):")
    found = 0
    for i in range(n):
        with quiet():
            cap = cv2.VideoCapture(i)
            opened = cap.isOpened()
            ok, img = cap.read() if opened else (False, None)
        if opened:
            res = f"{img.shape[1]}x{img.shape[0]}" if ok else "terbuka tapi frame kosong"
            print(f"  --source {i}    {res}")
            found += 1
        cap.release()
    dev = ff_devices()
    if dev:
        print("Perangkat ffmpeg (dipilih dengan potongan nama; 'hp' = iPhone):")
        for i, nama in sorted(dev.items()):
            print(f"  [{i}] {nama}\n       --source \"{nama}\"")
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["system_profiler", "SPCameraDataType"],
                                 capture_output=True, text=True, timeout=20).stdout
        except Exception:
            out = ""
        nama = [l.strip().rstrip(":") for l in out.splitlines()
                if l.startswith("    ") and l.rstrip().endswith(":") and "Camera:" != l.strip()]
        if nama:
            print("Didaftarkan macOS:", ", ".join(nama))
        if len(nama) > found:
            print("  macOS melihat lebih banyak kamera daripada yang bisa dibuka; tutup aplikasi")
            print("  yang memakainya (Zoom, FaceTime, Photo Booth) lalu ulangi.")
        elif found <= 1:
            print("  iPhone belum terdaftar. Cek: Continuity Camera aktif di iPhone")
            print("  (Settings > General > AirPlay & Continuity), Apple ID sama, Wi-Fi + Bluetooth")
            print("  hidup, iPhone landscape, terkunci, diam, dan dekat laptop.")
    if not found:
        print("  (tidak ada) cek izin kamera Terminal di System Settings > Privacy & Security > Camera")
    else:
        print("Coba tiap indeks lalu lihat jendelanya: python scripts/robot_hybrid.py --port none --source N")


def proximity(dets, w, h, near, f_px=None, stop_cm=None, ignore_cls=()):
    """Seberapa dekat objek terdekat: 0.0 = tidak ada objek, 1.0 = sudah di ambang berhenti."""
    prox = 0.0
    for name, conf, x1, y1, x2, y2 in dets:
        if name in ignore_cls:
            continue
        dist = distance_cm(name, y2 - y1, f_px)
        if stop_cm and dist:
            p = stop_cm / dist                         # 1.0 tepat di ambang jarak
        else:
            p = ((x2 - x1) * (y2 - y1) / (w * h)) / near
        prox = max(prox, min(p, 1.0))
    return prox


def decide(dets, w, h, stop_cls, avoid_cls, near, right_cls=(), left_cls=(),
           ignore_cls=(), near_turn=None, prio="stop",
           f_px=None, stop_cm=None, turn_cm=None, follow_cls=()):
    """dets: list (nama, conf, x1, y1, x2, y2). Return (perintah, alasan).

    Kelas di ignore_cls tidak memengaruhi kendali (tetap dicatat surveillance).
    Kelas belok pakai ambang dekat sendiri (near_turn) karena botol/HP kotaknya kecil.
    Kelas IKUT (default person) mengikuti posisi objek: tengah -> '0' berhenti,
    kanan -> '3' belok kanan, kiri -> '2' belok kiri. Perannya di atas STOP.
    prio="stop"  : STOP > belok > hindar > maju  (aman, default)
    prio="belok" : belok > STOP > hindar > maju  (untuk demo: operator di depan kamera)
    Dalam satu peran, objek terdekat (kotak terbesar) yang menang.

    stop_cm / turn_cm: bila diisi, "dekat" diukur dari perkiraan jarak (cm), bukan luas kotak.
    Kelas yang tinggi nyatanya tak ada di HEIGHT_M tetap memakai ambang luas."""
    if near_turn is None: near_turn = near
    frame = w * h
    stop = turn = avoid = follow = None

    def dekat(name, ratio, dist, limit_cm, ratio_limit):
        if limit_cm and dist is not None:
            return dist <= limit_cm
        return ratio >= ratio_limit

    def label(name, dist):
        return f"{name} {dist:.0f}cm" if dist is not None else name
    for name, conf, x1, y1, x2, y2 in dets:
        if name in ignore_cls:
            continue
        area = (x2 - x1) * (y2 - y1)
        ratio = area / frame
        dist = distance_cm(name, y2 - y1, f_px)
        if name in right_cls or name in left_cls:
            if not dekat(name, ratio, dist, turn_cm, near_turn):
                continue                                 # terlalu jauh utk memicu belok
            c = "3" if name in right_cls else "2"
            if turn is None or area > turn[0]:
                turn = (area, c, f"{'KANAN' if c == '3' else 'KIRI'}: {label(name, dist)}")
            continue
        if not dekat(name, ratio, dist, stop_cm, near):
            continue                                     # terlalu jauh -> abaikan utk kendali
        if name in follow_cls:
            z = zone((x1 + x2) / 2, w)
            if follow is None or area > follow[0]:
                c = {"tengah": "0", "kanan": "3", "kiri": "2"}[z]
                follow = (area, c, f"IKUT {label(name, dist)} ({z})")
        elif name in stop_cls:
            if stop is None or area > stop[0]:
                stop = (area, "0", f"STOP: {label(name, dist)}")
        elif name in avoid_cls and avoid is None:
            avoid = (name, zone((x1 + x2) / 2, w))
    for pick in (follow,) + ((turn, stop) if prio == "belok" else (stop, turn)):
        if pick:
            return pick[1], pick[2]
    if avoid:
        name, z = avoid
        return {"tengah": "5", "kiri": "3", "kanan": "2"}[z], f"HINDAR {name} ({z})"
    return "1", "JALAN"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="auto", help="auto | none | nama port")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--model", default="yolov8n.pt")
    ap.add_argument("--source", default="0", help="indeks kamera atau path video")
    ap.add_argument("--conf", type=float, default=0.5)
    ap.add_argument("--near", type=float, default=0.12, help="luas kotak minimal (rasio frame) agar dianggap dekat")
    ap.add_argument("--hold", type=int, default=3)
    ap.add_argument("--stop", default=",".join(sorted(STOP_DEFAULT)), help="kelas STOP, pisah koma")
    ap.add_argument("--avoid", default=",".join(sorted(AVOID_DEFAULT)), help="kelas HINDAR, pisah koma")
    ap.add_argument("--ikut", default=",".join(sorted(FOLLOW_DEFAULT)),
                    help="kelas IKUT: tengah berhenti, kanan belok kanan, kiri belok kiri")
    ap.add_argument("--ngebut", type=float, default=2.0, metavar="DETIK",
                    help="jalur kosong selama DETIK -> PWM naik ke --pwm-cepat. 0 = matikan")
    ap.add_argument("--pwm-normal", type=int, default=215, dest="pwm_normal")
    ap.add_argument("--pwm-cepat", type=int, default=255, dest="pwm_cepat")
    ap.add_argument("--ramp", type=float, default=80.0, metavar="PWM_PER_DETIK",
                    help="batas perubahan PWM per detik, supaya naik/turunnya halus")
    ap.add_argument("--kanan", default=",".join(sorted(RIGHT_DEFAULT)), help="kelas pemicu belok KANAN")
    ap.add_argument("--kiri", default=",".join(sorted(LEFT_DEFAULT)), help="kelas pemicu belok KIRI")
    ap.add_argument("--near-belok", type=float, default=0.04, dest="near_belok",
                    help="ambang dekat khusus kelas belok (botol/HP kotaknya kecil)")
    ap.add_argument("--abaikan", default="", help="kelas yang diabaikan untuk kendali, tetap dicatat surveillance")
    ap.add_argument("--prio", choices=("stop", "belok"), default="stop",
                    help="stop = STOP menang (aman). belok = botol/HP menang walau ada orang di frame")
    ap.add_argument("--jarak-stop", type=float, default=0, dest="jarak_stop", metavar="CM",
                    help="berhenti bila objek STOP diperkirakan lebih dekat dari CM. 0 = pakai --near")
    ap.add_argument("--jarak-belok", type=float, default=0, dest="jarak_belok", metavar="CM",
                    help="belok bila botol/HP diperkirakan lebih dekat dari CM. 0 = pakai --near-belok")
    ap.add_argument("--fov", type=float, default=60.0,
                    help="sudut pandang horizontal kamera (derajat), dasar perhitungan jarak")
    ap.add_argument("--fokus", type=float, default=0,
                    help="panjang fokus piksel, hasil --kalibrasi. Menimpa --fov")
    ap.add_argument("--kalibrasi", type=float, default=0, metavar="CM",
                    help="mode kalibrasi: taruh objek tepat CM dari kamera, program cetak --fokus yang tepat")
    ap.add_argument("--list-kamera", action="store_true", dest="list_kamera",
                    help="tampilkan indeks kamera yang tersedia lalu keluar")
    ap.add_argument("--gap", type=float, default=3.0, help="detik tanpa objek sebelum dianggap hilang (event baru)")
    a = ap.parse_args()
    if a.list_kamera:
        list_cameras()
        return
    stop_cls = {s.strip() for s in a.stop.split(",") if s.strip()}
    avoid_cls = {s.strip() for s in a.avoid.split(",") if s.strip()}
    right_cls = {s.strip() for s in a.kanan.split(",") if s.strip()}
    left_cls = {s.strip() for s in a.kiri.split(",") if s.strip()}
    ignore_cls = {s.strip() for s in a.abaikan.split(",") if s.strip()}
    follow_cls = {s.strip() for s in a.ikut.split(",") if s.strip()}
    stop_cls -= follow_cls                             # IKUT menang kalau kelas ditulis di keduanya
    print(f"prio={a.prio}  near={a.near}  near-belok={a.near_belok}  conf={a.conf}  hold={a.hold}")
    if a.jarak_stop or a.jarak_belok or a.kalibrasi:
        print(f"jarak: stop={a.jarak_stop or '-'}cm  belok={a.jarak_belok or '-'}cm  "
              f"{'fokus=' + str(a.fokus) + 'px' if a.fokus else 'fov=' + str(a.fov) + 'deg'}")
    print(f"KANAN={sorted(right_cls)}  KIRI={sorted(left_cls)}  IKUT={sorted(follow_cls) or '-'}  "
          f"abaikan={sorted(ignore_cls) or '-'}")
    if a.ngebut:
        print(f"ngebut: PWM {a.pwm_normal} -> {a.pwm_cepat} setelah jalur kosong {a.ngebut:.1f}s, "
              f"ramp {a.ramp:.0f} PWM/detik")

    import cv2
    from ultralytics import YOLO
    from robot_yolo_stop import find_port

    ser = None
    if a.port.lower() != "none":
        import serial
        port = find_port() if a.port == "auto" else a.port
        if not port: sys.exit("Port robot tidak ketemu.")
        ser = serial.Serial(port, a.baud, timeout=1); time.sleep(2)
        print(f"Terhubung ke {port}")
    else:
        print("DRY-RUN: perintah tidak dikirim")

    live = a.source.isdigit()                          # hanya indeks OpenCV yang bisa diganti pakai c
    cam = int(a.source) if live else -1
    cap, ket = resolve_source(a.source)
    if cap is None or not cap.isOpened():
        sys.exit(f"Sumber video tidak bisa dibuka: {a.source}. Coba --list-kamera.")
    print(f"Sumber: {ket}." + (" Tekan c untuk ganti kamera, q untuk keluar." if live else " Tekan q untuk keluar."))
    model = YOLO(a.model); names = model.names

    stamp = time.strftime("%Y%m%d_%H%M%S")
    os.makedirs("logs", exist_ok=True); os.makedirs("snapshots", exist_ok=True)
    fl = open(f"logs/hybrid_{stamp}.csv", "w", newline=""); flog = csv.writer(fl)
    flog.writerow(["t_s", "fps", "latency_ms", "n_det", "classes", "cmd", "reason", "sent", "laju"])
    el = open(f"logs/events_{stamp}.csv", "w", newline=""); elog = csv.writer(el)
    elog.writerow(["t_s", "event", "class", "conf", "snapshot"])

    def send(c):
        if ser: ser.write(c.encode())

    f_px = None; kal = []; kosong_sejak = None
    duty = float(a.pwm_normal); duty_kirim = None; t_ramp = time.time()
    last_seen, total_frames, max_count = {}, defaultdict(int), defaultdict(int)
    cmd = pending = None; count = 0; t0 = time.time()
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                if not live: break         # video habis
                print("Frame kosong, kamera terputus?"); break
            h, w = img.shape[:2]
            if f_px is None:
                f_px = a.fokus or focal_px(w, a.fov)
            ts = time.time()
            r = model(img, verbose=False)[0]
            lat = (time.time() - ts) * 1000

            dets, counts = [], defaultdict(int)
            kal_f = None                      # kalibrasi: satu objek terbesar per frame
            for b in r.boxes:
                conf = float(b.conf[0]); name = names[int(b.cls[0])]
                if conf < a.conf: continue
                x1, y1, x2, y2 = map(int, b.xyxy[0])
                dets.append((name, conf, x1, y1, x2, y2)); counts[name] += 1
                pct = 100.0 * (x2 - x1) * (y2 - y1) / (w * h)
                d = distance_cm(name, y2 - y1, f_px)
                tag = f"{d:.0f}cm" if d is not None else f"{pct:.0f}%"
                if a.kalibrasi and name in HEIGHT_M and (kal_f is None or y2 - y1 > kal_f[0]):
                    kal_f = (y2 - y1, (a.kalibrasi * (y2 - y1)) / (100.0 * HEIGHT_M[name]), name)
                col = (90, 90, 90) if name in ignore_cls else (0, 0, 255) if name in stop_cls else (255, 128, 0) if name in right_cls | left_cls else (0, 165, 255) if name in avoid_cls else (200, 200, 200)
                cv2.rectangle(img, (x1, y1), (x2, y2), col, 2)
                cv2.putText(img, f"{name} {conf:.2f} {tag}", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)

            if kal_f:
                kal.append(kal_f[1])

            # ---- Surveillance: event objek baru + statistik
            now = time.time() - t0
            for name, n in counts.items():
                total_frames[name] += 1; max_count[name] = max(max_count[name], n)
                if name not in last_seen or now - last_seen[name] > a.gap:
                    snap = f"snapshots/{stamp}_{now:07.2f}_{name.replace(' ', '_')}.jpg"
                    cv2.imwrite(snap, img)
                    top = max(c for nm, c, *_ in dets if nm == name)
                    elog.writerow([f"{now:.2f}", "MUNCUL", name, f"{top:.2f}", snap])
                    print(f"[{now:6.1f}s] MUNCUL: {name} ({top:.2f})")
                last_seen[name] = now

            # ---- Kendali
            want, why = decide(dets, w, h, stop_cls, avoid_cls, a.near, right_cls, left_cls,
                               ignore_cls, a.near_belok, a.prio,
                               f_px, a.jarak_stop, a.jarak_belok, follow_cls)
            count = count + 1 if want == pending else 1; pending = want
            sent = ""
            if count >= a.hold and want != cmd:
                send(want); cmd = want; sent = want
            fps = 1000 / lat if lat else 0
            # ---- Kecepatan: PWM naik saat jalur kosong, turun bertahap saat objek mendekat
            laju = ""
            if a.ngebut:
                prox = proximity(dets, w, h, a.near, f_px, a.jarak_stop, ignore_cls)
                tnow = time.time()
                if prox > 0:
                    kosong_sejak = None
                elif kosong_sejak is None:
                    kosong_sejak = tnow
                if cmd != "1":
                    target = a.pwm_normal                  # berhenti/belok: selalu kecepatan normal
                elif prox > 0:
                    target = a.pwm_normal + (a.pwm_cepat - a.pwm_normal) * (1 - prox)
                elif tnow - kosong_sejak >= a.ngebut:
                    target = a.pwm_cepat
                else:
                    target = a.pwm_normal
                langkah = a.ramp * max(tnow - t_ramp, 0.0)  # batas perubahan per detik
                t_ramp = tnow
                duty += max(-langkah, min(langkah, target - duty))
                bulat = int(round(duty))
                if duty_kirim is None or abs(bulat - duty_kirim) >= 2 or (
                        bulat != duty_kirim and abs(duty - target) < 0.5):
                    send(f"v{bulat:03d}"); duty_kirim = bulat; laju = bulat
            flog.writerow([f"{now:.3f}", f"{fps:.1f}", f"{lat:.1f}", len(dets),
                           "|".join(f"{k}:{v}" for k, v in counts.items()), want, why, sent, laju])

            cv2.putText(img, f"cmd={cmd} pwm={duty_kirim if duty_kirim is not None else '-'} {why}  {fps:.0f}FPS" + (f"  cam={cam}" if live else ""), (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(img, "  ".join(f"{k}:{v}" for k, v in counts.items()) or "-", (10, h - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            for x in (w // 3, 2 * w // 3): cv2.line(img, (x, 0), (x, h), (80, 80, 80), 1)
            cv2.imshow("Hybrid", img)
            k = cv2.waitKey(1) & 0xFF
            if k == ord("q"):
                break
            if k == ord("c") and live:
                send("0")                      # robot berhenti selama kamera berganti
                cmd = pending = None; count = 0
                cap, new = next_camera(cam, cap)
                if new == cam:
                    print(f"Hanya kamera indeks {cam} yang tersedia.")
                else:
                    cam = new; print(f"Pindah ke kamera indeks {cam}.")
    finally:
        send(f"v{a.pwm_normal:03d}")                   # jangan tinggalkan robot dalam mode cepat
        send("0")
        if ser: ser.close()
        cap.release(); cv2.destroyAllWindows(); fl.close(); el.close()
        print("\nRingkasan surveillance:")
        for k in sorted(total_frames, key=total_frames.get, reverse=True):
            print(f"  {k:15s} terlihat {total_frames[k]} frame, maks {max_count[k]} objek/frame")
        if kal:
            f = sorted(kal)[len(kal) // 2]              # median, tahan terhadap frame nyasar
            print(f"\nKalibrasi dari {len(kal)} frame pada jarak {a.kalibrasi:.0f}cm:")
            print(f"  pakai --fokus {f:.0f}   (setara --fov {math.degrees(2 * math.atan(0.5 * w / f)):.1f})")
        print("Robot di-STOP.")


if __name__ == "__main__":
    main()
