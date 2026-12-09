"""판사 칩 시리얼 출력을 CSV로 저장하고, 끝나면 그래프를 그린다.

설치:  pip install pyserial matplotlib
사용:  python log_serial.py --port /dev/ttyACM0 --out week1_test.csv
       (macOS는 /dev/cu.usbmodem..., Windows는 COM3 같은 이름)
       시험 중에 키보드로 메모를 남기려면 다른 터미널에서 시간만 적어 두면 된다.
       Ctrl+C로 끝내면 같은 이름의 .png 그래프가 생긴다.
"""
import argparse
import csv
import time

import serial


def plot(csv_path: str) -> None:
    import matplotlib.pyplot as plt

    series: dict[str, list[tuple[float, int]]] = {}
    events: list[tuple[float, str, str]] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            if not row:
                continue
            if row[0] == "STAT" and len(row) >= 7:
                t = int(row[1]) / 1000
                series.setdefault(row[2], []).append((t, int(row[3])))
            elif row[0] == "EVENT" and len(row) >= 4:
                events.append((int(row[1]) / 1000, row[2], row[3]))

    fig, ax = plt.subplots(figsize=(10, 4))
    for cam, pts in series.items():
        ax.plot([p[0] for p in pts], [p[1] / 1000 for p in pts], label=cam)
    for t, cam, what in events:
        if "cut" in what or "approved" in what:
            ax.axvline(t, color="gray", linestyle="--", linewidth=0.8)
            ax.text(t, ax.get_ylim()[1] * 0.95, what, rotation=90, fontsize=7, va="top")
    ax.set_xlabel("time since boot (s)")
    ax.set_ylabel("camera upload (kB/s)")
    ax.legend()
    fig.tight_layout()
    out = csv_path.rsplit(".", 1)[0] + ".png"
    fig.savefig(out, dpi=150)
    print(f"graph saved: {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--out", default=f"judge_{int(time.time())}.csv")
    args = ap.parse_args()

    with serial.Serial(args.port, args.baud, timeout=1) as ser, open(
        args.out, "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f)
        print(f"logging to {args.out} (Ctrl+C to stop)")
        try:
            while True:
                line = ser.readline().decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                print(line)
                writer.writerow(line.split(","))
                f.flush()
        except KeyboardInterrupt:
            pass
    plot(args.out)


if __name__ == "__main__":
    main()
