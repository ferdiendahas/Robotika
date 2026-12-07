"""Kontrol manual robot lewat serial (tes firmware tanpa YOLO).
Pakai: python scripts/manual_control.py [--port /dev/cu.usbserial-0001]
Ketik 1/2/3/4/0 lalu Enter, q keluar."""
import argparse, sys, time, serial
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from robot_yolo_stop import find_port

ap = argparse.ArgumentParser(); ap.add_argument("--port", default="auto"); ap.add_argument("--baud", type=int, default=115200)
a = ap.parse_args()
port = find_port() if a.port == "auto" else a.port
if not port: sys.exit("Port tidak ketemu.")
ser = serial.Serial(port, a.baud, timeout=1); time.sleep(2)
print(f"Terhubung ke {port}. 1=maju 2=kiri 3=kanan 4=mundur 0=stop q=keluar")
CMD = {"1": "FORWARD", "2": "TURN LEFT", "3": "TURN RIGHT", "4": "BACKWARD", "0": "STOP"}
try:
    while True:
        c = input("Input [1/2/3/4/0/q]: ").strip().lower()
        if c == "q": break
        if c in CMD:
            ser.write(c.encode()); print(f"Kirim: {c} ({CMD[c]})")
            time.sleep(0.05)
            while ser.in_waiting: print("ESP32:", ser.readline().decode(errors="ignore").strip())
        else: print("Perintah tidak dikenal.")
finally:
    ser.write(b"0"); ser.close()
