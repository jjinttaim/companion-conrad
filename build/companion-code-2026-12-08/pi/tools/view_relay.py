#!/usr/bin/env python3
"""승인된 동안만 열리는 문: 카메라를 보려는 사람(윗단 망의 노트북)과 IoT 망의 카메라 사이를 이어 주는 TCP 중계.

행정이 켜고 끕니다. 판사 박스의 버튼으로 원격 보기가 승인되면 행정이 이 프로그램을 띄우고
(설정의 executive.remote_view_command), 승인이 끝나거나 거둬지거나 판사 칩이 기기를 끊으면 종료시킵니다.
종료될 때 이어져 있던 연결을 모두 끊으므로, 승인이 끝난 뒤에는 영상이 더 흐르지 않습니다.

    설정 예   remote_view_command: "/opt/companion/venv/bin/python tools/view_relay.py --to {ip}:554"
              ({ip} 자리는 행정이 그 카메라의 지금 주소로 바꿔 줍니다)
    손으로    python tools/view_relay.py --to 192.168.50.21:554

보는 쪽(팀 노트북)에서는 Pi 의 유선 주소로, 반드시 TCP 방식으로 엽니다.
    ffplay -rtsp_transport tcp rtsp://<카메라 계정>:<비밀번호>@<Pi 의 유선 주소>:8554/stream1
    (VLC: 도구 > 환경설정 > 입력/코덱 > "RTP over RTSP (TCP)" 를 고른 뒤 같은 주소)

지키는 것
- 카메라 주소는 집 안 망(사설 주소)이어야 합니다. 보는 쪽도 사설 주소에서 온 연결만 받습니다.
- 내용을 저장하거나 들여다보지 않고 그대로 옮기기만 합니다. 카메라 계정과 비밀번호는 보는 프로그램과
  카메라 사이에서만 오가고, 이 프로그램도 행정 AI 도 알지 못합니다.
- 이 문이 열려 있어도 판사 칩의 규칙은 그대로입니다. 승인 없이 영상이 흐르면 판사 칩이 카메라 전원을 끊습니다.
"""

from __future__ import annotations

import argparse
import signal
import socket
import sys
import threading
from pathlib import Path
from typing import Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sink import counted as home_address  # noqa: E402  (사설 주소인지: sink.py 와 같은 기준)

DEFAULT_LISTEN_PORT = 8554
CONNECT_TIMEOUT = 5.0
CHUNK = 64 * 1024


def parse_endpoint(text: str, default_host: str = "") -> tuple[str, int]:
    """'192.168.50.21:554' 또는 '8554' 를 (주소, 포트)로. 틀리면 ValueError."""
    host, sep, port = text.strip().rpartition(":")
    if not sep:
        host, port = default_host, text.strip()
    if not host:
        host = default_host
    if not host or not port.isdigit() or not 1 <= int(port) <= 65535:
        raise ValueError(f"주소:포트 로 적어 주세요 (받은 값: {text!r})")
    return host, int(port)


class Relay:
    """listen 으로 들어온 연결마다 target 으로 연결을 하나 열어 양쪽을 그대로 이어 줍니다."""

    def __init__(self, listen: tuple[str, int], target: tuple[str, int], *, max_clients: int = 2,
                 allow: Callable[[str], bool] = home_address, out: Callable[[str], None] = print):
        if not home_address(target[0]):
            raise ValueError(f"카메라 주소 {target[0]} 이(가) 집 안 망(사설 주소)이 아닙니다")
        self.target, self.max_clients, self.allow, self.out = target, max(1, int(max_clients)), allow, out
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._pairs: list[tuple[socket.socket, socket.socket]] = []
        self.accepted = self.refused = 0
        self.bytes_to_viewer = 0
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(listen)
        self._srv.listen(8)
        self._srv.settimeout(0.2)
        self.port = self._srv.getsockname()[1]
        self._thread = threading.Thread(target=self._accept_loop, name="view-relay", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        """문을 닫습니다. 이어져 있던 연결도 전부 끊습니다."""
        self._stop.set()
        try:
            self._srv.close()
        except OSError:
            pass
        with self._lock:
            pairs, self._pairs = self._pairs, []
        for a, b in pairs:
            self._close(a)
            self._close(b)
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=2)

    @property
    def open_connections(self) -> int:
        with self._lock:
            return len(self._pairs)

    # ---- 안쪽 ----
    @staticmethod
    def _close(s: socket.socket) -> None:
        try:
            s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            s.close()
        except OSError:
            pass

    def _accept_loop(self) -> None:
        while not self._stop.is_set():
            try:
                client, addr = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            if not self.allow(addr[0]) or self.open_connections >= self.max_clients:
                self.refused += 1
                self._close(client)
                continue
            threading.Thread(target=self._serve, args=(client,), name="view-conn", daemon=True).start()

    def _serve(self, client: socket.socket) -> None:
        try:
            camera = socket.create_connection(self.target, timeout=CONNECT_TIMEOUT)
        except OSError:
            self.refused += 1
            self._close(client)
            return
        camera.settimeout(None)
        client.settimeout(None)
        pair = (client, camera)
        with self._lock:
            if self._stop.is_set():
                self._close(client)
                self._close(camera)
                return
            self._pairs.append(pair)
            self.accepted += 1
        up = threading.Thread(target=self._pump, args=(client, camera, False), name="view-up", daemon=True)
        up.start()
        self._pump(camera, client, True)
        self._close(client)
        self._close(camera)
        up.join(timeout=2)
        with self._lock:
            if pair in self._pairs:
                self._pairs.remove(pair)

    def _pump(self, src: socket.socket, dst: socket.socket, to_viewer: bool) -> None:
        try:
            while not self._stop.is_set():
                data = src.recv(CHUNK)
                if not data:
                    break
                dst.sendall(data)
                if to_viewer:
                    self.bytes_to_viewer += len(data)
        except OSError:
            pass
        finally:
            # 한쪽이 끝나면 반대쪽도 끝낸다 (반쯤 열린 연결로 영상이 계속 흐르지 않게)
            self._close(src)
            self._close(dst)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="승인된 동안만 여는 카메라 중계 (행정이 켜고 끕니다)")
    ap.add_argument("--to", required=True, metavar="주소:포트", help="카메라의 주소와 포트 (IoT 망, 예: 192.168.50.21:554)")
    ap.add_argument("--listen", default=str(DEFAULT_LISTEN_PORT), metavar="[주소:]포트",
                    help=f"보는 쪽이 접속할 곳 (기본: 모든 주소의 {DEFAULT_LISTEN_PORT})")
    ap.add_argument("--max-clients", type=int, default=2, help="한 번에 받아 줄 연결 수 (기본 2)")
    a = ap.parse_args(argv)
    try:
        target = parse_endpoint(a.to)
        listen = parse_endpoint(a.listen, default_host="0.0.0.0")
        relay = Relay(listen, target, max_clients=a.max_clients)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    except OSError as e:
        print(f"{a.listen} 에서 기다릴 수 없습니다 ({e}). 다른 프로그램이 이 포트를 쓰고 있는지 확인하세요.", file=sys.stderr)
        return 2
    done = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: done.set())
    relay.start()
    print(f"중계를 열었습니다: 이 컴퓨터의 {relay.port} 번 포트 <-> 카메라 {target[0]}:{target[1]}", flush=True)
    try:
        while not done.wait(0.5):
            pass
    finally:
        relay.stop()
        print(f"중계를 닫았습니다 (받아 준 연결 {relay.accepted}, 거절 {relay.refused}, "
              f"보는 쪽으로 간 바이트 {relay.bytes_to_viewer:,})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
