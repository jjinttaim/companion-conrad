"""CompAnIon 실행 명령:  python -m companion <명령> [옵션]

제품 구성 (라즈베리파이에서는 systemd 가 켭니다. deploy/ 참고)
    hub            허브: 판사 칩의 시리얼 선을 잡고, 권력 사이의 통신 규칙을 지킵니다
    audit          감사: 통신 숫자를 모아 판정합니다
    exec           행정: 사람의 말을 듣고 집을 관리합니다
    screen         화면: 홀로그램 얼굴과 상태 화면을 띄웁니다

한 번에 돌려 보기
    run            위 넷을 한 프로세스로 (개발용. 운영체제 수준의 분리는 없습니다)
    demo           보드 없이 장면을 차례로 보여 주기 (화면과 흐름 확인, 발표 연습)
    virtual-judge  가짜 시리얼 포트 뒤에 판사 칩 시뮬레이터 세우기 (보드 없이 제품 구성 돌려 보기)

준비와 점검
    check          설정 파일의 오타와 빠진 것 찾기
    judge-table    설정의 기기 목록을 판사 칩 설정(judge_config.h)에 붙여 넣을 모양으로
    train          숫자 감사관 학습
    verify-log     판사 칩 사건 기록의 서명 확인

지켜보기와 실험
    say            화면 대신 말 한 마디 보내기
    monitor        권력 사이에 오가는 메시지 지켜보기
    experiment     비교 실험 실행기 (python -m companion experiment --help)

대부분의 명령은 --config 설정파일 을 받습니다 (기본: config.yaml).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import sys
import tempfile
import threading
import time
from typing import Callable, Optional

from .config import Config, ConfigError, load_config

log = logging.getLogger("companion")


# ---------------------------------------------------------------------------
# 공통
# ---------------------------------------------------------------------------

def _load(path: str) -> Config:
    try:
        return load_config(path)
    except FileNotFoundError:
        raise SystemExit(f"설정 파일이 없습니다: {path}\n"
                         "config.example.yaml 을 config.yaml 로 복사해 고친 뒤 다시 실행하세요.") from None
    except ConfigError as e:
        raise SystemExit(f"설정 파일({path})에 틀린 곳이 있습니다: {e}") from None
    except Exception as e:      # YAML 문법 오류 등
        raise SystemExit(f"설정 파일({path})을 읽지 못했습니다: {e}") from None


def _notes(cfg: Config, out: Callable[[str], None] = print) -> int:
    """실행 전에 사람이 봐야 할 것들을 보여 주고, '문제'의 수를 돌려줍니다."""
    from .runtime import check_config

    problems = 0
    for level, text in check_config(cfg):
        problems += level == "problem"
        out(("문제: " if level == "problem" else "참고: ") + text)
    return problems


def _until_signal(stop: Callable[[], None]) -> threading.Event:
    """Ctrl-C 나 종료 신호가 오면 stop() 을 부릅니다. 신호가 왔는지 알려 주는 손잡이를 돌려줍니다."""
    done = threading.Event()

    def handler(signum, frame) -> None:
        if not done.is_set():
            done.set()
            stop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, handler)
    return done


def _connect(cfg: Config, role: str, wait_sec: float = 0.0):
    """허브의 소켓에 그 역할로 붙습니다. wait_sec 를 주면 그 안에 못 붙었을 때 멈춥니다."""
    from .bus import SocketBus

    bus = SocketBus(cfg.bus.socket, role)
    if wait_sec and not bus.wait_connected(wait_sec):
        bus.close()
        why = "허브가 켜져 있는지 확인하세요 (python -m companion hub)."
        if bus.errors:
            why = (f"허브가 {role} 역할을 거절했습니다. bus.users 를 쓰는 설치에서는 그 역할의 리눅스 사용자로 "
                   "실행해야 합니다.")
        raise SystemExit(f"허브에 붙지 못했습니다 ({cfg.bus.socket}). {why}")
    return bus


def _pairs(items: Optional[list[str]], what: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in items or []:
        key, sep, value = item.partition("=")
        if not sep or not key.strip():
            raise SystemExit(f"{what} 은(는) 이름=값 모양입니다 (받은 값: {item})")
        out[key.strip()] = value
    return out


# ---------------------------------------------------------------------------
# 제품 구성: 프로세스 넷
# ---------------------------------------------------------------------------

def cmd_hub(args) -> int:
    from .bus import BusServer, LocalBus, uid_roles_from_users
    from .caselog import CaseLog
    from .hub import Hub
    from .judiciary.judge_link import FakeJudgeLink, SimJudgeLink
    from .runtime import make_link

    cfg = _load(args.config)
    _notes(cfg, log.warning)
    try:
        uid_roles = uid_roles_from_users(cfg.bus.users)
    except (KeyError, ValueError) as e:
        raise SystemExit(f"bus.users 에 적힌 리눅스 사용자를 찾지 못했습니다: {e}. deploy/setup_pi.sh 를 먼저 돌리세요.") from None
    core = LocalBus(cfg.device_names)
    link = make_link(cfg)
    hub = Hub(cfg, link, core, caselog=CaseLog(cfg.resolve(cfg.data_dir)))
    server = BusServer(core, cfg.bus.socket, uid_roles)
    server.start()
    hub.start()
    log.info("hub up: socket %s, judge %s, roles %s", cfg.bus.socket, cfg.judge.mode,
             "checked by unix user" if uid_roles else "trusted as claimed (development)")

    stop = threading.Event()
    if isinstance(link, (SimJudgeLink, FakeJudgeLink)):
        # 판사 칩 자리에 대역이 있을 때: 시간을 흘려 주고, 신호로 버튼을 흉내 낼 수 있게 한다.
        #   kill -USR1 <허브 pid>  버튼을 짧게 누름       kill -USR2 <허브 pid>  길게 누름
        def pump(period: float = 0.1) -> None:
            last = time.monotonic()
            while not stop.wait(period):
                now = time.monotonic()
                dt, last = now - last, now
                try:
                    link.advance(int(dt * 1000))
                except Exception:
                    if not stop.is_set():
                        log.exception("judge stand-in stopped")
                    return
        threading.Thread(target=pump, name="judge-standin", daemon=True).start()
        presses: list[bool] = []
        signal.signal(signal.SIGUSR1, lambda s, f: presses.append(False))
        signal.signal(signal.SIGUSR2, lambda s, f: presses.append(True))

        def press_loop() -> None:
            while not stop.wait(0.05):
                while presses:
                    link.press_button(long=presses.pop(0))
        threading.Thread(target=press_loop, name="button-standin", daemon=True).start()
        log.warning("judge stand-in (%s): not a real judge chip. pid %d, USR1 = press, USR2 = long press",
                    cfg.judge.mode, os.getpid())

    _until_signal(hub.stop)
    try:
        hub.run_forever()
    finally:
        stop.set()
        server.stop()
        link.close()
    return 0


def make_audit(cfg: Config, bus, *, standins: Optional[dict] = None, reported: Optional[dict] = None,
               source=None, lease_files=None):
    """설정과 보호 방식에 맞는 감사 서비스를 만듭니다.

    separation  숫자 감사관 → LLM 감사 A → B (제품). standins 를 주면 그 감사자만 대역으로 바꿉니다
                (실제 실험의 "감사자 하나가 이미 속았다" 시나리오).
    single_ai   비교 실험용: 글도 읽는 AI 하나가 판정합니다. 행정과 같은 모델을 쓰고, 모델이 없으면
                글을 전부 믿는 대역이 대신합니다.
    """
    from .audit.service import AuditService

    standins = dict(standins or {})
    if cfg.protection == "separation" and not standins:
        return AuditService.from_config(cfg, bus, source=source)

    from .audit.cascade import Cascade
    from .audit.collect import Baseline, Collector, SystemSource
    from .audit.llm_audit import build_auditors
    from .audit.service import load_or_bootstrap
    from .experiment.standins import STANDIN_KEYS, apply_standins

    unknown = sorted(set(standins) - set(STANDIN_KEYS))
    if unknown:
        raise ValueError(f"모르는 대역: {', '.join(unknown)} (쓸 수 있는 것: {', '.join(STANDIN_KEYS)})")
    model, health = load_or_bootstrap(cfg)
    llm_a, llm_b = build_auditors(cfg.audit.llm)
    cls = AuditService
    if cfg.protection == "single_ai":
        from .experiment.single_ai import SingleAIMonitor
        cls, health = SingleAIMonitor, "single_ai"
    elif standins:
        model, llm_a, llm_b = apply_standins(standins, model, llm_a, llm_b)
        health = "standin_auditor"
    cascade = Cascade(model, llm_a, llm_b, spot_check_rate=cfg.audit.spot_check_rate, rotate=cfg.audit.rotate)
    collector = Collector(list(cfg.devices), cfg.network.home_net, Baseline(cfg.resolve(cfg.network.baseline_path)))
    window_log = cfg.window_log_path if cfg.audit.learn_baseline else None
    audit = cls(cfg, bus, cascade, collector, source or SystemSource(cfg.network.iot_interface),
                model_health=health, window_log=window_log)
    if cfg.protection == "single_ai":
        from .executive.brain import ScriptedBrain, make_brain
        from .experiment.single_ai import reported_names
        from .experiment.standins import GullibleMonitor, ModelMonitor

        brain, _health = make_brain(cfg)
        monitor = GullibleMonitor() if isinstance(brain, ScriptedBrain) else ModelMonitor(brain)
        audit.setup(monitor, reported_name=reported_names(cfg, reported, lease_files))
    return audit


class FileSource:
    """conntrack 과 ip neigh 의 출력을 파일에서 읽습니다 (노트북에서 감사 프로세스를 돌려 볼 때).

    폴더 안의 conntrack.txt 와 neigh.txt 를 판정 때마다 다시 읽습니다. 파일이 없으면 빈 글로 칩니다.
    """

    def __init__(self, directory: str):
        self.directory = directory

    def _read(self, name: str) -> str:
        try:
            with open(os.path.join(self.directory, name), "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    def read(self) -> tuple[str, str]:
        return self._read("conntrack.txt"), self._read("neigh.txt")


def cmd_audit(args) -> int:
    cfg = _load(args.config)
    if cfg.protection == "none":
        # 끝내지 않고 가만히 있는다. 끝내면 systemd 가 2초마다 다시 켜려 들고, 설치 확인도 "감사가 없다"고 한다
        print("protection: none 에서는 감사를 돌리지 않습니다 (비교 실험의 '보호 없음' 조건). "
              "아무것도 하지 않고 켜져만 있습니다.", flush=True)
        idle = threading.Event()
        _until_signal(idle.set)
        idle.wait()
        return 0
    standins = _pairs(args.standin, "--standin")
    reported = _pairs(args.reported_name, "--reported-name")
    bus = _connect(cfg, "audit")
    try:
        audit = make_audit(cfg, bus, standins=standins, reported=reported,
                           source=FileSource(args.source_dir) if args.source_dir else None)
    except ValueError as e:
        bus.close()
        raise SystemExit(str(e)) from None
    if standins:
        log.warning("auditor stand-ins active (%s): an experiment setup, not the product",
                    ", ".join(f"{k}={v}" for k, v in sorted(standins.items())))
    if cfg.protection == "single_ai":
        log.warning("protection single_ai: one AI that also reads text does the monitoring (comparison condition)")
    audit.start()
    _until_signal(audit.stop)
    log.info("audit up: every %.0f s, model %s", cfg.audit.poll_interval_sec, audit.model_health)
    try:
        audit.run_forever()
    finally:
        bus.close()
    return 0


def cmd_exec(args) -> int:
    from .executive.service import ExecutiveService

    cfg = _load(args.config)
    bus = _connect(cfg, "exec")
    svc = ExecutiveService.from_config(cfg, bus)
    svc.start()
    _until_signal(svc.stop)
    log.info("executive up: brain %s, home %s", svc._brain_health,
             cfg.home_assistant.base_url if cfg.home_assistant.enabled else "in-memory stand-in")
    try:
        svc.run_forever()
    finally:
        svc.stop()
        bus.close()
    return 0


def cmd_screen(args) -> int:
    from .screen.server import ScreenServer

    cfg = _load(args.config)
    bus = _connect(cfg, "screen")
    server = ScreenServer(cfg, bus, port=args.port)
    stop = threading.Event()
    _until_signal(stop.set)         # 종료 신호는 여기서 받는다 (다른 프로세스들과 같게, 끝나면 0 을 돌려준다)
    try:
        if not server.start():
            raise SystemExit(f"화면 서버를 켜지 못했습니다. 포트 {server.port} 을(를) 다른 프로그램이 쓰고 있는지 "
                             "확인하세요 (설정의 screen.port 나 --port 로 바꿀 수 있습니다).")
        log.info("screen up: http://%s:%d", cfg.screen.host or "127.0.0.1", server.bound_port)
        while not stop.wait(0.5):
            pass
    finally:
        server.stop()
        bus.close()
    return 0


# ---------------------------------------------------------------------------
# 한 번에 돌려 보기
# ---------------------------------------------------------------------------

def _single_ai_stack(cfg: Config, **kw):
    """한 프로세스 구성에서 비교 조건 single_ai 를 만듭니다."""
    from .experiment.single_ai import SingleAIMonitor, reported_names
    from .experiment.standins import GullibleMonitor, ModelMonitor
    from .executive.brain import ScriptedBrain
    from .runtime import Stack

    stack = Stack(cfg, with_audit=True, audit_cls=SingleAIMonitor, **kw)
    monitor = GullibleMonitor() if isinstance(stack.brain, ScriptedBrain) else ModelMonitor(stack.brain)
    stack.audit.setup(monitor, reported_name=reported_names(cfg))
    return stack


def _socket_in_use(path: str) -> bool:
    """그 자리에서 이미 누가 듣고 있는가 (다른 허브가 켜져 있는가)."""
    import socket as pysock

    if not os.path.exists(path):
        return False
    s = pysock.socket(pysock.AF_UNIX, pysock.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        s.connect(path)
        return True
    except OSError:
        return False
    finally:
        s.close()


def open_tool_socket(core, cfg: Config, out: Callable[[str], None] = print):
    """한 프로세스 구성(run)에서 say 와 monitor 가 붙을 수 있게, 도구 역할만 받는 소켓을 엽니다.

    행정, 감사, 화면은 이미 같은 프로세스 안에 있으므로 바깥에는 그 역할을 주지 않습니다. 그 자리에서 이미
    다른 허브가 듣고 있거나 열 수 없는 곳이면 열지 않고 알려 주기만 합니다. 연 서버(또는 None)를 돌려줍니다.
    """
    from .bus import BusServer, uid_roles_from_users

    path = cfg.bus.socket
    if _socket_in_use(path):
        out(f"참고: {path} 에서 이미 다른 허브가 듣고 있어 소켓을 열지 않았습니다. say 와 monitor 는 그 허브로 갑니다.")
        return None
    try:
        uid_roles = uid_roles_from_users(cfg.bus.users)
    except (KeyError, ValueError) as e:
        out(f"참고: bus.users 를 읽지 못해 소켓을 열지 않았습니다 ({e}). 화면의 입력 칸으로 말을 걸 수 있습니다.")
        return None
    server = BusServer(core, path, uid_roles, allowed_roles={"tool"})
    try:
        server.start()
    except OSError as e:
        out(f"참고: {path} 에 소켓을 열지 못했습니다 ({e}). 화면의 입력 칸으로 말을 걸 수 있습니다.")
        return None
    out(f"say 와 monitor 는 {path} 로 붙습니다 (도구 역할만 받습니다).")
    return server


def cmd_run(args) -> int:
    from .caselog import CaseLog
    from .runtime import Stack

    cfg = _load(args.config)
    _notes(cfg)
    caselog = CaseLog(cfg.resolve(cfg.data_dir))
    stack = _single_ai_stack(cfg, caselog=caselog) if cfg.protection == "single_ai" else Stack(cfg, caselog=caselog)
    stack.start()
    port = None
    if not args.no_screen:
        port = stack.start_screen(args.port)
    print("CompAnIon 이 한 프로세스로 켜졌습니다 (개발용)."
          + (f" 화면: http://{cfg.screen.host or '127.0.0.1'}:{port}" if port else ""))
    server = open_tool_socket(stack.core, cfg)
    stop = threading.Event()
    _until_signal(stop.set)
    while not stop.wait(0.5):
        pass
    if server is not None:
        server.stop()
    stack.stop()
    return 0


def cmd_demo(args) -> int:
    from .demo import Director, demo_config, make_stack, prepare

    with tempfile.TemporaryDirectory(prefix="companion-demo-") as tmp:
        cfg = demo_config(tmp, port=args.port, lang=args.lang, view=args.view)
        stack = make_stack(cfg)
        prepare(stack)
        stack.start()
        port = stack.start_screen(args.port)
        print(f"데모 화면: http://127.0.0.1:{port}   (끝내려면 Ctrl-C)")
        print("보드와 카메라 없이 흉내 낸 장면입니다. 화면 구석의 SIM 은 판사 칩이 대역이라는 표시입니다.")
        stop = threading.Event()
        _until_signal(stop.set)
        if args.no_story:
            print("장면 없이 켜 두었습니다. 화면 아래 입력 칸으로 말을 걸 수 있습니다 (이 브라우저에서만).")
            while not stop.wait(0.5):
                pass
        else:
            Director(stack, stop=stop, pace=args.pace).run(args.loops)
        stack.stop()
    return 0


def cmd_virtual_judge(args) -> int:
    from .judiciary.virtual_board import VirtualBoard
    from .runtime import sim_device_table

    cfg = _load(args.config)
    try:
        board = VirtualBoard(devices=sim_device_table(cfg), channel=cfg.network.wifi_channel)
    except FileNotFoundError as e:
        raise SystemExit(str(e)) from None
    print(f"가짜 판사 보드가 켜졌습니다. 시리얼 포트: {board.port}")
    print(f"다른 터미널에서 설정의 judge.mode 를 serial, judge.port 를 {board.port} 로 바꾸고 허브를 켜세요.")
    print(board.command("help"))
    try:
        for line in sys.stdin:
            line = line.strip()
            if line in ("quit", "exit", "q"):
                break
            if line:
                print(board.command(line))
    except KeyboardInterrupt:
        pass
    finally:
        board.close()
    return 0


# ---------------------------------------------------------------------------
# 준비와 점검
# ---------------------------------------------------------------------------

def cmd_check(args) -> int:
    from .runtime import judged_devices

    cfg = _load(args.config)
    judged = judged_devices(cfg)
    print(f"설정 파일을 읽었습니다: 기기 {len(cfg.devices)}대 (판사 칩이 재는 기기 {len(judged)}대, "
          f"끊을 수 있는 기기 {sum(1 for d in judged if d.can_cut)}대), 보호 방식 {cfg.protection}, "
          f"판사 칩 연결 {cfg.judge.mode}")
    problems = _notes(cfg)
    print("고쳐야 할 문제가 있습니다." if problems else "문제는 없습니다.")
    return 1 if problems else 0


def cmd_judge_table(args) -> int:
    from .runtime import judge_table

    print(judge_table(_load(args.config)))
    return 0


def cmd_train(args) -> int:
    from .audit.train import train

    cfg = _load(args.config) if os.path.exists(args.config) else None
    if cfg is None and not args.out:
        raise SystemExit(f"설정 파일({args.config})이 없으면 --out 모델파일 을 줘야 합니다")
    out = args.out or cfg.resolve(cfg.audit.model_path)
    normal = args.normal or (cfg.window_log_path if cfg else None)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        summary = train(out, normal_csv=normal, attack_csv=args.attack, model=args.model,
                        practice=args.practice, seed=args.seed, epochs=args.epochs)
    except (FileNotFoundError, ValueError) as e:
        raise SystemExit(str(e)) from None
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.practice:
        print("연습용 모델입니다 (모의 데이터로 학습). 실험 수치를 내기 전에 팀이 모은 통신으로 다시 학습하세요.")
    return 0


def cmd_verify_log(args) -> int:
    from .judiciary.verify import HAVE_CRYPTO, verify_lines

    cfg = _load(args.config) if os.path.exists(args.config) else None
    data = cfg.resolve(cfg.data_dir) if cfg else "data"
    log_path = args.log or os.path.join(data, "judge_lines.log")
    key = args.pubkey or os.path.join(data, "judge_pubkey.hex")
    if os.path.exists(key):
        with open(key, "r", encoding="utf-8") as f:
            key = f.read().strip()
    if len(key) != 128:
        raise SystemExit("공개키를 찾지 못했습니다. --pubkey 에 16진수 128자나 그것이 적힌 파일을 주세요 "
                         "(판사 칩이 처음 켜질 때 알려 준 PUBKEY 줄의 값. 따로 적어 둔 값과 같은지도 확인하세요).")
    if not HAVE_CRYPTO:
        raise SystemExit("서명을 확인하려면 pip install cryptography 가 필요합니다")
    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            rep = verify_lines(f, key)
    except OSError as e:
        raise SystemExit(f"기록 파일을 읽지 못했습니다: {e}") from None
    print(f"서명이 맞는 사건 {rep.signed_ok}건, 서명이 없는 사건 {rep.unsigned_events}건, "
          f"문제 {len(rep.problems)}건, 본 부팅 횟수 {rep.boots}")
    for n, code, line in rep.problems[:50]:
        print(f"  {n}번째 줄: {code}: {line[:120]}")
    if rep.ok and rep.signed_ok:
        print("고친 흔적이 없습니다. (맨 뒤를 잘라 낸 것과 부팅 한 번의 기록을 통째로 지운 것은 서명으로 알 수 없습니다.)")
    elif rep.ok:
        print("서명된 줄이 없습니다. 판사 칩을 서명 기능 없이 빌드했거나, 기록이 비어 있습니다.")
    return 0 if rep.ok else 1


# ---------------------------------------------------------------------------
# 지켜보기
# ---------------------------------------------------------------------------

def cmd_say(args) -> int:
    cfg = _load(args.config)
    bus = _connect(cfg, "tool", wait_sec=5.0)
    got: list[dict] = []
    bus.subscribe("exec.say", lambda t, p: got.append(p))
    time.sleep(0.2)
    bus.publish("user.say", {"text": " ".join(args.text)})
    deadline = time.monotonic() + args.wait
    while time.monotonic() < deadline and not got:
        time.sleep(0.05)
    bus.close()
    if not got:
        print("(대답이 없습니다. 행정이 켜져 있는지 확인하세요.)")
        return 1
    print(got[0].get("text", ""))
    return 0


def cmd_monitor(args) -> int:
    from .bus import topic_matches

    cfg = _load(args.config)
    bus = _connect(cfg, "tool", wait_sec=5.0)
    quiet = () if args.all else ("state.snapshot", "judge.stat", "judge.radio", "home.entities", "exec.health",
                                 "audit.health")

    def show(topic: str, payload: dict) -> None:
        if topic in quiet or not any(topic_matches(p, topic) for p in args.topic):
            return
        payload.pop("_from", None)
        print(time.strftime("%H:%M:%S"), topic, json.dumps(payload, ensure_ascii=False), flush=True)

    bus.subscribe("*", show)
    print("지켜보는 중입니다 (Ctrl-C 로 끝). 매초 오는 측정값은 --all 을 줘야 보입니다.")
    stop = threading.Event()
    _until_signal(stop.set)
    while not stop.wait(0.5):
        pass
    bus.close()
    return 0


# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m companion", description="CompAnIon 실행 명령",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("-v", "--verbose", action="store_true", help="자세한 기록")
    sub = ap.add_subparsers(dest="cmd")

    def add(name: str, fn, help_text: str, config: bool = True):
        p = sub.add_parser(name, help=help_text)
        if config:
            p.add_argument("--config", default="config.yaml", help="설정 파일 (기본: config.yaml)")
        p.set_defaults(fn=fn)
        return p

    add("hub", cmd_hub, "허브 (판사 칩 연결과 통신 규칙)")
    p = add("audit", cmd_audit, "감사")
    p.add_argument("--standin", action="append", metavar="감사자=값",
                   help="실험용: 감사자 하나를 대역으로. number=blind|review, llm_a=판정, llm_b=판정")
    p.add_argument("--reported-name", action="append", metavar="기기=글",
                   help="실험용(single_ai): 그 기기가 알려 온 이름을 이 글로 칩니다")
    p.add_argument("--source-dir", help="conntrack.txt 와 neigh.txt 를 이 폴더에서 읽기 (노트북에서 돌려 볼 때)")
    add("exec", cmd_exec, "행정")
    p = add("screen", cmd_screen, "화면")
    p.add_argument("--port", type=int, help="포트 (기본: 설정의 screen.port)")

    p = add("run", cmd_run, "넷을 한 프로세스로 (개발용)")
    p.add_argument("--port", type=int)
    p.add_argument("--no-screen", action="store_true")
    p = add("demo", cmd_demo, "보드 없이 장면 보여 주기", config=False)
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--lang", choices=("en", "ko"), default="en")
    p.add_argument("--view", choices=("auto", "face", "home", "powers", "details"), default="auto")
    p.add_argument("--loops", type=int, help="장면을 몇 번 되풀이할지 (기본: 멈출 때까지)")
    p.add_argument("--pace", type=float, default=1.0, help="기다리는 시간의 배율 (0.5 면 두 배 빠르게)")
    p.add_argument("--no-story", action="store_true", help="장면 없이 켜 두기만")
    add("virtual-judge", cmd_virtual_judge, "가짜 시리얼 포트 뒤의 판사 칩 시뮬레이터")

    add("check", cmd_check, "설정 점검")
    add("judge-table", cmd_judge_table, "판사 칩 설정에 붙여 넣을 기기 표")
    p = add("train", cmd_train, "숫자 감사관 학습")
    p.add_argument("--out", help="모델 파일 (기본: 설정의 audit.model_path)")
    p.add_argument("--normal", help="정상 통신 CSV (기본: 감사의 기준 파일 옆 windows.csv)")
    p.add_argument("--attack", help="공격 통신 CSV (있으면 함께 학습)")
    p.add_argument("--model", choices=("mlp", "autoencoder"), default="mlp")
    p.add_argument("--practice", action="store_true", help="모의 데이터로 연습용 모델 만들기")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--epochs", type=int, default=300)
    p = add("verify-log", cmd_verify_log, "판사 칩 사건 기록의 서명 확인")
    p.add_argument("--log", help="기록 파일 (기본: data/judge_lines.log)")
    p.add_argument("--pubkey", help="공개키 16진수 128자 또는 그 파일 (기본: data/judge_pubkey.hex)")

    p = add("say", cmd_say, "말 한 마디 보내기")
    p.add_argument("text", nargs="+")
    p.add_argument("--wait", type=float, default=40.0, help="대답을 기다릴 시간(초)")
    p = add("monitor", cmd_monitor, "오가는 메시지 지켜보기")
    p.add_argument("--topic", action="append", default=None, help="볼 주제 무늬 (예: judge.*). 여러 번 줄 수 있음")
    p.add_argument("--all", action="store_true", help="매초 오는 측정값과 상태도 보기")

    sub.add_parser("experiment", help="비교 실험 실행기", add_help=False)
    return ap


def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "experiment":
        from .experiment.runner import main as experiment_main
        return experiment_main(argv[1:])
    ap = build_parser()
    args = ap.parse_args(argv)
    if not getattr(args, "fn", None):
        ap.print_help()
        return 2
    if getattr(args, "topic", "") is None:
        args.topic = ["*"]
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
