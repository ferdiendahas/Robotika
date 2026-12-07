"""AI untuk Kendali: webcam -> YOLOv8 -> keputusan -> serial -> ESP32 -> robot.

Ada objek (conf >= --conf) -> kirim '0' (STOP). Tidak ada -> kirim '1' (MAJU).
Setiap frame dicatat ke logs/run_<waktu>.csv sebagai data untuk paper.

Contoh:
  python scripts/robot_yolo_stop.py --port none            # dry-run tanpa robot
  python scripts/robot_yolo_stop.py                        # auto-detect port
  python scripts/robot_yolo_stop.py --port /dev/cu.usbserial-0001 --target person
Tekan q di jendela video untuk keluar (robot selalu di-STOP saat keluar).
"""
import argparse, csv, os, sys, time
import cv2
from ultralytics import YOLO


def find_port():
    from serial.tools import list_ports
    best = None
    for p in list_ports.comports():
        d = f"{p.description} {p.manufacturer} {p.hwid}".lower()
        score = 0
        if (p.vid, p.pid) == (0x10C4, 0xEA60) or "cp210" in d or "silicon labs" in d: score = 150
        elif "ch340" in d or "ch910" in d or (p.vid == 0x1A86): score = 140
        elif "usbserial" in p.device.lower() or "ttyusb" in p.device.lower() or "usb" in d: score = 50
        if score and (best is None or score > best[0]):
            best = (score, p.device)
    return best[1] if best else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="auto", help="auto | none | nama port (COM11, /dev/cu.usbserial-0001)")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--model", default="yolov8n.pt")
    ap.add_argument("--conf", type=float, default=0.70, help="ambang keyakinan untuk STOP")
    ap.add_argument("--target", default="", help="nama kelas pemicu, mis. person. Kosong = objek apa saja")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--hold", type=int, default=3, help="jumlah frame berurutan sebelum ganti perintah (anti-kedip)")
    a = ap.parse_args()

    ser = None
    if a.port.lower() != "none":
        import serial
        port = find_port() if a.port == "auto" else a.port
        if not port:
            sys.exit("Port robot tidak ketemu. Colok USB ESP32 atau pakai --port.")
        ser = serial.Serial(port, a.baud, timeout=1)
        time.sleep(2)  # ESP32 reset saat port dibuka
        print(f"Terhubung ke {port} @ {a.baud}")
    else:
        print("DRY-RUN: perintah tidak dikirim ke robot")

    cap = cv2.VideoCapture(a.camera)
    cap.set(3, 640); cap.set(4, 480)
    if not cap.isOpened():
        sys.exit("Kamera tidak bisa dibuka (cek --camera dan izin kamera).")
    model = YOLO(a.model)
    names = model.names

    os.makedirs("logs", exist_ok=True)
    logf = open(time.strftime("logs/run_%Y%m%d_%H%M%S.csv"), "w", newline="")
    log = csv.writer(logf)
    log.writerow(["t_s", "fps", "latency_ms", "n_obj", "top_class", "top_conf", "cmd_sent"])

    def send(c):
        if ser: ser.write(c.encode())

    cmd, pending, count, t0 = None, None, 0, time.time()
    try:
        while True:
            ok, img = cap.read()
            if not ok: break
            ts = time.time()
            r = model(img, verbose=False)[0]
            lat = (time.time() - ts) * 1000

            top_cls, top_conf, n = "", 0.0, 0
            for box in r.boxes:
                conf, name = float(box.conf[0]), names[int(box.cls[0])]
                if conf < a.conf or (a.target and name != a.target):
                    continue
                n += 1
                if conf > top_conf: top_cls, top_conf = name, conf
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cv2.rectangle(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
                cv2.putText(img, f"{name} {conf:.2f}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)

            want = "0" if n > 0 else "1"            # SATU keputusan per frame
            count = count + 1 if want == pending else 1
            pending = want
            sent = ""
            if count >= a.hold and want != cmd:      # kirim hanya saat berganti
                send(want); cmd = want; sent = want

            fps = 1000 / lat if lat else 0
            log.writerow([f"{ts - t0:.3f}", f"{fps:.1f}", f"{lat:.1f}", n, top_cls, f"{top_conf:.2f}", sent])
            label = "STOP (cmd 0)" if cmd == "0" else "MAJU (cmd 1)" if cmd == "1" else "..."
            cv2.putText(img, f"{label}  {fps:.0f} FPS", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                        (0, 0, 255) if cmd == "0" else (0, 160, 0), 2)
            cv2.imshow("Webcam", img)
            if cv2.waitKey(1) == ord("q"): break
    finally:
        send("0")                                    # selalu stop saat keluar
        if ser: ser.close()
        cap.release(); cv2.destroyAllWindows(); logf.close()
        print("Selesai. Robot di-STOP.")


if __name__ == "__main__":
    main()
