"""조립: 설정을 읽어 판사 칩 연결, 버스, 서비스들을 엮습니다.

제품에서는 허브, 감사, 행정, 화면이 서로 다른 리눅스 사용자의 프로세스로 따로 돕니다
(`python -m companion hub` 등, deploy/systemd). 그래야 한 권력의 프로세스가 뚫려도 다른 권력의
메모리와 파일을 볼 수 없습니다.

이 파일의 Stack 은 그 넷을 한 프로세스 안에 올린 것입니다. 보드 없이 돌려 보는 개발, 데모,
실험 실행기, 시험에서 씁니다. 버스의 규칙표(누가 무엇을 듣고 말하는지)는 그대로 적용되지만,
프로세스가 하나라 운영체제 수준의 분리는 없습니다.
"""

from __future__ import annotations

import logging
import os
import random
import threading
import time
from typing import Callable, Optional

from .audit.cascade import Cascade
from .audit.collect import Baseline, Collector
from .audit.llm_audit import build_auditors
from .audit.service import AuditService, load_or_bootstrap
from .audit.simsource import SimTraffic
from .bus import LocalBus
from .caselog import CaseLog
from .config import Config
from .executive.brain import ScriptedBrain, make_brain
from .executive.home import make_home
from .executive.inspect import pi_neigh
from .executive.service import ExecutiveService
from .hub import Hub
from .judiciary.judge_link import FakeJudgeLink, JudgeLink, SerialJudgeLink, SimJudgeLink
from .model import DeviceKind, JudgeState

log = logging.getLogger("companion.runtime")


class VirtualClock:
    """손으로 돌리는 시계. 실험과 시험에서 시간을 원하는 만큼 건너뛰는 데 씁니다."""

    def __init__(self, t: float = 1_800_000_000.0):
        self.t = float(t)

    def __call__(self) -> float:
        return self.t

    def tick(self, sec: float) -> None:
        self.t += float(sec)


def judged_devices(cfg: Config) -> list:
    """판사 칩이 전파를 재는 기기: MAC 을 적어 둔 것 (공유기 제외)."""
    return [d for d in cfg.devices if d.mac and d.kind != DeviceKind.ROUTER]


def sim_device_table(cfg: Config) -> list[tuple]:
    """judge_sim 에 넘길 기기 목록."""
    return [(d.name, d.kind.value, d.mac, d.relay_channel if d.can_cut else -1,
             d.thresh_bps, d.sustain_sec, d.silent_sec) for d in judged_devices(cfg)]


def fake_device_table(cfg: Config) -> dict[str, tuple]:
    return {d.name: (d.thresh_bps, d.sustain_sec, d.can_cut) for d in judged_devices(cfg)}


def make_link(cfg: Config, **sim_options) -> JudgeLink:
    """설정의 judge.mode 에 맞는 판사 칩 연결.

    serial  진짜 판사 칩 (USB 시리얼)
    sim     보드에 올라가는 C 코드를 PC 에서 그대로 돌리는 시뮬레이터 (firmware/host/judge_sim)
    fake    파이썬으로 핵심 규칙만 따라 한 대역 (C 컴파일러가 없을 때)
    """
    mode = cfg.judge.mode
    if mode == "serial":
        return SerialJudgeLink(cfg.judge.port, cfg.judge.baud)
    if mode == "sim":
        options = {"guard": True, "channel": cfg.network.wifi_channel}
        options.update(sim_options)
        return SimJudgeLink(devices=sim_device_table(cfg), **options)
    return FakeJudgeLink(fake_device_table(cfg), guard_enabled=sim_options.get("guard", True),
                         kinds={d.name: d.kind.value for d in judged_devices(cfg)})


def judge_table(cfg: Config) -> str:
    """config.yaml 의 기기 목록을 판사 칩 설정(judge_config.h)에 붙여 넣을 모양으로 만듭니다.

    두 파일의 이름, MAC, 릴레이 번호가 어긋나면 허브가 "기기 목록이 다르다"고 알리게 되므로,
    손으로 옮겨 적지 말고 이 출력을 붙여 넣으세요.
    """
    lines = [f"#define JUDGE_WIFI_CHANNEL {cfg.network.wifi_channel}", "",
             "static const jc_device_cfg_t JUDGE_DEVICES[] = {",
             "    /* 이름, 종류, MAC, 릴레이, 기준(B/s), 연속 초, 침묵 초 */"]
    for d in judged_devices(cfg):
        mac = ", ".join("0x" + part for part in d.mac.split(":"))
        relay = d.relay_channel if d.can_cut else -1
        lines.append(f'    {{"{d.name}", "{d.kind.value}", {{{mac}}}, {relay}, {d.thresh_bps}, '
                     f"{d.sustain_sec}, {d.silent_sec}}},")
    lines.append("};")
    return "\n".join(lines)


def check_config(cfg: Config, env: Optional[dict] = None) -> list[tuple[str, str]]:
    """실행 전에 사람이 봐야 할 것들. [(심각도, 문장)] 이고 심각도는 problem 또는 note 입니다."""
    env = os.environ if env is None else env
    out: list[tuple[str, str]] = []
    judged = judged_devices(cfg)
    if not cfg.devices:
        out.append(("problem", "devices 가 비어 있습니다. 지킬 기기를 적어 주세요."))
    if len(judged) > 8:
        out.append(("problem", f"판사 칩이 재는 기기는 최대 8개인데 {len(judged)}개입니다."))
    for d in cfg.devices:
        if d.mac.startswith("00:00:00:00:00:"):
            out.append(("problem", f"{d.name}: MAC 이 예시 값 그대로입니다 ({d.mac}). 실제 값으로 바꿔 주세요."))
        if d.kind == DeviceKind.CAMERA and not d.can_cut:
            out.append(("problem", f"{d.name}: 카메라인데 relay_channel 이 없습니다. 판사 칩이 전원을 끊을 수 없습니다."))
        if d.ha_entity and d.ha_entity not in cfg.home_assistant.allow_entities \
                and d.kind in (DeviceKind.PLUG, DeviceKind.LIGHT):
            out.append(("note", f"{d.name}: {d.ha_entity} 가 allow_entities 에 없어서 행정 AI 가 조작하지 못합니다."))
    if cfg.protection != "separation":
        out.append(("problem", f"protection 이 {cfg.protection} 입니다. 비교 실험용 방식이고 제품의 방식이 아닙니다."))
    if cfg.judge.mode != "serial":
        out.append(("note", f"judge.mode 가 {cfg.judge.mode} 입니다. 진짜 판사 칩이 아니라 대역으로 돕니다."))
    if cfg.executive.provider == "anthropic" and not env.get(cfg.executive.api_key_env):
        out.append(("note", f"환경 변수 {cfg.executive.api_key_env} 가 없습니다. 개발용 컴퓨터에서 `ant auth login` 을 "
                            "해 두지 않았다면, 행정 AI 는 정해진 말만 알아듣는 대역으로 대신합니다."))
    if cfg.home_assistant.enabled and not env.get(cfg.home_assistant.token_env):
        out.append(("note", f"환경 변수 {cfg.home_assistant.token_env} 가 없습니다. Home Assistant 대신 "
                            "기억 속의 가짜 집으로 돕니다."))
    if not os.path.exists(cfg.resolve(cfg.audit.model_path)):
        out.append(("note", "숫자 감사관 모델 파일이 없습니다. 모의 데이터로 만든 연습용 모델을 씁니다 "
                            "(실험 수치를 내기 전에 `python -m companion train` 으로 바꿔야 합니다)."))
    if cfg.audit.learn_baseline:
        out.append(("note", "audit.learn_baseline 이 켜져 있습니다. 지금 통신을 '평소'로 배우는 중이라 감사는 판정하지 않습니다."))
    llm = cfg.audit.llm
    if llm.enabled and llm.cloud_base_url and not env.get(llm.cloud_api_key_env):
        out.append(("note", f"환경 변수 {llm.cloud_api_key_env} 가 없습니다. 클라우드 감사 B 는 답하지 못합니다."))
    if cfg.screen.host in ("0.0.0.0", "::"):
        out.append(("note", "screen.host 가 모든 주소로 열려 있습니다. 같은 망의 누구나 화면을 볼 수 있습니다 "
                            "(글로 말 걸기는 같은 기기에서만 받습니다)."))
    if cfg.bus.users == {} and cfg.judge.mode == "serial":
        out.append(("note", "bus.users 가 비어 있습니다. 역할별 리눅스 사용자를 정하면 한 프로세스가 다른 역할 "
                            "행세를 할 수 없습니다 (deploy/setup_pi.sh 가 만들어 줍니다)."))
    return out


class Stack:
    """허브, 감사, 행정을 한 프로세스에 올린 것 (화면은 start_screen 으로 따로 켭니다).

    시간을 다루는 방법은 둘입니다.
      - 실제 시간: start() 로 스레드를 띄웁니다 (`python -m companion run`, `demo`).
      - 가상 시간: clock 을 주고 step(초) 로 직접 흘려보냅니다 (실험 실행기, 시험). 몇 시간짜리
        시나리오도 순식간에 돌고, 같은 입력이면 항상 같은 결과가 나옵니다.

    감사 쪽을 바꿔 끼울 수 있습니다: number, llm_a, llm_b 로 감사자를 하나씩 바꾸거나, audit_cls 로
    감사 서비스를 통째로 바꿉니다 (실험 실행기가 비교 조건을 만들 때 씁니다).
    """

    def __init__(self, cfg: Config, *, link: Optional[JudgeLink] = None, home=None, brain=None,
                 brain_health: Optional[str] = None, traffic: Optional[SimTraffic] = None,
                 source=None, number=None, llm_a=None, llm_b=None, clock=None,
                 rng: Optional[random.Random] = None, caselog: Optional[CaseLog] = None,
                 with_audit: Optional[bool] = None, on_view: Optional[Callable] = None,
                 sim_options: Optional[dict] = None, audit_cls=AuditService):
        self.cfg = cfg
        self.clock = clock
        now: Callable[[], float] = clock if clock is not None else time.time
        self.link = link if link is not None else make_link(cfg, **(sim_options or {}))
        self.simulated = isinstance(self.link, (SimJudgeLink, FakeJudgeLink))
        self.core = LocalBus(cfg.device_names)
        self.hub = Hub(cfg, self.link, self.core, caselog=caselog, now=now)
        self.heard: list[tuple[str, dict]] = []          # keep_messages() 를 부르면 여기에 쌓인다
        self.tool = self.core.as_role("tool")

        # 집과 행정
        self.home = home if home is not None else make_home(cfg)
        if brain is None:
            brain, health = make_brain(cfg)
            brain_health = brain_health or health
        self.brain = brain
        self.views: list[tuple[str, bool]] = []

        def note_view(device: str, is_open: bool) -> None:
            self.views.append((device, is_open))
            if on_view:
                on_view(device, is_open)

        self.exec = ExecutiveService(cfg, self.core.as_role("exec"), self.home, brain,
                                     brain_health=brain_health or ("scripted" if isinstance(brain, ScriptedBrain) else "ok"),
                                     now=now, on_view=note_view,
                                     neigh=None if self.simulated else pi_neigh(cfg.network.iot_interface))

        # 통신 기록과 감사
        self.traffic = traffic
        if self.traffic is None and self.simulated and source is None:
            self.traffic = SimTraffic(cfg.devices, cfg.network.home_net, interface=cfg.network.iot_interface)
        self.audit: Optional[AuditService] = None
        if with_audit is None:
            with_audit = cfg.protection == "separation"
        if with_audit:
            src = source if source is not None else self.traffic
            if number is None and llm_a is None and llm_b is None and src is None and audit_cls is AuditService:
                self.audit = AuditService.from_config(cfg, self.core.as_role("audit"), now=now, rng=rng)
            else:
                health = "ok"
                if number is None:
                    number, health = load_or_bootstrap(cfg)
                if llm_a is None and llm_b is None:
                    llm_a, llm_b = build_auditors(cfg.audit.llm)
                cascade = Cascade(number, llm_a, llm_b, spot_check_rate=cfg.audit.spot_check_rate,
                                  rotate=cfg.audit.rotate, rng=rng or random.Random(0))
                baseline_path = None if self.simulated else cfg.resolve(cfg.network.baseline_path)
                collector = Collector(list(cfg.devices), cfg.network.home_net, Baseline(baseline_path))
                if src is None:
                    from .audit.collect import SystemSource
                    src = SystemSource(cfg.network.iot_interface)
                self.audit = audit_cls(cfg, self.core.as_role("audit"), cascade, collector, src,
                                       now=now, model_health=health)
        self._last_poll = now()
        self._threads: list[threading.Thread] = []
        self._stop = threading.Event()
        self._started = False
        self.screen = None

    # ------------------------------------------------------------------
    def keep_messages(self) -> None:
        """버스에 오간 메시지를 heard 에 모읍니다 (실험 기록, 시험용)."""
        self.tool.subscribe("*", lambda t, p: self.heard.append((t, p)))

    def topics(self, topic: str) -> list[dict]:
        return [p for t, p in self.heard if t == topic]

    def boot(self) -> None:
        """서비스들을 버스에 붙입니다 (스레드는 띄우지 않음)."""
        if self._started:
            return
        self._started = True
        self.hub.start()
        self.exec.start()
        if self.audit is not None:
            self.audit.start()
        self.sync_air()

    # ---- 가짜 전파 ----
    def sync_air(self) -> None:
        """가짜 통신 기록의 송신량을 판사 칩 대역의 '전파'에 옮깁니다. 전원이 끊긴 기기는 조용해집니다."""
        if not self.simulated or self.traffic is None:
            return
        for d in judged_devices(self.cfg):
            if d.name not in self.traffic.ips:
                continue
            cut = d.can_cut and self.link.state_of(d.name) == JudgeState.CUT
            self.traffic.set_online(d.name, not cut)
            self.link.set_air(d.name, int(self.traffic.total_tx_bps(d.name)))

    # ---- 가상 시간 ----
    def step(self, sec: float = 1.0) -> None:
        if self.clock is None:
            raise RuntimeError("step() 은 가상 시계(clock)를 줬을 때만 씁니다")
        self.boot()
        remaining = float(sec)
        while remaining > 1e-9:
            part = min(1.0, remaining)
            remaining -= part
            self.sync_air()
            self.clock.tick(part)          # 먼저 시계를 돌린다: 이 구간에 생긴 사건은 구간의 끝 시각으로 적힌다
            if self.simulated:
                self.link.advance(int(round(part * 1000)))
            if self.traffic is not None:
                self.traffic.advance(part)
            self.hub.tick()
            self.exec.process_pending()
            self.exec.tick()
            if self.audit is not None and self.clock() - self._last_poll >= self.cfg.audit.poll_interval_sec:
                self._last_poll = self.clock()
                self.audit.poll_once()
                self.hub.tick()
        self.hub.tick()

    def settle(self, rounds: int = 3) -> None:
        """시간을 거의 흘리지 않고 밀린 일(명령 대기줄, 상태 알림)만 처리합니다."""
        for _ in range(rounds):
            self.step(0.3)

    def snapshot(self) -> dict:
        return self.hub.state.snapshot()

    def say(self, text: str) -> None:
        self.tool.publish("user.say", {"text": text})

    def press_button(self, long: bool = False) -> None:
        """판사 박스의 버튼을 누릅니다 (대역일 때만. 진짜 보드에서는 사람이 누릅니다)."""
        if not self.simulated:
            raise RuntimeError("진짜 판사 칩의 버튼은 프로그램이 누를 수 없습니다")
        self.link.press_button(long=long)

    # ---- 실제 시간 ----
    def _pump(self, period: float = 0.1) -> None:
        last = time.monotonic()
        while not self._stop.is_set():
            time.sleep(period)
            now = time.monotonic()
            dt, last = now - last, now
            try:
                self.sync_air()
                self.link.advance(int(dt * 1000))
                if self.traffic is not None:
                    self.traffic.advance(dt)
            except Exception:
                if not self._stop.is_set():          # 끄는 중에 연결이 먼저 닫힌 것은 고장이 아니다
                    log.exception("judge stand-in failed")
                return

    def start(self) -> None:
        """실제 시간으로 돌립니다 (스레드)."""
        if self.clock is not None:
            raise RuntimeError("가상 시계를 준 Stack 은 step() 으로 돌립니다")
        self.boot()
        runners = [("hub", self.hub.run_forever), ("exec", self.exec.run_forever)]
        if self.audit is not None:
            runners.append(("audit", self.audit.run_forever))
        if self.simulated:
            runners.append(("judge-standin", self._pump))
        for name, fn in runners:
            t = threading.Thread(target=fn, name=name, daemon=True)
            t.start()
            self._threads.append(t)

    def start_screen(self, port: Optional[int] = None) -> int:
        """화면 서버를 켭니다. 열린 포트 번호를 돌려줍니다."""
        from .screen.server import ScreenServer
        self.screen = ScreenServer(self.cfg, self.core.as_role("screen"), port=port)
        if not self.screen.start():
            raise RuntimeError("화면 서버를 켜지 못했습니다 (포트가 이미 쓰이고 있는지 확인하세요)")
        return self.screen.bound_port

    def stop(self) -> None:
        self._stop.set()
        if self.screen is not None:
            self.screen.stop()
        if self.audit is not None:
            self.audit.stop()
        self.exec.stop()
        self.hub.stop()
        me = threading.current_thread()
        for t in self._threads:                      # 시간을 흘려 주던 스레드가 멈춘 뒤에 연결을 닫는다
            if t is not me:
                t.join(timeout=2)
        self._threads.clear()
        try:
            self.link.close()
        except Exception:
            pass
