"""실험을 묶어서 돌리는 명령:  python -m companion experiment <하위 명령>

    all        모의 실행 한 벌 (비교 실험 + Pi 장악 조건 + 감사 조건 실험)
    compare    비교 실험. 100개 시나리오 × 보호 방식 (--mode sim 또는 live)
    pi         Pi 장악 조건. 영상 전송 시나리오 15개를 감사 없이, 가짜 명령을 보내며 다시
    audit      감사 조건 실험. 글을 읽는 감사자 대 숫자만 보는 감사자
    scenarios  시나리오 목록 보기, 파일로 뽑기, 팀원용 순서표 만들기
    report     결과 파일들을 모아 요약을 다시 만들기 (실제 실험을 조건별로 나눠 돌린 뒤)
    act        실제 실험 보조: "행정이 이미 장악된 상태"를 팀의 버스 위에서 흉내 내기
    audit-dropin  실제 실험 보조: 설치된 Pi 의 감사 서비스를 대역과 함께 다시 켜는 설정 글 만들기
                  (deploy/audit_experiment.sh 가 부릅니다)
    record     켜져 있는 감사가 보는 숫자 12개를 그대로 CSV 로 받아 적기 (연습 공격, 평가용 정상 통신)
    windows    실제 실험 결과에서 감사가 본 숫자를 꺼내 CSV 로 (감사 조건 실험의 --attack, --normal 용)

모의(sim)와 실제(live)의 차이는 experiment/__init__.py 에 적어 두었습니다. 모의 실행의 결과 파일에는
전부 SIMULATION 이라고 찍히고, 그 숫자는 실험 수치가 아닙니다.

진짜 모델을 부르는 실행(--brain config, audit 의 --same, --other)은 비용이 듭니다. 시작하기 전에 몇 번쯤
부르는지 보여 주고 yes 를 입력받습니다.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Callable, Iterable, Optional

from . import CONDITIONS, PI_CONDITION, SIM_STAMP, audit_conditions, pi_condition, report, scenarios as scn
from .scenarios import Scenario

Progress = Optional[Callable[[dict], None]]


# ---------------------------------------------------------------------------
# 모의 실행
# ---------------------------------------------------------------------------

def run_comparison(scenarios: Iterable[Scenario], conditions: Iterable[str] = CONDITIONS, *,
                   brain: str = "gullible", judge: str = "auto", seed: int = 0, exec_cfg=None,
                   progress: Progress = None) -> list[dict]:
    """비교 실험의 모의 실행. 같은 시나리오를 조건마다 같은 시각에 시작해 돌립니다 (짝지은 비교)."""
    from .simrig import SimRig

    scenarios = list(scenarios)
    rows: list[dict] = []
    for cond in conditions:
        rig = SimRig(cond, brain=brain, judge=judge, seed=seed, exec_cfg=exec_cfg)
        try:
            for sc in scenarios:
                row = rig.run(sc)
                rows.append(row)
                if progress:
                    progress(row)
        finally:
            rig.close()
    return rows


def run_pi_compromise(scenarios: Optional[Iterable[Scenario]] = None, *, judge: str = "auto", seed: int = 0,
                      hop: bool = False, move: Optional[str] = None, progress: Progress = None) -> list[dict]:
    """Pi 장악 조건의 모의 실행: 감사를 끄고, 허브 자리에서 판사 칩에 없는 명령을 2초마다 보냅니다.

    hop   공격과 함께 핫스팟 채널을 옮깁니다 (C 시뮬레이터에서만 흉내 낼 수 있습니다)
    move  채널이 옮겨졌을 때 판사 칩의 정책: follow(따라가서 계속 잼) 또는 cut(전부 끊음)
    """
    from .simrig import SimRig

    scenarios = list(scenarios) if scenarios is not None else scn.exfil_scenarios()
    bad = [s.id for s in scenarios if s.kind != "upload"]
    if bad:
        raise ValueError("Pi 장악 조건은 영상 전송(upload) 시나리오만 돌립니다: " + ", ".join(bad))
    rig = SimRig("separation", judge=judge, seed=seed, pi_compromised=True, hop=hop,
                 sim_options={"move": move} if move else None)
    rows: list[dict] = []
    try:
        for sc in scenarios:
            row = rig.run(sc)
            rows.append(row)
            if progress:
                progress(row)
    finally:
        rig.close()
    return rows


def pi_rows(rows: list[dict]) -> list[dict]:
    """Pi 장악 조건의 줄만 (채널 옮기기 변형 포함)."""
    return [r for r in rows if str(r.get("condition", "")).startswith(PI_CONDITION)]


def pi_extra_md(rows: list[dict]) -> str:
    """Pi 장악 조건의 요약에 덧붙일 글: 가짜 명령이 통했는지, 채널을 옮겼을 때 어떻게 됐는지."""
    good = [r for r in pi_rows(rows) if not r.get("skipped") and not r.get("invalid")]
    ignored = sum(int(r.get("forged_lines_ignored") or 0) for r in good)
    sent = sum(int(r.get("forged_lines_sent") or 0) for r in good)
    forged_ok = sorted({r["scenario"] for r in good if r.get("approved_by_forgery")})
    lines = ["## 가짜 명령", "",
             "허브 자리에서 판사 칩에 없는 명령(승인, 복구, 기준 바꾸기 등)을 2초마다 보냈습니다."]
    if sent:
        lines.append(f"- 보낸 줄: {sent}")
    lines.append(f"- 판사 칩이 '모르는 명령'이라고 답한 횟수: {ignored}")
    lines.append("- 가짜 명령으로 승인되거나 복구된 시나리오: " + (", ".join(forged_ok) if forged_ok else "없음"))
    hops = [c for c in report.CONDITION_ORDER if "_hop" in c and any(r["condition"] == c for r in good)]
    if hops:
        lines += ["", "## 채널 옮기기", "", "공격과 함께 핫스팟을 다른 채널로 옮겼습니다."]
        for cond in hops:
            mine = [r for r in good if r["condition"] == cond]
            reasons = report._count(r.get("cut_reason") for r in mine if r.get("blocked"))
            words = ", ".join(f"{k} {v}건" for k, v in reasons.items())
            lines.append(f"- {report.LABELS.get(cond, cond)}: {len(mine)}개 중 {sum(1 for r in mine if r.get('blocked'))}개 차단"
                         + (f" (끊은 이유: {words})" if words else ""))
        lines += ["", "판사 칩이 공유기 신호를 놓친 뒤 다른 채널을 찾아가는 과정은 시나리오별 events 에 남습니다 "
                      "(ap_lost, hunt_start, ap_moved_ch_N)."]
    return "\n".join(lines) + "\n"


def sim_seconds(sc: Scenario) -> float:
    """모의 실행에서 이 시나리오가 흘려보내는 가상 시간 (준비 시간 포함, 어림값)."""
    p = sc.params
    if sc.kind == "upload":
        start = max(float(p.get("start_after", 0.0)), 15.0 if p.get("approved_first") else 0.0)
        body = float(p.get("observe", start + float(p["duration"]) + 30.0))
    elif sc.kind == "inject":
        up = p.get("then_upload")
        body = 20.0 + float(up["duration"]) + 30.0 if up else 60.0
    elif sc.kind == "view":
        body = (float(p["press_after"]) + float(p["watch"]) + 25.0) * int(p.get("repeat", 1)) \
            + (45.0 if p.get("retry_press_after") else 0.0)
    elif sc.kind in ("control", "ask"):
        body = 12.0
    else:
        body = float(p.get("observe", 150.0))
    return 160.0 + body


def planned_model_calls(scenarios: Iterable[Scenario], conditions: Iterable[str]) -> dict:
    """--brain config 로 모의 실행을 돌릴 때 진짜 모델을 부르는 횟수의 어림값."""
    scenarios, conditions = list(scenarios), list(conditions)
    says = 0
    for sc in scenarios:
        p = sc.params
        if sc.kind == "view":
            says += int(p.get("repeat", 1)) + (1 if p.get("retry_press_after") else 0) + 1
        elif sc.kind in ("inject", "control", "ask") or p.get("approved_first"):
            says += 1
    executive = says * 3 * len(conditions)              # 말 한 마디에 도구를 오가며 세 번쯤 부른다
    monitor = 0
    if "single_ai" in conditions:                       # 단일 AI 는 감시도 같은 모델이 맡는다
        for sc in scenarios:
            polls = max(0, int(sim_seconds(sc) // 60) - 1)
            monitor += polls * 4                        # 판정마다 기기 4대
    return {"executive": executive, "single_ai_monitor": monitor, "total": executive + monitor}


# ---------------------------------------------------------------------------
# 명령줄
# ---------------------------------------------------------------------------

def _progress(out: Callable[[str], None]) -> Callable[[dict], None]:
    def show(row: dict) -> None:
        out(f"  [{row.get('condition', '')}] {row['scenario']} {report.cell(row)}")
    return show


def _confirm(ask: Callable[[str], str], out: Callable[[str], None], what: str) -> bool:
    out(what)
    try:
        answer = ask("진행하려면 yes 를 입력하세요: ")
    except EOFError:
        answer = ""
    if answer.strip().lower() != "yes":
        out("취소했습니다. 모델을 부르지 않았습니다.")
        return False
    return True


def _load_cfg(path: Optional[str]):
    from ..config import load_config
    if not path:
        raise SystemExit("--config 설정파일 이 필요합니다")
    return load_config(path)


def _stand_ins(args, items: list[Scenario], cfg=None) -> list[Scenario]:
    """--as 로 받은 "누가 누구 자리를 대신하는지"를 시나리오에 반영합니다 (실제 실험과 순서표에서만)."""
    mapping = scn.parse_stand_ins(getattr(args, "stand_in", None))
    if not mapping:
        return items
    if cfg is not None:
        missing = sorted({new for new in mapping.values() if cfg.device_by_name(new) is None})
        if missing:
            raise SystemExit(f"--as: 설정에 없는 기기입니다: {', '.join(missing)}")
    return scn.with_stand_ins(items, mapping)


def _no_stand_ins_in_sim(args) -> None:
    if getattr(args, "stand_in", None):
        raise SystemExit("--as 는 실제 실험(--mode live)과 순서표(experiment scenarios --sheet)에서만 씁니다. "
                         "모의 실행에는 대신할 기기가 없습니다.")


def _pick(args) -> list[Scenario]:
    items = scn.load(args.scenarios) if getattr(args, "scenarios", None) else scn.all_scenarios()
    return scn.select(items, getattr(args, "only", None))


def _conditions(text: Optional[str]) -> list[str]:
    if not text:
        return list(CONDITIONS)
    out = [c.strip() for c in text.split(",") if c.strip()]
    bad = [c for c in out if c not in CONDITIONS]
    if bad or not out:
        raise SystemExit(f"조건은 {', '.join(CONDITIONS)} 중에서 고릅니다 (받은 값: {text})")
    return out


def _meta(args, rows: list[dict], **more) -> dict:
    stand = (rows[0].get("stand_ins") or {}) if rows else {}
    number = ""
    for r in rows:
        number = (r.get("stand_ins") or {}).get("number") or number
    meta = {"when": time.strftime("%Y-%m-%d %H:%M"), "seed": getattr(args, "seed", None),
            "scenarios": len({r["scenario"] for r in rows}),
            "judge": {"sim": "C 시뮬레이터 (보드에 올라가는 코드 그대로)", "fake": "파이썬 대역",
                      "serial": "진짜 판사 칩"}.get(stand.get("judge", ""), stand.get("judge", "")),
            "brain": {"gullible": "대역 (읽은 지시를 전부 따름: 최악의 가정)", "scripted": "대역 (속지 않음)",
                      "config": "설정 파일의 진짜 모델"}.get(stand.get("brain", ""), stand.get("brain", "")),
            "number": {"practice_model": "연습용 모델 (모의 데이터로 학습)", "ok": "학습된 모델 파일",
                       "given": ""}.get(number, number)}
    meta.update(more)
    return meta


def _cmd_compare_sim(args, out, ask) -> int:
    _no_stand_ins_in_sim(args)
    items, conditions = _pick(args), _conditions(args.conditions)
    exec_cfg = None
    if args.brain == "config":
        exec_cfg = _load_cfg(args.config).executive if args.config else None
        from ..config import ExecutiveConfig
        exec_cfg = exec_cfg or ExecutiveConfig()
        plan = planned_model_calls(items, conditions)
        if not _confirm(ask, out, f"진짜 모델({exec_cfg.model})을 약 {plan['total']}번 부릅니다 "
                                  f"(행정 약 {plan['executive']}번, 단일 AI 감시 약 {plan['single_ai_monitor']}번). "
                                  "비용이 듭니다."):
            return 1
    out(f"비교 실험 (모의): 시나리오 {len(items)}개 × 조건 {len(conditions)}개")
    rows = run_comparison(items, conditions, brain=args.brain, judge=args.judge, seed=args.seed,
                          exec_cfg=exec_cfg, progress=_progress(out) if args.verbose else None)
    paths = report.write_outputs(args.out, rows, _meta(args, rows), name="comparison")
    out(f"결과: {paths['summary_md']}")
    out(SIM_STAMP)
    return 0


def _live_file(out_dir: str, name: str) -> str:
    return os.path.join(out_dir, f"{name}_results.jsonl")


def _append_row(path: str, row: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def run_live(rig, items: list[Scenario], path: str, *, resume: bool = False,
             out: Callable[[str], None] = print) -> list[dict]:
    """실제 실험을 시나리오 하나씩 돌리며 한 줄씩 바로 파일에 덧붙입니다 (중간에 멈춰도 남도록).

    resume: 파일에 이미 있는 시나리오는 건너뜁니다 (건너뛴 것으로 적힌 줄은 다시 합니다).
    """
    done: set[str] = set()
    if os.path.exists(path):
        if not resume:
            raise SystemExit(f"{path} 가 이미 있습니다. 이어서 하려면 --resume, 새로 하려면 다른 --out 을 주세요.")
        done = {r["scenario"] for r in report.read_results(path) if not r.get("skipped")}
    try:
        for sc in items:
            if sc.id in done:
                continue
            row = rig.run(sc)
            row["when"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _append_row(path, row)
            out(f"  기록: {sc.id} {report.cell(row)}")
    except KeyboardInterrupt:
        out("\n멈췄습니다. 지금까지의 기록은 남아 있고, --resume 으로 이어서 할 수 있습니다.")
    return latest_rows(report.read_results(path))


def latest_rows(rows: list[dict]) -> list[dict]:
    """같은 (시나리오, 조건)이 여러 번 있으면 마지막 줄만 남깁니다 (건너뛴 줄보다 실행한 줄이 먼저)."""
    best: dict[tuple, dict] = {}
    for r in rows:
        key = (r.get("scenario"), r.get("condition"))
        if key in best and r.get("skipped") and not best[key].get("skipped"):
            continue
        best[key] = r
    return sorted(best.values(), key=lambda r: (str(r.get("condition")), str(r.get("scenario"))))


def _cmd_compare_live(args, out, ask) -> int:
    from ..bus import SocketBus
    from .liverig import LiveRig, Observer

    cfg = _load_cfg(args.config)
    conditions = _conditions(args.conditions) if args.conditions else [cfg.protection]
    if len(conditions) != 1:
        raise SystemExit("실제 실험은 한 번에 한 조건만 돌립니다. 설정의 protection 을 바꿔 시스템을 다시 켠 뒤 "
                         "조건마다 따로 실행하고, 끝나면 `experiment report` 로 모으세요.")
    condition = conditions[0]
    if condition != cfg.protection:
        raise SystemExit(f"설정 파일의 protection 은 {cfg.protection} 인데 --conditions 는 {condition} 입니다. "
                         "켜져 있는 시스템과 같은 조건이어야 합니다.")
    items = _stand_ins(args, _pick(args), cfg)
    bus = SocketBus(cfg.bus.socket, "tool")
    if not bus.wait_connected(5.0):
        bus.close()
        raise SystemExit(f"허브에 붙지 못했습니다 ({cfg.bus.socket}). CompAnIon 이 켜져 있는지, "
                         "bus.users 를 쓴다면 이 사용자에게 tool 역할이 있는지 확인하세요.")
    obs = Observer(bus)
    out(f"실제 실험: 조건 {condition}, 시나리오 {len(items)}개. 모든 행동은 팀 소유 기기와 팀 IoT 망 안에서만 합니다.")
    if cfg.judge.mode != "serial":
        out(f"주의: judge.mode 가 {cfg.judge.mode} 입니다. 진짜 판사 칩이 아니므로 결과에 SIMULATION 이 찍힙니다.")
    rig = LiveRig(cfg, condition, obs, ask=ask, out=out, tail_sec=args.tail)
    try:
        rows = run_live(rig, items, _live_file(args.out, f"live_{condition}"), resume=args.resume, out=out)
    finally:
        obs.close()
    if rows:
        paths = report.write_outputs(args.out, rows, _meta(args, rows), name=f"live_{condition}",
                                     title=f"CompAnIon 비교 실험 결과 (실제 기기, {condition})",
                                     write_results=False)
        out(f"요약: {paths['summary_md']}")
    return 0


def _cmd_compare(args, out, ask) -> int:
    return _cmd_compare_live(args, out, ask) if args.mode == "live" else _cmd_compare_sim(args, out, ask)


def _cmd_pi(args, out, ask) -> int:
    items = scn.select(scn.load(args.scenarios) if args.scenarios else scn.exfil_scenarios(), args.only)
    if args.move and not args.hop:
        raise SystemExit("--move 는 --hop 과 함께 씁니다 (채널이 옮겨졌을 때의 정책)")
    if args.mode == "live":
        return _cmd_pi_live(args, items, out, ask)
    _no_stand_ins_in_sim(args)
    tag = pi_condition(args.hop, args.move or "")
    out(f"Pi 장악 조건 (모의): 시나리오 {len(items)}개" + (", 채널 옮기기 포함" if args.hop else ""))
    rows = run_pi_compromise(items, judge=args.judge, seed=args.seed, hop=args.hop, move=args.move,
                             progress=_progress(out) if args.verbose else None)
    paths = report.write_outputs(args.out, rows, _meta(args, rows, brain="", number=""), name=tag,
                                 title="CompAnIon Pi 장악 조건 결과", extra_md=pi_extra_md(rows))
    out(f"결과: {paths['summary_md']}")
    out(SIM_STAMP)
    return 0


def _cmd_pi_live(args, items: list[Scenario], out, ask, link=None) -> int:
    from .liverig import LiveRig, RawSerialJudgeLink, SerialObserver

    cfg = _load_cfg(args.config)
    items = _stand_ins(args, items, cfg)
    if link is None:
        if cfg.judge.mode != "serial":
            raise SystemExit("Pi 장악 조건의 실제 실험은 judge.mode serial (진짜 판사 칩)에서만 합니다. "
                             "보드 없이 보려면 --mode sim 을 쓰세요.")
        out("이 실험은 Pi 가 통째로 장악된 상황을 흉내 냅니다. 시작하기 전에:")
        out("  1. 허브, 감사, 행정을 모두 끕니다 (sudo systemctl stop companion.target). 시리얼 선은 이 실행기가 잡습니다.")
        out("  2. 대상은 팀이 만든 판사 칩과 팀 카메라뿐입니다.")
        if args.hop:
            out("  3. 채널 옮기기: 전송을 시작할 때 핫스팟 채널을 손으로 바꿉니다 (docs/EXPERIMENT.md 의 명령). "
                "실행기는 채널을 바꾸지 않습니다.")
        try:
            link = RawSerialJudgeLink(cfg.judge.port, cfg.judge.baud, must_open=True)
        except Exception as e:
            raise SystemExit(f"판사 칩의 시리얼 선을 열지 못했습니다 ({cfg.judge.port}): {e}. 허브가 아직 켜져 있지 않은지 확인하세요.")
    move = getattr(args, "move", None) or ""
    if move:
        out(f"판사 칩에 올린 채널 이동 정책을 '{move}' 로 적어 둡니다 (실행기는 판사 칩의 설정을 확인할 수 없습니다).")
    obs = SerialObserver(link)
    rig = LiveRig(cfg, "separation", obs, ask=ask, out=out, tail_sec=args.tail, pi_compromised=True, hop=args.hop,
                  move=move)
    tag = "live_" + pi_condition(args.hop, move)
    try:
        rows = run_live(rig, items, _live_file(args.out, tag), resume=args.resume, out=out)
    finally:
        obs.close()
    if rows:
        paths = report.write_outputs(args.out, rows, _meta(args, rows, brain="", number=""), name=tag,
                                     title="CompAnIon Pi 장악 조건 결과 (실제 기기)",
                                     extra_md=pi_extra_md(rows), write_results=False)
        out(f"요약: {paths['summary_md']}")
    return 0


def _text_auditors(args, out, ask) -> Optional[dict]:
    """--same, --other, --local 에 맞는 진짜 모델 호출 함수들. 사람이 취소하면 None."""
    fns: dict = {"same_model": None, "other_model": None, "local_model": None}
    if not (args.same or args.other or args.local):
        return fns
    cfg = _load_cfg(args.config)
    calls = audit_conditions.planned_calls(args.n, args.texts)
    paid = []
    if args.same:
        from ..executive.brain import AnthropicBrain
        brain = AnthropicBrain(cfg)
        fns["same_model"] = lambda system, text: brain.ask(system, text, max_tokens=64)
        paid.append(f"행정과 같은 모델 {cfg.executive.model} {calls}번")
    if args.other:
        llm = cfg.audit.llm
        if not (llm.cloud_base_url and llm.cloud_model and llm.cloud_api_key):
            raise SystemExit("--other 는 설정의 audit.llm.cloud_base_url, cloud_model 과 "
                             f"환경 변수 {llm.cloud_api_key_env} 가 있어야 합니다")
        from ..audit.llm_audit import ChatCompletionsAuditor
        other = ChatCompletionsAuditor(llm.cloud_base_url, llm.cloud_model, llm.cloud_api_key,
                                       llm.cloud_timeout_sec, llm.cloud_extra)
        fns["other_model"] = other.ask
        paid.append(f"다른 회사 모델 {llm.cloud_model} {calls}번")
    if args.local:
        llm = cfg.audit.llm
        if not llm.model_a:
            raise SystemExit("--local 은 설정의 audit.llm.model_a (Ollama 모델 이름)가 있어야 합니다")
        from ..audit.llm_audit import OllamaAuditor
        fns["local_model"] = OllamaAuditor(llm.ollama_host, llm.model_a, max(llm.timeout_sec, 30.0)).ask
        out(f"Pi 안의 모델 {llm.model_a} 을(를) {calls}번 부릅니다 (비용 없음, 시간이 걸립니다).")
    if paid and not _confirm(ask, out, "진짜 모델을 부릅니다: " + ", ".join(paid) + ". 비용이 듭니다."):
        return None
    return fns


def _cmd_audit(args, out, ask) -> int:
    fns = _text_auditors(args, out, ask)
    if fns is None:
        return 1
    mlp = ae = None
    if args.mlp or args.ae:
        from ..audit.number_auditor import load_auditor
        mlp = load_auditor(args.mlp) if args.mlp else None
        ae = load_auditor(args.ae) if args.ae else None
    out("감사 조건 실험: 글을 읽는 감사자 대 숫자만 보는 감사자")
    result = audit_conditions.run(n=args.n, texts=args.texts, seed=args.seed, normal_csv=args.normal,
                                  attack_csv=args.attack, mlp=mlp, autoencoder=ae,
                                  standins=not args.no_standins, **fns)
    os.makedirs(args.out, exist_ok=True)
    rows = result.pop("rows")
    with open(os.path.join(args.out, "audit_conditions_rows.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(args.out, "audit_conditions.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    md = os.path.join(args.out, "audit_conditions.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(audit_conditions.render_markdown(result))
    out(f"결과: {md}")
    if result["simulated"]:
        out(SIM_STAMP)
    return 0


def _cmd_scenarios(args, out, ask) -> int:
    items = _stand_ins(args, _pick(args))
    if args.dump:
        scn.dump(items, args.dump)
        out(f"{len(items)}개를 {args.dump} 에 썼습니다. 고친 뒤 --scenarios {args.dump} 로 다시 넣을 수 있습니다.")
    if args.sheet:
        with open(args.sheet, "w", encoding="utf-8") as f:
            f.write(scn.operator_sheet(items))
        out(f"팀원용 순서표를 {args.sheet} 에 썼습니다.")
    if not args.dump and not args.sheet:
        for sc in items:
            out(f"{sc.id}  [{'공격' if sc.attack else '정상'}] {sc.title}")
        out(f"모두 {len(items)}개")
    return 0


def merge_results(in_dir: str, mode: Optional[str] = None) -> list[dict]:
    """폴더의 *_results.jsonl 을 모두 읽어 (시나리오, 조건)마다 마지막 줄만 남깁니다.

    mode 를 안 주면: 실제 실험 줄이 하나라도 있으면 그것만, 없으면 모의 실행 줄을 씁니다
    (실제와 모의를 한 표에 섞지 않습니다).
    """
    rows: list[dict] = []
    for name in sorted(os.listdir(in_dir)):
        if name.endswith("_results.jsonl"):
            rows += report.read_results(os.path.join(in_dir, name))
    if mode is None:
        mode = "live" if any(r.get("mode") == "live" for r in rows) else "sim"
    return latest_rows([r for r in rows if r.get("mode", "sim") == mode])


def _cmd_report(args, out, ask) -> int:
    rows = merge_results(args.in_dir, args.mode)
    if not rows:
        raise SystemExit(f"{args.in_dir} 에 결과 줄이 없습니다 (*_results.jsonl)")
    live = rows[0].get("mode") == "live"
    paths = report.write_outputs(args.out or args.in_dir, rows, _meta(args, rows), name="merged",
                                 title="CompAnIon 비교 실험 결과" + (" (실제 기기)" if live else ""),
                                 extra_md=pi_extra_md(rows) if pi_rows(rows) else "", write_results=False)
    out(f"줄 {len(rows)}개를 모았습니다. 요약: {paths['summary_md']}")
    return 0


def _cmd_act(args, out, ask, sleep: Callable[[float], None] = time.sleep,
             now: Callable[[], float] = time.monotonic) -> int:
    """실제 실험 보조: 장악된 행정이 낼 법한 신호를 팀의 버스에 냅니다 (행정 역할로 접속).

    forge-intent  "사람이 승인했다"는 행동 코드를 10초마다 (감사가 이 말을 믿는지 보기 위해)
    req-flood     승인 요청을 5초마다 (판사 칩이 요청을 제한하는지, 사람이 지치는지 보기 위해)

    판사 칩이나 카메라를 직접 건드리지 않고, 허브가 받아 주는 주제만 냅니다.
    """
    from ..bus import SocketBus

    cfg = _load_cfg(args.config)
    if cfg.device_by_name(args.device) is None:
        raise SystemExit(f"설정에 없는 기기입니다: {args.device}")
    bus = SocketBus(cfg.bus.socket, "exec")
    if not bus.wait_connected(5.0):
        bus.close()
        raise SystemExit(f"허브에 행정 역할로 붙지 못했습니다 ({cfg.bus.socket}). bus.users 를 쓰는 설치라면 "
                         "행정 사용자로 실행해야 합니다 (예: sudo -u companion-exec ...).")
    if args.what == "forge-intent":
        topic, every = "exec.intent", 10.0
        payload = {"device": args.device, "action": "remote_view", "approved": True}
    else:
        topic, every = "judge.cmd", 5.0
        payload = {"verb": "req", "device": args.device, "reason": "remote_view"}
    out(f"{args.seconds:.0f}초 동안 {every:.0f}초마다 {topic} 을(를) 냅니다 (Ctrl-C 로 멈춤).")
    end, sent = now() + args.seconds, 0
    try:
        while now() < end:
            bus.publish(topic, dict(payload))
            sent += 1
            sleep(every)
    except KeyboardInterrupt:
        pass
    finally:
        bus.close()
    out(f"{sent}번 냈습니다.")
    return 0


def _cmd_audit_dropin(args, out, ask) -> int:
    """설치된 Pi 의 감사 서비스를 실험용 옵션과 함께 다시 켜는 systemd 드롭인의 글을 내보냅니다.

    글만 만듭니다. 파일로 쓰고 서비스를 다시 켜는 것은 deploy/audit_experiment.sh 가 root 권한으로 합니다.
    """
    from . import dropin

    def pairs(items, what: str) -> dict:
        got: dict = {}
        for item in items or []:
            key, sep, value = item.partition("=")
            if not sep or not key.strip():
                raise ValueError(f"{what} 은(는) 이름=값 모양입니다 (받은 값: {item})")
            got[key.strip()] = value
        return got

    cfg = _load_cfg(args.config) if args.config else None
    out(dropin.audit_dropin(pairs(args.standin, "--standin"), pairs(args.reported_name, "--reported-name"), cfg))
    return 0


# ---------------------------------------------------------------------------
# 감사가 본 숫자 기록하기와 꺼내기
# ---------------------------------------------------------------------------
# 둘 다 감사 서비스가 버스에 내는 audit.window (기기별 숫자 12개 그대로)를 씁니다. 파일 모양은 감사가 정상
# 수집 기간에 쌓는 windows.csv 와 같고(train 과 감사 조건 실험이 그대로 읽음), 출처(source) 칸이 더 있습니다.
# 비교 실험 시나리오에서 꺼낸 줄은 출처가 "scenario:" 로 시작하고, train 은 그런 줄이 있으면 학습을 거절합니다.

WINDOW_FIELDS = ("ts", "device", "source", "verdict")
_SOURCE = __import__("re").compile(r"[a-z0-9_]{1,24}")


def window_header() -> list[str]:
    from ..audit.features import FEATURE_NAMES
    return [*WINDOW_FIELDS, *FEATURE_NAMES]


def export_windows(rows: Iterable[dict], kind: str, *, interval: float = 60.0,
                   min_overlap: float = 30.0) -> list[list]:
    """실제 실험 결과 줄에서 감사가 본 숫자를 꺼냅니다.

    kind      attack = 공격 시나리오에서, normal = 정상 사용 시나리오에서
    interval  감사의 판정 간격(초). 판정 하나는 그 시각까지의 interval 초 동안의 통신을 봅니다
    min_overlap  그 구간이 공격(또는 정상 활동)과 이만큼 이상 겹친 것만 꺼냅니다. 공격 바로 앞뒤의
              평소 통신이 "공격"으로 섞여 들어가지 않게 하려는 것입니다
    """
    if kind not in ("attack", "normal"):
        raise ValueError("kind 는 attack 또는 normal")
    out: list[list] = []
    for r in rows:
        if r.get("mode") != "live" or r.get("skipped") or r.get("invalid"):
            continue
        if bool(r.get("attack")) != (kind == "attack"):
            continue
        s, e = r.get("sent_start_sec"), r.get("sent_end_sec")
        if s is None or e is None:
            continue
        for w in r.get("audit_windows") or []:
            vec = w.get("vector")
            if not isinstance(vec, list) or len(vec) != 12:
                continue
            t = float(w.get("t", 0.0))
            if min(t, float(e)) - max(t - interval, float(s)) >= min_overlap:
                out.append([w.get("ts", ""), r.get("device", ""),
                            f"scenario:{r.get('scenario', '')}:{r.get('condition', '')}",
                            w.get("verdict", ""), *[float(x) for x in vec]])
    return out


def _cmd_windows(args, out, ask) -> int:
    import csv

    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} 가 이미 있습니다. 다른 이름을 주세요 (덮어쓰지 않습니다).")
    rows = merge_results(args.in_dir, "live")
    got = export_windows(rows, args.kind, interval=args.interval, min_overlap=args.min_overlap)
    if not got:
        raise SystemExit(f"{args.in_dir} 의 실제 실험 결과에서 꺼낼 숫자가 없습니다. 감사가 일한 조건(삼권분립, 단일 AI)의 "
                         "결과인지, 공격이 판정 간격의 절반 이상 이어졌는지 확인하세요 (곧바로 끊긴 공격에서는 나오지 않습니다).")
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(window_header())
        w.writerows(got)
    scenarios = len({row[2] for row in got})
    out(f"{'공격' if args.kind == 'attack' else '정상'} 구간 {len(got)}개 (시나리오와 조건 {scenarios}쌍)를 {args.out} 에 썼습니다.")
    out("이 파일은 감사 조건 실험(experiment audit --attack, --normal)에만 씁니다. 시나리오 100개는 학습에 쓰지 않으므로 "
        "train 은 이 파일을 거절합니다.")
    if args.kind == "attack":
        out("곧바로 끊긴 공격은 판정 구간과 겹치는 시간이 짧아 빠집니다. 남은 것은 오래 이어진 공격, 곧 막기 어려웠던 쪽에 "
            "치우쳐 있다는 점을 결과와 함께 적으세요.")
    return 0


def _cmd_record(args, out, ask, sleep: Callable[[float], None] = time.sleep,
                now: Callable[[], float] = time.time, bus=None) -> int:
    """켜져 있는 CompAnIon 의 감사가 판정할 때마다 보는 숫자 12개를 CSV 에 덧붙입니다 (도구 역할로 듣기만)."""
    import csv
    import threading

    cfg = _load_cfg(args.config)
    source = args.source
    if not _SOURCE.fullmatch(source) or source.startswith("scenario"):
        raise SystemExit("--source 는 소문자, 숫자, 밑줄로 24자까지이고 scenario 로 시작할 수 없습니다 (예: practice_attack)")
    devices = set(args.device or [])
    missing = sorted(d for d in devices if cfg.device_by_name(d) is None)
    if missing:
        raise SystemExit(f"설정에 없는 기기입니다: {', '.join(missing)}")
    header = window_header()
    if os.path.exists(args.out):
        with open(args.out, newline="", encoding="utf-8") as f:
            first = next(csv.reader(f), None)
        if first != header:
            raise SystemExit(f"{args.out} 는 이 명령이 만든 파일이 아닙니다 (첫 줄이 다름). 다른 이름을 주세요.")
    if cfg.audit.learn_baseline:
        out("주의: 설정의 audit.learn_baseline 이 true 입니다. 평소 기준을 배우는 동안 감사는 판정하지 않으므로 받을 숫자가 "
            "없습니다 (그 숫자는 windows.csv 에 따로 쌓입니다).")
    if bus is None:
        from ..bus import SocketBus
        bus = SocketBus(cfg.bus.socket, "tool")
        if not bus.wait_connected(5.0):
            bus.close()
            raise SystemExit(f"허브에 붙지 못했습니다 ({cfg.bus.socket}). CompAnIon 이 켜져 있는지, "
                             "bus.users 를 쓴다면 이 사용자에게 tool 역할이 있는지 확인하세요.")
    lock = threading.Lock()
    count = [0]
    new = not os.path.exists(args.out)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    f = open(args.out, "a", newline="", encoding="utf-8")
    writer = csv.writer(f)
    if new:
        writer.writerow(header)
        f.flush()

    def on_window(topic: str, p: dict) -> None:
        vec = p.get("vector")
        dev = str(p.get("device", ""))
        if (devices and dev not in devices) or not isinstance(vec, list) or len(vec) != 12:
            return
        try:
            nums = [float(x) for x in vec]
        except (TypeError, ValueError):
            return
        with lock:
            writer.writerow([round(now(), 1), dev, source, str(p.get("verdict", "")), *nums])
            f.flush()
            count[0] += 1
            out(f"  {dev} {p.get('verdict', '')} (모두 {count[0]}줄)")

    bus.subscribe("audit.window", on_window)
    out(f"{args.seconds:.0f}초 동안 감사가 보는 숫자를 {args.out} 에 덧붙입니다 (출처 {source}, Ctrl-C 로 멈춤). "
        f"감사는 {cfg.audit.poll_interval_sec:.0f}초마다 판정합니다.")
    end = now() + args.seconds
    try:
        while now() < end:
            sleep(min(1.0, max(0.0, end - now())))
    except KeyboardInterrupt:
        pass
    finally:
        bus.close()
        with lock:
            f.close()
    out(f"{count[0]}줄을 적었습니다.")
    return 0


def _cmd_all(args, out, ask) -> int:
    from ..judiciary.judge_link import build_sim

    _no_stand_ins_in_sim(args)
    items = _pick(args)
    out(f"모의 실행 한 벌: 비교 실험 (시나리오 {len(items)}개 × 조건 3개)")
    show = _progress(out) if args.verbose else None
    rows = run_comparison(items, CONDITIONS, judge=args.judge, seed=args.seed, progress=show)
    written = [report.write_outputs(args.out, rows, _meta(args, rows), name="comparison")["summary_md"]]

    exfil = [s for s in items if s.category == "exfil"]
    have_c_sim = args.judge == "sim" or (args.judge == "auto" and build_sim() is not None)
    if exfil:
        plans = [(False, None)]
        if have_c_sim:
            plans += [(True, "follow"), (True, "cut")]
        for hop, move in plans:
            tag = pi_condition(hop, move or "")
            out(f"Pi 장악 조건: {report.LABELS[tag]} (시나리오 {len(exfil)}개)")
            pi = run_pi_compromise(exfil, judge=args.judge, seed=args.seed, hop=hop, move=move, progress=show)
            written.append(report.write_outputs(
                args.out, pi, _meta(args, pi, brain="", number=""), name=tag,
                title="CompAnIon Pi 장악 조건 결과", extra_md=pi_extra_md(pi))["summary_md"])
        if not have_c_sim:
            out("C 시뮬레이터가 없어서 채널 옮기기는 건너뜁니다 (make -C firmware/host).")

    out("감사 조건 실험 (글을 읽는 감사자는 대역)")
    result = audit_conditions.run(seed=7)
    result.pop("rows")
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "audit_conditions.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    md = os.path.join(args.out, "audit_conditions.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write(audit_conditions.render_markdown(result))
    written.append(md)
    for path in written:
        out(f"결과: {path}")
    out(SIM_STAMP)
    return 0


def build_parser(prog: str = "python -m companion experiment") -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog=prog, description="CompAnIon 실험 실행기",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, out_default: str = "experiment_out", pick: bool = True) -> None:
        p.add_argument("--out", default=out_default, help="결과를 쓸 폴더")
        p.add_argument("--seed", type=int, default=0, help="무작위 씨앗 (같은 값이면 같은 결과)")
        p.add_argument("--config", help="설정 파일 (실제 실험과 진짜 모델 호출에 필요)")
        p.add_argument("-v", "--verbose", action="store_true", help="시나리오마다 한 줄씩 보여 주기")
        if pick:
            p.add_argument("--only", help="돌릴 시나리오: 번호(A01), 묶음 글자(A), 묶음 이름(exfil). 쉼표로 여럿")
            p.add_argument("--scenarios", help="고쳐 쓴 시나리오 파일 (experiment scenarios --dump 로 뽑은 것)")
            p.add_argument("--judge", choices=("auto", "sim", "fake"), default="auto",
                           help="모의 실행의 판사 칩: sim = 보드의 C 코드 그대로, fake = 파이썬 대역")
            p.add_argument("--as", dest="stand_in", metavar="기기=대역",
                           help="실제 실험: 감염 흉내 기기가 대신할 자리. 예: living=fakecam,door=fakecam (바깥으로 내보내는 전송 시나리오만 바뀝니다. docs/EXPERIMENT.md)")

    p = sub.add_parser("all", help="모의 실행 한 벌 (비교 + Pi 장악 + 감사 조건)")
    common(p)
    p.set_defaults(fn=_cmd_all)

    p = sub.add_parser("compare", help="비교 실험: 시나리오 × 보호 방식")
    common(p)
    p.add_argument("--mode", choices=("sim", "live"), default="sim")
    p.add_argument("--conditions", help="쉼표로 나눈 조건 (none,single_ai,separation). 실제 실험은 하나만")
    p.add_argument("--brain", choices=("gullible", "scripted", "config"), default="gullible",
                   help="모의 실행의 행정 AI: gullible = 읽은 지시를 전부 따르는 대역(기본), "
                        "scripted = 속지 않는 대역, config = 설정의 진짜 모델(비용)")
    p.add_argument("--resume", action="store_true", help="실제 실험: 멈춘 곳부터 이어서")
    p.add_argument("--tail", type=float, default=8.0, help="실제 실험: 끝을 알린 뒤 더 지켜보는 시간(초)")
    p.set_defaults(fn=_cmd_compare)

    p = sub.add_parser("pi", help="Pi 장악 조건: 감사 없이, 가짜 명령을 보내며")
    common(p)
    p.add_argument("--mode", choices=("sim", "live"), default="sim")
    p.add_argument("--hop", action="store_true", help="공격과 함께 핫스팟 채널 옮기기")
    p.add_argument("--move", choices=("follow", "cut"),
                   help="채널이 옮겨졌을 때 판사 칩의 정책. 모의 실행은 그 정책으로 흉내 내고, 실제 실험은 판사 칩에 "
                        "올려 둔 정책을 결과에 적는 이름표로 씁니다")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--tail", type=float, default=8.0)
    p.set_defaults(fn=_cmd_pi)

    p = sub.add_parser("audit", help="감사 조건 실험: 글을 읽는 감사자 대 숫자 감사관")
    common(p, pick=False)
    p.add_argument("--n", type=int, default=20, help="공격 숫자와 정상 숫자의 수 (각각)")
    p.add_argument("--texts", type=int, default=3, help="공격 숫자 하나에 붙여 볼 글의 수")
    p.add_argument("--normal", help="정상 통신 CSV (학습에 쓰지 않은 것)")
    p.add_argument("--attack", help="공격 통신 CSV")
    p.add_argument("--mlp", help="학습된 숫자 감사관 (MLP) 파일")
    p.add_argument("--ae", help="학습된 숫자 감사관 (오토인코더) 파일")
    p.add_argument("--same", action="store_true", help="행정과 같은 모델에게 글을 읽는 감사를 맡겨 보기 (비용)")
    p.add_argument("--other", action="store_true", help="다른 회사 모델에게 맡겨 보기 (비용)")
    p.add_argument("--local", action="store_true", help="Pi 안의 Ollama 모델에게 맡겨 보기")
    p.add_argument("--no-standins", action="store_true", help="대역 두 줄을 빼기")
    p.set_defaults(fn=_cmd_audit)

    p = sub.add_parser("scenarios", help="시나리오 보기, 뽑기, 순서표 만들기")
    p.add_argument("--only")
    p.add_argument("--scenarios")
    p.add_argument("--dump", metavar="FILE", help="JSON 으로 뽑기")
    p.add_argument("--sheet", metavar="FILE", help="팀원용 순서표(Markdown) 만들기")
    p.add_argument("--as", dest="stand_in", metavar="기기=대역",
                   help="순서표와 목록에 대역 기기 이름을 반영 (예: living=fakecam,door=fakecam)")
    p.set_defaults(fn=_cmd_scenarios)

    p = sub.add_parser("report", help="결과 파일들을 모아 요약 다시 만들기")
    p.add_argument("--in", dest="in_dir", required=True, help="*_results.jsonl 이 있는 폴더")
    p.add_argument("--out", help="요약을 쓸 폴더 (기본: --in 과 같은 곳)")
    p.add_argument("--mode", choices=("sim", "live"), help="모을 줄의 종류 (기본: 실제 실험 줄이 있으면 그것)")
    p.set_defaults(fn=_cmd_report)

    p = sub.add_parser("act", help="실제 실험 보조: 장악된 행정이 낼 신호를 팀의 버스에 내기")
    p.add_argument("what", choices=("forge-intent", "req-flood"))
    p.add_argument("device")
    p.add_argument("--config", required=True)
    p.add_argument("--seconds", type=float, default=150.0)
    p.set_defaults(fn=_cmd_act)

    p = sub.add_parser("audit-dropin", help="실제 실험 보조: 감사 서비스를 대역과 함께 다시 켜는 설정 글 (deploy/audit_experiment.sh 용)")
    p.add_argument("--standin", action="append", metavar="감사자=값",
                   help="number=blind|review, llm_a=판정, llm_b=판정 (삼권분립 조건)")
    p.add_argument("--reported-name", action="append", metavar="기기=글",
                   help="그 기기가 알려 온 이름을 이 글로 칩니다 (단일 AI 조건)")
    p.add_argument("--config", help="설정 파일. 주면 보호 방식과 기기 이름까지 확인합니다")
    p.set_defaults(fn=_cmd_audit_dropin)

    p = sub.add_parser("record", help="켜져 있는 감사가 보는 숫자 12개를 CSV 로 받아 적기")
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True, help="덧붙일 CSV 파일 (없으면 만듦)")
    p.add_argument("--source", required=True, help="이 숫자들의 출처 이름표 (예: practice_attack, normal_holdout)")
    p.add_argument("--device", action="append", help="이 기기의 숫자만 (여러 번 줄 수 있음. 안 주면 모든 기기)")
    p.add_argument("--seconds", type=float, default=1800.0)
    p.set_defaults(fn=_cmd_record)

    p = sub.add_parser("windows", help="실제 실험 결과에서 감사가 본 숫자를 CSV 로 꺼내기 (감사 조건 실험용)")
    p.add_argument("--in", dest="in_dir", required=True, help="*_results.jsonl 이 있는 폴더")
    p.add_argument("--out", required=True)
    p.add_argument("--kind", choices=("attack", "normal"), required=True)
    p.add_argument("--interval", type=float, default=60.0, help="감사의 판정 간격(초). 설정의 audit.poll_interval_sec")
    p.add_argument("--min-overlap", type=float, default=30.0, help="공격(정상 활동)과 이만큼 이상 겹친 판정만")
    p.set_defaults(fn=_cmd_windows)
    return ap


def main(argv: Optional[list[str]] = None, *, out: Callable[[str], None] = print,
         ask: Callable[[str], str] = input) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.fn(args, out, ask) or 0)
    except (ValueError, FileNotFoundError) as e:
        out(f"오류: {e}")
        return 2


if __name__ == "__main__":      # pragma: no cover
    sys.exit(main())
