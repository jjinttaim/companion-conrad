#!/usr/bin/env bash
# CompAnIon 설치 확인: 역할 분리가 "설정 파일에 적혀 있는 것"이 아니라 "실제로 걸려 있는지"를 봅니다.
#
#   sudo deploy/check_install.sh            # companion.target 을 켠 뒤에 실행
#
# 보는 것
#   1. 네 프로세스가 각자 다른 리눅스 사용자로 돌고 있는가
#   2. 버스 소켓: 그룹 companion 만 들어올 수 있는가
#   3. 역할 행세가 거절되는가 (행정 사용자가 "나는 감사다", 감사 사용자가 "나는 행정이다" ...)
#   4. 파일: 행정이 감사의 모델과 기준을, 감사가 허브의 사건 기록을 고칠 수 없는가. 서로의 키를 읽을 수 없는가
#   5. 연결별 바이트 수 세기가 켜져 있는가
#   6. 판사 칩의 시리얼 포트를 허브가 열 수 있는가
#   7. 핫스팟 채널이 설정과 같은가 (핫스팟을 만든 경우)
#   8. 설정 파일 점검 (python -m companion check)
#   9. 비교 실험용 설정이 남아 있지 않은가 (감사자 대역, 보호 방식)
#
# 아무것도 바꾸지 않습니다. 줄마다 "OK" 또는 "문제"로 시작하고, 문제가 하나라도 있으면 1 로 끝납니다.
# 주의: Claude 가 작성했고 실제 라즈베리파이에서는 아직 돌려 보지 못했습니다.

set -uo pipefail

PREFIX=${PREFIX:-/opt/companion}
CONFIG=${CONFIG:-/etc/companion/config.yaml}
ETC=$(dirname "$CONFIG")
STATE=${STATE:-/var/lib/companion}
PY="$PREFIX/venv/bin/python"
problems=0

ok()   { printf 'OK    %s\n' "$*"; }
bad()  { printf '문제  %s\n' "$*"; problems=$((problems + 1)); }
skip() { printf '건너뜀 %s\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }
as()   { local user=$1; shift; runuser -u "$user" -- "$@"; }     # 그 사용자로 명령 실행

if [ "$(id -u)" != 0 ]; then
  echo "다른 사용자로 바꿔 가며 확인하므로 root 권한이 필요합니다: sudo $0" >&2
  exit 2
fi
for f in "$PY" "$CONFIG" "$PREFIX/pi/tools/role_probe.py"; do
  [ -e "$f" ] || { echo "없습니다: $f (deploy/setup_pi.sh 를 먼저 돌리세요)" >&2; exit 2; }
done
cd "$PREFIX/pi" || exit 2

socket_path=$("$PY" -c 'import sys
from companion.config import load_config
print(load_config(sys.argv[1]).bus.socket)' "$CONFIG" 2>/dev/null)
[ -n "$socket_path" ] || { echo "설정 파일을 읽지 못했습니다: $CONFIG" >&2; exit 2; }

echo "== 1. 프로세스와 사용자"
for role in hub exec audit screen; do
  user="companion-$role"
  if pgrep -u "$user" -f "companion $role" >/dev/null 2>&1; then
    ok "$role: $user 사용자로 돌고 있음"
  else
    bad "$role: $user 사용자로 도는 프로세스가 없음 (sudo systemctl start companion.target, journalctl -u companion-$role)"
  fi
done
# 명령줄이 파이썬으로 시작하는 것만 본다 (sudo -u 나 runuser 로 다른 사용자의 것을 띄운 껍데기는 root 것이어도 괜찮다)
if pgrep -u root -f "^[^ ]*python[0-9.]* -m companion (hub|exec|audit|screen)( |$)" >/dev/null 2>&1; then
  bad "root 로 도는 CompAnIon 프로세스가 있음 (역할 분리가 걸리지 않습니다)"
else
  ok "root 로 도는 CompAnIon 프로세스 없음"
fi

echo "== 2. 버스 소켓 ($socket_path)"
if [ -S "$socket_path" ]; then
  perms=$(stat -c '%a %U %G' "$socket_path")
  if [ "$perms" = "660 companion-hub companion" ]; then ok "소켓 권한 $perms"; else bad "소켓 권한이 $perms (660 companion-hub companion 이어야 함)"; fi
  if as nobody test -w "$socket_path" 2>/dev/null; then bad "그룹 밖의 사용자(nobody)가 소켓에 쓸 수 있음"; else ok "그룹 밖의 사용자는 소켓에 닿지 못함"; fi
else
  bad "소켓이 없음 (허브가 꺼져 있음)"
fi

echo "== 3. 역할 행세"
probe() { as "$1" "$PY" tools/role_probe.py --socket "$socket_path" --role "$2" 2>/dev/null; }
expect() {      # 사용자, 역할, 기대하는 답
  local got
  got=$(probe "$1" "$2")
  if [ "$got" = "$3" ]; then ok "$1 이(가) '$2' 라고 하면: $got"; else bad "$1 이(가) '$2' 라고 하면: $got (기대: $3)"; fi
}
if [ -S "$socket_path" ]; then
  expect companion-exec exec accepted
  expect companion-audit audit accepted
  expect companion-screen screen accepted
  expect companion-exec audit denied
  expect companion-exec screen denied
  expect companion-audit exec denied
  expect companion-screen exec denied
  expect companion-screen audit denied
  expect companion-exec hub denied
  got=$(probe nobody tool)
  if [ "$got" = accepted ]; then bad "nobody 가 도구 역할을 받음"; else ok "nobody 는 아무 역할도 받지 못함 ($got)"; fi
else
  skip "소켓이 없어 확인하지 못함"
fi

echo "== 4. 파일 권한"
cannot_write() {  # 사용자, 경로, 설명
  if [ ! -e "$2" ]; then bad "$2 이(가) 없음"; return; fi
  if as "$1" test -w "$2" 2>/dev/null; then bad "$1 이(가) $3 을(를) 고칠 수 있음 ($2)"; else ok "$1 은(는) $3 을(를) 고칠 수 없음"; fi
}
cannot_read() {
  if [ ! -e "$2" ]; then skip "$2 이(가) 없음"; return; fi
  if as "$1" test -r "$2" 2>/dev/null; then bad "$1 이(가) $3 을(를) 읽을 수 있음 ($2)"; else ok "$1 은(는) $3 을(를) 읽을 수 없음"; fi
}
can_write() {
  if as "$1" test -w "$2" 2>/dev/null; then ok "$1 은(는) $3 에 쓸 수 있음"; else bad "$1 이(가) $3 에 쓸 수 없음 ($2)"; fi
}
can_write companion-hub "$STATE/hub" "자기 기록 폴더"
can_write companion-audit "$STATE/audit" "자기 폴더"
cannot_write companion-exec "$STATE/audit" "감사의 모델과 평소 기준"
cannot_write companion-exec "$STATE/hub" "허브의 사건 기록"
cannot_write companion-screen "$STATE/audit" "감사의 모델과 평소 기준"
cannot_write companion-audit "$STATE/hub" "허브의 사건 기록"
cannot_write companion-hub "$STATE/audit" "감사의 모델과 평소 기준"
for f in "$STATE/audit"/*; do
  [ -e "$f" ] && cannot_write companion-exec "$f" "감사의 파일 $(basename "$f")"
done
for user in companion-hub companion-exec companion-audit companion-screen; do
  cannot_write "$user" "$PREFIX/pi/companion" "프로그램 코드"
  cannot_write "$user" "$CONFIG" "설정 파일"
done
cannot_read companion-audit "$ETC/exec.env" "행정의 키"
cannot_read companion-screen "$ETC/exec.env" "행정의 키"
cannot_read companion-hub "$ETC/exec.env" "행정의 키"
cannot_read companion-exec "$ETC/audit.env" "감사의 키"
cannot_read companion-exec "$ETC/exec.env" "키 파일 (systemd 가 대신 읽어 넘겨 줍니다)"

echo "== 5. 연결별 바이트 수 세기"
if have sysctl && acct=$(sysctl -n net.netfilter.nf_conntrack_acct 2>/dev/null); then
  if [ "$acct" = 1 ]; then ok "nf_conntrack_acct = 1"; else bad "nf_conntrack_acct = $acct (감사가 통신량을 읽지 못합니다. deploy/setup_pi.sh 6단계)"; fi
else
  bad "nf_conntrack_acct 를 읽지 못함 (nf_conntrack 모듈이 올라와 있지 않음)"
fi
if have conntrack; then ok "conntrack 명령 있음"; else bad "conntrack 명령이 없음 (sudo apt install conntrack)"; fi

echo "== 6. 판사 칩 시리얼 포트"
judge=$("$PY" -c 'import sys
from companion.config import load_config
c = load_config(sys.argv[1]).judge
print(c.mode, c.port)' "$CONFIG" 2>/dev/null)
mode=${judge%% *}; port=${judge#* }
if [ "$mode" != serial ]; then
  bad "judge.mode 가 $mode (진짜 판사 칩이 아니라 대역으로 돌고 있습니다)"
elif [ ! -e "$port" ]; then
  bad "$port 이(가) 없음 (판사 칩이 꽂혀 있지 않거나 포트 이름이 다름. ls /dev/serial/by-id/ 로 확인)"
elif as companion-hub test -r "$port" -a -w "$port"; then
  ok "허브가 $port 을(를) 열 수 있음"
  for user in companion-exec companion-audit companion-screen; do
    if as "$user" test -w "$port" 2>/dev/null; then bad "$user 도 판사 칩 포트에 쓸 수 있음 (허브만 가능해야 함)"; else ok "$user 은(는) 판사 칩 포트에 쓸 수 없음"; fi
  done
else
  bad "허브가 $port 을(를) 열 수 없음 (companion-hub 가 dialout 그룹인지 확인)"
fi

echo "== 7. 핫스팟 채널"
want=$("$PY" -c 'import sys
from companion.config import load_config
n = load_config(sys.argv[1]).network
print(n.wifi_channel, n.iot_interface)' "$CONFIG" 2>/dev/null)
want_ch=${want%% *}; iface=${want#* }
if have iw && now_ch=$(iw dev "$iface" info 2>/dev/null | sed -n 's/.*channel \([0-9]*\) .*/\1/p') && [ -n "$now_ch" ]; then
  if [ "$now_ch" = "$want_ch" ]; then ok "$iface 채널 $now_ch (설정과 같음)"; else bad "$iface 채널이 $now_ch 인데 설정은 $want_ch (판사 칩이 다른 채널을 듣게 됩니다)"; fi
  if iw dev "$iface" info 2>/dev/null | grep -q "width: 20 MHz"; then ok "채널 폭 20MHz"; else bad "채널 폭이 20MHz 가 아님 (판사 칩이 일부 프레임을 놓칠 수 있습니다)"; fi
else
  skip "$iface 의 채널을 읽지 못함 (핫스팟을 아직 만들지 않았거나 iw 가 없음)"
fi

echo "== 8. 설정 점검"
if as companion-hub "$PY" -m companion check --config "$CONFIG"; then ok "설정 점검 통과"; else bad "설정 점검에서 문제가 나옴 (위의 글 참고)"; fi

echo "== 9. 비교 실험용 설정"
dropin=${DROPIN_DIR:-/run/systemd/system/companion-audit.service.d}/experiment.conf
if [ -e "$dropin" ]; then
  bad "감사 서비스에 실험용 대역이 걸려 있음 ($dropin). 되돌리기: sudo bash $PREFIX/deploy/audit_experiment.sh off"
else
  ok "감사 서비스에 실험용 대역 없음"
fi
protection=$("$PY" -c 'import sys
from companion.config import load_config
print(load_config(sys.argv[1]).protection)' "$CONFIG" 2>/dev/null)
if [ "$protection" = separation ]; then
  ok "보호 방식 separation (제품)"
else
  bad "보호 방식이 ${protection:-알 수 없음} (비교 실험용 조건입니다. 제품은 protection: separation)"
fi

echo
if [ "$problems" = 0 ]; then echo "문제 없음."; exit 0; fi
echo "문제 $problems 건. 위에서 '문제'로 시작하는 줄을 확인하세요."
exit 1
