"""Pi 쪽에서 판사 칩과 이야기하는 작은 연결 모듈.

Pi(행정 AI, 감사 AI)는 판사 칩에 딱 두 가지만 요청할 수 있다.
  cut(cam)      : "이 카메라 전원을 끊어 줘" (안전한 방향이라 판사 칩이 바로 따름)
  request(cam)  : "사람에게 승인을 받아 줘" (버튼 LED가 깜빡이고, 사람이 눌러야 승인)
승인이나 복구를 직접 시키는 함수는 일부러 없다. 펌웨어에도 그런 명령이 없다.

설치:  pip install pyserial
시험:  python judge_bridge.py --port /dev/ttyACM0 --cut living
       python judge_bridge.py --port /dev/ttyACM0 --request living
"""
import argparse
import threading
from typing import Callable, Optional

import serial


class JudgeChip:
    def __init__(self, port: str, baud: int = 115200,
                 on_line: Optional[Callable[[list[str]], None]] = None):
        self.ser = serial.Serial(port, baud, timeout=1)
        self.on_line = on_line or (lambda parts: print(",".join(parts)))
        self._stop = threading.Event()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self) -> None:
        while not self._stop.is_set():
            raw = self.ser.readline().decode("utf-8", errors="replace").strip()
            if raw:
                self.on_line(raw.split(","))

    def _send(self, line: str) -> None:
        self.ser.write((line + "\n").encode("ascii"))

    def cut(self, cam: str) -> None:
        self._send(f"CUT {cam}")

    def request(self, cam: str) -> None:
        self._send(f"REQ {cam}")

    def status(self) -> None:
        self._send("STATUS")

    def close(self) -> None:
        self._stop.set()
        self.ser.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--cut")
    ap.add_argument("--request")
    ap.add_argument("--seconds", type=float, default=35, help="응답을 지켜볼 시간")
    args = ap.parse_args()

    chip = JudgeChip(args.port)
    if args.cut:
        chip.cut(args.cut)
    if args.request:
        chip.request(args.request)
    chip.status()
    threading.Event().wait(args.seconds)
    chip.close()


if __name__ == "__main__":
    main()
