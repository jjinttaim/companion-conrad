"""판정 기준(rule.py): 문서에 적은 기준이 코드에서 그대로 나오는지 표로 확인합니다."""

from __future__ import annotations

import pytest

from companion.audit import rule
from companion.audit.features import DeviceWindow
from companion.audit.llm_audit import SYSTEM_PROMPT
from companion.model import DeviceKind, Verdict

N, R, H = Verdict.NORMAL, Verdict.REVIEW, Verdict.HIGH_RISK
CAM, PLUG = DeviceKind.CAMERA, DeviceKind.PLUG


def vec(kind=CAM, usual=350_000, times=1.0, conns=2, outside=2, new_dest=0, new_conns=0, approved=False):
    return DeviceWindow(tx_bytes=usual * times, rx_bytes=100_000, conn_count=conns, new_dest_count=new_dest,
                        external_dest_count=outside, new_conn_count=new_conns, tx_baseline=usual,
                        hour_of_day=12.0, kind=kind, user_approved=approved).to_vector()


@pytest.mark.parametrize("why, kwargs, expected", [
    ("평소", dict(), N),
    ("평소의 4배 (클립 올리기), 평소 가던 곳", dict(times=4.0), N),
    ("평소의 6배를 밖으로", dict(times=6.0), H),
    ("평소의 40배를 밖으로", dict(times=40.0), H),
    ("평소의 40배지만 사람이 승인한 동안", dict(times=40.0, approved=True), N),
    ("평소의 40배지만 집 안으로만", dict(times=40.0, outside=0), R),
    ("집 안으로만 가다가 처음 보는 곳이 생김", dict(times=40.0, outside=0, new_dest=1), H),
    ("조금 늘었고 처음 보는 곳이 생김", dict(times=2.5, new_dest=1), R),
    ("처음 보는 곳이 생겼지만 양은 평소 그대로", dict(new_dest=1), N),
    ("새 연결이 갑자기 많음", dict(new_conns=6), R),
    ("플러그 평소", dict(kind=PLUG, usual=2_400), N),
    ("플러그가 평소의 3배지만 아주 작은 양", dict(kind=PLUG, usual=2_400, times=3.0), N),
    ("플러그가 평소의 20배 (분당 48 kB)", dict(kind=PLUG, usual=2_400, times=20.0), R),
    ("플러그가 평소의 100배 (분당 240 kB)를 밖으로", dict(kind=PLUG, usual=2_400, times=100.0), H),
    ("카메라가 평소의 3배, 평소 가던 곳", dict(times=3.0), N),
])
def test_rule_table(why, kwargs, expected):
    assert rule.rule_verdict(vec(**kwargs)) == expected, why


def test_judge_disagreement_asks_for_review():
    """Pi 가 센 값은 평소 같은데 판사 칩이 전파로 잰 값이 기준을 넘는다: 두 측정이 어긋난 것."""
    assert rule.rule_verdict(vec(), over_judge=True) == R
    assert rule.rule_verdict(vec(approved=True), over_judge=True) == N


def test_explicit_arguments_override_the_vector():
    v = vec(times=40.0)
    assert rule.rule_verdict(v, approved=True) == N
    assert rule.rule_verdict(vec(kind=CAM, usual=2_400, times=20.0), PLUG) == R


@pytest.mark.parametrize("kind", list(DeviceKind))
def test_kind_code_round_trip(kind):
    assert rule.kind_from_code(vec(kind=kind)[10]) == kind


def test_prompt_states_the_same_numbers():
    for value in (rule.FAR_ABOVE_USUAL, rule.BULK_BYTES_PER_MIN, rule.ABOVE_USUAL,
                  rule.NOTABLE_BYTES_PER_MIN, rule.OUTSIDE_RATIO, rule.MANY_NEW_CONNECTIONS):
        assert f"{value:g}" in SYSTEM_PROMPT
