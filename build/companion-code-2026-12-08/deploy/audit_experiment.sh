#!/usr/bin/env bash
# CompAnIon 실험 보조: 설치된 라즈베리파이에서 감사 서비스를 실험용 옵션과 함께 잠깐 다시 켭니다.
#
#   sudo bash deploy/audit_experiment.sh on --standin number=blind
#   sudo bash deploy/audit_experiment.sh on --standin number=review --standin llm_a=normal
#   sudo bash deploy/audit_experiment.sh on --reported-name '기기=글'      # 단일 AI 조건에서만
#   sudo bash deploy/audit_experiment.sh off        # 제품 상태로 되돌리기
#   bash deploy/audit_experiment.sh status          # 지금 실험용 옵션이 걸려 있는지 보기
#   맨 앞에 --dry-run 을 붙이면 무엇을 할지 보여 주기만 합니다.
#
# 언제 쓰나: 비교 실험의 D 묶음처럼 "감사자 하나가 이미 속았다"고 가정하는 시나리오 (docs/EXPERIMENT.md).
#
# 왜 필요한가: 감사 서비스는 연결 기록을 읽는 권한 하나를 systemd 에게서 받아서 돕니다. 사람이 손으로
#   띄운 감사 프로세스에는 그 권한이 없어서 통신을 보지 못합니다. 그래서 서비스는 그대로 두고 실행 명령
#   한 줄만 잠깐 바꿉니다 (/run 아래의 드롭인). 사용자, 권한, 굳히기 설정은 제품과 똑같습니다.
#
# 안전장치: 드롭인은 root 만 만들 수 있고, 재부팅하면 저절로 사라집니다. 걸려 있는 동안에는
#   deploy/check_install.sh 가 "문제"로 알려 줍니다. 실험이 끝나면 꼭 off 를 실행하세요.
#
# 주의: Claude 가 작성했고 실제 라즈베리파이에서는 아직 돌려 보지 못했습니다.

set -euo pipefail

PREFIX=${PREFIX:-/opt/companion}
CONFIG=${CONFIG:-/etc/companion/config.yaml}
PY=${PY:-$PREFIX/venv/bin/python}
DROPIN_DIR=${DROPIN_DIR:-/run/systemd/system/companion-audit.service.d}
DROPIN="$DROPIN_DIR/experiment.conf"
UNIT=companion-audit.service

DRY=0
if [ "${1:-}" = "--dry-run" ]; then DRY=1; shift; fi
action=${1:-}
[ $# -gt 0 ] && shift

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; }
run() {                         # 명령을 보여 주고, --dry-run 이 아니면 실행한다
  printf '   +'; printf ' %q' "$@"; printf '\n'
  if [ "$DRY" = 0 ]; then "$@"; fi
}
need_root() {
  if [ "$DRY" = 0 ] && [ "$(id -u)" != 0 ]; then
    echo "root 권한이 필요합니다: sudo bash $0 $action ..." >&2
    exit 1
  fi
}
restart_and_report() {
  run systemctl daemon-reload
  run systemctl restart "$UNIT"
  if [ "$DRY" = 1 ]; then return; fi
  sleep 3
  if systemctl is-active --quiet "$UNIT"; then
    echo "   감사 서비스가 다시 켜졌습니다."
  else
    echo "   문제: 감사 서비스가 켜지지 않았습니다. journalctl -u companion-audit -n 30 으로 확인하세요." >&2
    return 1
  fi
}

case "$action" in
  on)
    need_root
    if [ ! -x "$PY" ] || [ ! -d "$PREFIX/pi/companion" ]; then
      echo "CompAnIon 이 $PREFIX 에 설치돼 있지 않습니다 (deploy/setup_pi.sh 를 먼저 돌리세요)." >&2
      exit 2
    fi
    # 옵션 검사와 글 만들기는 파이썬이 합니다. 틀린 옵션이면 여기서 멈추고 아무것도 바꾸지 않습니다
    if ! text=$(cd "$PREFIX/pi" && "$PY" -m companion experiment audit-dropin --config "$CONFIG" "$@"); then
      printf '%s\n' "$text" >&2
      exit 2
    fi
    echo "== 감사 서비스를 실험용 옵션과 함께 다시 켭니다 (제품 상태가 아닙니다)"
    printf '%s\n' "$text" | sed 's/^/   | /'
    if [ "$DRY" = 0 ]; then
      install -d -o root -g root -m 755 "$DROPIN_DIR"
      printf '%s\n' "$text" > "$DROPIN"
      chmod 644 "$DROPIN"
    fi
    echo "   $DROPIN 에 씁니다"
    restart_and_report
    echo "   끝나면 꼭 되돌리세요: sudo bash $0 off"
    ;;
  off)
    need_root
    echo "== 감사 서비스를 제품 상태로 되돌립니다"
    if [ -e "$DROPIN" ]; then
      run rm -f "$DROPIN"
      if [ "$DRY" = 0 ]; then rmdir "$DROPIN_DIR" 2>/dev/null || true; fi
    else
      echo "   실험용 옵션이 걸려 있지 않습니다 (그래도 감사를 다시 켭니다)."
    fi
    restart_and_report
    ;;
  status)
    if [ -e "$DROPIN" ]; then
      echo "실험용 옵션이 걸려 있습니다 (제품 상태가 아닙니다): $DROPIN"
      sed 's/^/   | /' "$DROPIN"
      echo "되돌리기: sudo bash $0 off"
    else
      echo "실험용 옵션 없음 (제품 상태)."
    fi
    if command -v systemctl >/dev/null 2>&1; then
      state=$(systemctl is-active "$UNIT" 2>/dev/null || true)
      echo "감사 서비스: ${state:-알 수 없음}"
    fi
    ;;
  -h|--help|"")
    usage
    [ -n "$action" ] || exit 2
    ;;
  *)
    echo "모르는 명령: $action (on, off, status)" >&2
    usage >&2
    exit 2
    ;;
esac
