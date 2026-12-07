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
import argparse, csv, os, sys, time
from collections import defaultdict

STOP_DEFAULT = {"person", "dog", "cat", "bicycle", "motorcycle", "car"}
AVOID_DEFAULT = {"chair", "couch", "bench", "potted plant", "cup", "backpack", "suitcase",
                 "dining table", "tv", "laptop", "bed", "teddy bear"}
RIGHT_DEFAULT = {"bottle"}        # botol minum -> belok KANAN ('3')
LEFT_DEFAULT = {"cell phone"}     # HP          -> belok KIRI  ('2')


def zone(cx, w):
    return "kiri" if cx < w / 3 else "kanan" if cx > 2 * w / 3 else "tengah"


def decide(dets, w, h, stop_cls, avoid_cls, near, right_cls=(), left_cls=(),
           ignore_cls=(), near_turn=None, prio="stop"):
    """dets: list (nama, conf, x1, y1, x2, y2). Return (perintah, alasan).

    Kelas di ignore_cls tidak memengaruhi kendali (tetap dicatat surveillance).
    Kelas belok pakai ambang dekat sendiri (near_turn) karena botol/HP kotaknya kecil.
    prio="stop"  : STOP > belok > hindar > maju  (aman, default)
    prio="belok" : belok > STOP > hindar > maju  (untuk demo: operator di depan kamera)
    Dalam satu peran, objek terdekat (kotak terbesar) yang menang."""
    if near_turn is None: near_turn = near
    frame = w * h
    stop = turn = avoid = None
    for name, conf, x1, y1, x2, y2 in dets:
        if name in ignore_cls:
            continue
        area = (x2 - x1) * (y2 - y1)
        ratio = area / frame
        if name in right_cls or name in left_cls:
            if ratio < near_turn:                        # terlalu jauh utk memicu belok
                continue
            c = "3" if name in right_cls else "2"
            if turn is None or area > turn[0]:
                turn = (area, c, f"{'KANAN' if c == '3' else 'KIRI'}: {name}")
            continue
        if ratio < near:                                 # terlalu jauh -> abaikan utk kendali
            continue
        if name in stop_cls:
            if stop is None or area > stop[0]:
                stop = (area, "0", f"STOP: {name}")
        elif name in avoid_cls and avoid is None:
            avoid = (name, zone((x1 + x2) / 2, w))
    for pick in ((turn, stop) if prio == "belok" else (stop, turn)):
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
    ap.add_argument("--kanan", default=",".join(sorted(RIGHT_DEFAULT)), help="kelas pemicu belok KANAN")
    ap.add_argument("--kiri", default=",".join(sorted(LEFT_DEFAULT)), help="kelas pemicu belok KIRI")
    ap.add_argument("--near-belok", type=float, default=0.04, dest="near_belok",
                    help="ambang dekat khusus kelas belok (botol/HP kotaknya kecil)")
    ap.add_argument("--abaikan", default="", help="kelas yang diabaikan untuk kendali, tetap dicatat surveillance")
    ap.add_argument("--prio", choices=("stop", "belok"), default="stop",
                    help="stop = STOP menang (aman). belok = botol/HP menang walau ada orang di frame")
    ap.add_argument("--gap", type=float, default=3.0, help="detik tanpa objek sebelum dianggap hilang (event baru)")
    a = ap.parse_args()
    stop_cls = {s.strip() for s in a.stop.split(",") if s.strip()}
    avoid_cls = {s.strip() for s in a.avoid.split(",") if s.strip()}
    right_cls = {s.strip() for s in a.kanan.split(",") if s.strip()}
    left_cls = {s.strip() for s in a.kiri.split(",") if s.strip()}
    ignore_cls = {s.strip() for s in a.abaikan.split(",") if s.strip()}
    print(f"prio={a.prio}  near={a.near}  near-belok={a.near_belok}  conf={a.conf}  hold={a.hold}")
    print(f"KANAN={sorted(right_cls)}  KIRI={sorted(left_cls)}  abaikan={sorted(ignore_cls) or '-'}")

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

    cap = cv2.VideoCapture(int(a.source) if a.source.isdigit() else a.source)
    if not cap.isOpened(): sys.exit("Sumber video tidak bisa dibuka.")
    model = YOLO(a.model); names = model.names

    stamp = time.strftime("%Y%m%d_%H%M%S")
    os.makedirs("logs", exist_ok=True); os.makedirs("snapshots", exist_ok=True)
    fl = open(f"logs/hybrid_{stamp}.csv", "w", newline=""); flog = csv.writer(fl)
    flog.writerow(["t_s", "fps", "latency_ms", "n_det", "classes", "cmd", "reason", "sent"])
    el = open(f"logs/events_{stamp}.csv", "w", newline=""); elog = csv.writer(el)
    elog.writerow(["t_s", "event", "class", "conf", "snapshot"])

    def send(c):
        if ser: ser.write(c.encode())

    last_seen, total_frames, max_count = {}, defaultdict(int), defaultdict(int)
    cmd = pending = None; count = 0; t0 = time.time()
    try:
        while True:
            ok, img = cap.read()
            if not ok: break
            h, w = img.shape[:2]
            ts = time.time()
            r = model(img, verbose=False)[0]
            lat = (time.time() - ts) * 1000

            dets, counts = [], defaultdict(int)
            for b in r.boxes:
                conf = float(b.conf[0]); name = names[int(b.cls[0])]
                if conf < a.conf: continue
                x1, y1, x2, y2 = map(int, b.xyxy[0])
                dets.append((name, conf, x1, y1, x2, y2)); counts[name] += 1
                pct = 100.0 * (x2 - x1) * (y2 - y1) / (w * h)
                col = (90, 90, 90) if name in ignore_cls else (0, 0, 255) if name in stop_cls else (255, 128, 0) if name in right_cls | left_cls else (0, 165, 255) if name in avoid_cls else (200, 200, 200)
                cv2.rectangle(img, (x1, y1), (x2, y2), col, 2)
                cv2.putText(img, f"{name} {conf:.2f} {pct:.0f}%", (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)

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
                               ignore_cls, a.near_belok, a.prio)
            count = count + 1 if want == pending else 1; pending = want
            sent = ""
            if count >= a.hold and want != cmd:
                send(want); cmd = want; sent = want
            fps = 1000 / lat if lat else 0
            flog.writerow([f"{now:.3f}", f"{fps:.1f}", f"{lat:.1f}", len(dets),
                           "|".join(f"{k}:{v}" for k, v in counts.items()), want, why, sent])

            cv2.putText(img, f"cmd={cmd} {why}  {fps:.0f}FPS", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(img, "  ".join(f"{k}:{v}" for k, v in counts.items()) or "-", (10, h - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            for x in (w // 3, 2 * w // 3): cv2.line(img, (x, 0), (x, h), (80, 80, 80), 1)
            cv2.imshow("Hybrid", img)
            if cv2.waitKey(1) == ord("q"): break
    finally:
        send("0")
        if ser: ser.close()
        cap.release(); cv2.destroyAllWindows(); fl.close(); el.close()
        print("\nRingkasan surveillance:")
        for k in sorted(total_frames, key=total_frames.get, reverse=True):
            print(f"  {k:15s} terlihat {total_frames[k]} frame, maks {max_count[k]} objek/frame")
        print("Robot di-STOP.")


if __name__ == "__main__":
    main()
