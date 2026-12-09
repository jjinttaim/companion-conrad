#!/usr/bin/env bash
# CompAnIon 라즈베리파이 준비 스크립트 (Raspberry Pi OS Bookworm 또는 Trixie, 64비트, Pi 5 기준).
#
#   sudo deploy/setup_pi.sh --dry-run     # 무엇을 할지 보기만 (아무것도 바꾸지 않음)
#   sudo deploy/setup_pi.sh               # 설치 (핫스팟은 건드리지 않음)
#   sudo deploy/setup_pi.sh --hotspot     # 설치 + IoT 전용 와이파이(핫스팟) 만들기
#
# 하는 일
#   1. 필요한 꾸러미 설치 (python3-venv, conntrack)
#   2. 역할마다 다른 리눅스 사용자 만들기 (companion-hub, -exec, -audit, -screen)와 그룹 companion
#   3. 코드를 /opt/companion 에 복사하고 파이썬 가상환경 만들기
#   4. 폴더 만들기: /etc/companion (설정), /var/lib/companion/hub 와 /audit (역할별 기록)
#   5. 설치용 설정 만들기 (/etc/companion/config.yaml, 이미 있으면 그대로 둠)
#   6. 연결별 바이트 수 세기 켜기 (감사가 통신량을 읽으려면 필요)
#   7. systemd 서비스 등록 (켜지는 않습니다. 설정을 고친 뒤 직접 켭니다)
#   8. (--hotspot 을 줬을 때만) IoT 전용 와이파이: 2.4GHz, 채널 고정, 기기끼리 격리
#
# 여러 번 돌려도 됩니다. 이미 있는 설정 파일과 비밀 파일은 덮어쓰지 않습니다.
# 하지 않는 일: Home Assistant 와 Ollama 설치 (deploy/homeassistant, deploy/ollama 의 설명을 따라 하세요),
#               판사 칩 펌웨어 올리기 (firmware/README.md), 서비스 켜기.
#
# 주의: 이 스크립트는 Claude 가 작성했고 실제 라즈베리파이에서는 아직 돌려 보지 못했습니다.
#       처음에는 꼭 --dry-run 으로 훑어보고, 오류가 나면 메시지를 그대로 알려 주세요.

set -euo pipefail

PREFIX=/opt/companion
ETC=/etc/companion
STATE=/var/lib/companion
GROUP=companion
ROLES=(hub exec audit screen)
HOTSPOT_NAME=companion-iot
IOT_IF=${IOT_IF:-wlan0}
IOT_SSID=${IOT_SSID:-CompAnIon-IoT}
IOT_ADDR=${IOT_ADDR:-192.168.50.1/24}

DRY=0
HOTSPOT=0
PACKAGES=1
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --hotspot) HOTSPOT=1 ;;
    --skip-packages) PACKAGES=0 ;;      # 인터넷이 없을 때: apt 와 pip 를 건너뜁니다
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "모르는 옵션: $arg (--dry-run, --hotspot, --skip-packages)" >&2; exit 2 ;;
  esac
done

SRC=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OPERATOR=${SUDO_USER:-}
if [ "$OPERATOR" = root ]; then OPERATOR=""; fi

say()  { printf '\n== %s\n' "$*"; }
note() { printf '   %s\n' "$*"; }
run()  {                        # 명령을 보여 주고, --dry-run 이 아니면 실행한다
  printf '   +'; printf ' %q' "$@"; printf '\n'
  if [ "$DRY" = 0 ]; then "$@"; fi
}
have() { command -v "$1" >/dev/null 2>&1; }

if [ "$DRY" = 0 ] && [ "$(id -u)" != 0 ]; then
  echo "root 권한이 필요합니다: sudo $0 $*" >&2
  exit 1
fi
if [ ! -f "$SRC/pi/config.example.yaml" ] || [ ! -d "$SRC/deploy/systemd" ]; then
  echo "이 스크립트는 CompAnIon 폴더 안의 deploy/ 에서 실행해야 합니다 (찾은 위치: $SRC)" >&2
  exit 1
fi
[ "$DRY" = 1 ] && echo "(--dry-run: 아래 명령을 보여 주기만 하고 실행하지 않습니다)"

# ---------------------------------------------------------------------------
say "1. 꾸러미"
if [ "$PACKAGES" = 1 ]; then
  run apt-get update
  run apt-get install -y python3-venv python3-pip conntrack iproute2
else
  note "건너뜀 (--skip-packages)"
fi

# ---------------------------------------------------------------------------
say "2. 사용자와 그룹 (역할마다 다른 리눅스 사용자)"
if ! getent group "$GROUP" >/dev/null; then
  run groupadd --system "$GROUP"
else
  note "그룹 $GROUP: 이미 있음"
fi
for role in "${ROLES[@]}"; do
  user="companion-$role"
  if ! getent passwd "$user" >/dev/null; then
    run useradd --system --gid "$GROUP" --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin "$user"
  else
    note "사용자 $user: 이미 있음"
  fi
done
if getent group dialout >/dev/null; then
  run usermod -aG dialout companion-hub        # 판사 칩의 USB 시리얼을 여는 것은 허브뿐
else
  note "dialout 그룹이 없습니다. 판사 칩 포트의 권한을 직접 확인하세요."
fi
if [ -n "$OPERATOR" ]; then
  run usermod -aG "$GROUP" "$OPERATOR"         # say, monitor, 실험 실행기를 쓰는 사람
  note "$OPERATOR 은(는) 다시 로그인해야 그룹이 적용됩니다."
else
  note "sudo 로 실행한 사람을 알 수 없어 도구용 사용자(tool)를 정하지 않았습니다. 설정의 bus.users 에 직접 넣으세요."
fi

# ---------------------------------------------------------------------------
say "3. 코드와 파이썬 가상환경 ($PREFIX)"
run install -d -o root -g root -m 755 "$PREFIX"
for part in pi firmware deploy docs; do
  if [ -d "$SRC/$part" ]; then
    run rm -rf "$PREFIX/$part"
    run cp -a "$SRC/$part" "$PREFIX/$part"
  fi
done
[ -f "$SRC/README.md" ] && run install -m 644 "$SRC/README.md" "$PREFIX/README.md"
# 시험 찌꺼기는 가져가지 않는다. 코드는 root 것이라 서비스들이 고칠 수 없다
run find "$PREFIX" -depth \( -name __pycache__ -o -name .pytest_cache \) -exec rm -rf {} +
if [ ! -x "$PREFIX/venv/bin/python" ]; then
  run python3 -m venv "$PREFIX/venv"
fi
# 서비스 사용자들은 이 폴더에 쓸 수 없으므로, 파이썬이 빨리 뜨도록 여기서 미리 번역해 둔다 (실패해도 동작에는 지장 없음)
run "$PREFIX/venv/bin/python" -m compileall -q "$PREFIX/pi/companion" || note "미리 번역하지 못했습니다 (동작에는 지장 없음)."
run chown -R root:root "$PREFIX"
run chmod -R go-w "$PREFIX"
if [ "$PACKAGES" = 1 ]; then
  run "$PREFIX/venv/bin/pip" install --upgrade pip
  run "$PREFIX/venv/bin/pip" install -r "$PREFIX/pi/requirements.txt"
else
  note "pip 설치 건너뜀 (--skip-packages). 나중에: $PREFIX/venv/bin/pip install -r $PREFIX/pi/requirements.txt"
fi

# ---------------------------------------------------------------------------
say "4. 폴더 (설정과 역할별 기록)"
run install -d -o root -g "$GROUP" -m 750 "$ETC"
run install -d -o root -g "$GROUP" -m 750 "$STATE"
run install -d -o companion-hub -g "$GROUP" -m 750 "$STATE/hub"       # 사건 기록, 판사 칩 공개키: 허브만 씀
run install -d -o companion-audit -g "$GROUP" -m 750 "$STATE/audit"   # 모델, 평소 기준: 감사만 씀

# ---------------------------------------------------------------------------
say "5. 설정 파일 ($ETC)"
if [ ! -e "$ETC/config.yaml" ]; then
  run python3 "$SRC/deploy/make_pi_config.py" "$SRC/pi/config.example.yaml" "$ETC/config.yaml" --operator "$OPERATOR"
  run chown root:"$GROUP" "$ETC/config.yaml"
  run chmod 640 "$ETC/config.yaml"
else
  note "$ETC/config.yaml: 이미 있어서 그대로 둡니다"
fi
for name in exec audit; do
  if [ ! -e "$ETC/$name.env" ]; then
    run install -o root -g root -m 600 "$SRC/deploy/systemd/$name.env.example" "$ETC/$name.env"
  else
    note "$ETC/$name.env: 이미 있어서 그대로 둡니다"
  fi
done

# ---------------------------------------------------------------------------
say "6. 연결별 바이트 수 세기 (nf_conntrack_acct)"
if [ "$DRY" = 0 ]; then
  echo nf_conntrack > /etc/modules-load.d/companion.conf
  echo "net.netfilter.nf_conntrack_acct = 1" > /etc/sysctl.d/90-companion.conf
fi
note "/etc/modules-load.d/companion.conf 와 /etc/sysctl.d/90-companion.conf 를 씁니다 (재부팅 뒤에도 유지)"
if have modprobe && have sysctl; then
  run modprobe nf_conntrack || note "nf_conntrack 모듈을 올리지 못했습니다 (컨테이너 안이면 정상)."
  run sysctl -q -w net.netfilter.nf_conntrack_acct=1 || note "지금은 켜지 못했습니다. 재부팅 뒤 sysctl net.netfilter.nf_conntrack_acct 로 1 인지 확인하세요."
fi

# ---------------------------------------------------------------------------
say "7. systemd 서비스 등록"
if have systemctl && [ -d /etc/systemd/system ]; then
  for unit in companion.target companion-hub.service companion-audit.service companion-exec.service companion-screen.service; do
    run install -o root -g root -m 644 "$SRC/deploy/systemd/$unit" "/etc/systemd/system/$unit"
  done
  run systemctl daemon-reload || note "systemd 가 돌고 있지 않습니다 (컨테이너 안이면 정상)."
  run systemctl enable companion.target || note "등록하지 못했습니다. 재부팅 뒤 다시 실행하세요."
else
  note "systemctl 이 없어 건너뜁니다."
fi

# ---------------------------------------------------------------------------
if [ "$HOTSPOT" = 1 ]; then
  say "8. IoT 전용 와이파이 ($IOT_SSID, $IOT_IF)"
  if [ "$DRY" = 0 ] && ! have nmcli; then
    echo "nmcli(NetworkManager)가 없습니다. Raspberry Pi OS Bookworm 이상에서 실행하세요." >&2
    exit 1
  fi
  channel=6
  if [ -r "$ETC/config.yaml" ]; then
    channel=$(sed -n 's/^  wifi_channel: *\([0-9][0-9]*\).*/\1/p' "$ETC/config.yaml" | head -1)
    channel=${channel:-6}
  fi
  note "채널 $channel (설정의 network.wifi_channel, 판사 칩의 JUDGE_WIFI_CHANNEL 과 같아야 합니다)"
  note "주의: $IOT_IF 가 지금 다른 와이파이에 붙어 있다면 그 연결은 끊깁니다."
  note "      Pi 의 인터넷은 유선(eth0)으로 연결하고, 이 작업은 모니터를 꽂았거나 유선으로 접속한 상태에서 하세요."
  if [ "$DRY" = 0 ]; then
    read -r -p "   계속할까요? [y/N] " answer
    case "$answer" in y|Y|yes) ;; *) echo "   핫스팟은 만들지 않았습니다."; HOTSPOT=0 ;; esac
  fi
fi
if [ "$HOTSPOT" = 1 ]; then
  psk=""
  if [ "$DRY" = 0 ] && ! nmcli -t -f NAME connection show | grep -qx "$HOTSPOT_NAME"; then
    while [ ${#psk} -lt 12 ]; do
      read -r -s -p "   IoT 와이파이 비밀번호 (12자 이상, 화면에 보이지 않습니다): " psk; echo
    done
  fi
  if [ "$DRY" = 1 ] || ! nmcli -t -f NAME connection show | grep -qx "$HOTSPOT_NAME"; then
    run nmcli connection add type wifi ifname "$IOT_IF" con-name "$HOTSPOT_NAME" ssid "$IOT_SSID" connection.autoconnect yes
  else
    note "연결 $HOTSPOT_NAME: 이미 있어서 설정만 맞춥니다 (비밀번호는 그대로)"
  fi
  # 2.4GHz, 채널 고정(판사 칩이 한 채널만 듣기 때문), 기기끼리 직접 통신 막기(ap-isolation),
  # shared = Pi 가 주소를 나눠 주고 인터넷을 이어 줌. 그래야 기기의 통신이 Pi 의 연결 기록에 남는다.
  run nmcli connection modify "$HOTSPOT_NAME" \
      802-11-wireless.mode ap 802-11-wireless.band bg 802-11-wireless.channel "$channel" \
      802-11-wireless.ap-isolation 1 \
      ipv4.method shared ipv4.addresses "$IOT_ADDR" ipv6.method disabled
  if [ -n "$psk" ]; then
    # 비밀번호는 화면에 찍지 않는다
    printf '   + nmcli connection modify %s wifi-sec.key-mgmt wpa-psk wifi-sec.psk (숨김)\n' "$HOTSPOT_NAME"
    nmcli connection modify "$HOTSPOT_NAME" wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$psk"
  elif [ "$DRY" = 1 ]; then
    note "+ nmcli connection modify $HOTSPOT_NAME wifi-sec.key-mgmt wpa-psk wifi-sec.psk (물어본 비밀번호)"
  fi
  # 20MHz 폭 고정은 NetworkManager 1.50 이상에서만 됩니다 (Trixie). 안 되면 넘어갑니다.
  run nmcli connection modify "$HOTSPOT_NAME" 802-11-wireless.channel-width 20mhz \
    || note "채널 폭 고정을 지원하지 않는 버전입니다 (2.4GHz 핫스팟의 기본 폭은 20MHz 라 대개 문제없습니다)."
  run nmcli connection up "$HOTSPOT_NAME"
  note "확인: nmcli -f GENERAL.STATE,IP4.ADDRESS device show $IOT_IF  /  iw dev $IOT_IF info (channel $channel)"
fi

# ---------------------------------------------------------------------------
say "끝. 이어서 할 일"
cat <<EOF
   1. 설정 고치기:      sudo nano $ETC/config.yaml      (기기의 MAC, 릴레이 번호, 기준값)
      점검:             cd $PREFIX/pi && sudo -u companion-hub ../venv/bin/python -m companion check --config $ETC/config.yaml
   2. 키와 토큰 넣기:   sudo nano $ETC/exec.env  /  sudo nano $ETC/audit.env
   3. Home Assistant:   $PREFIX/deploy/homeassistant/README.md
      감사 A (Ollama):  $PREFIX/deploy/ollama/README.md
   4. 판사 칩:          $PREFIX/firmware/README.md 대로 올리고 USB 로 꽂기
      판사 칩 설정표:   cd $PREFIX/pi && ../venv/bin/python -m companion judge-table --config $ETC/config.yaml
   5. 숫자 감사관 학습: 정상 수집 기간이 끝난 뒤
                        cd $PREFIX/pi && sudo -u companion-audit ../venv/bin/python -m companion train --config $ETC/config.yaml
   6. 켜기:             sudo systemctl start companion.target
      보기:             systemctl status 'companion-*'   /   journalctl -u companion-hub -f
   7. 화면 자동 실행:   $PREFIX/deploy/kiosk/README.md
EOF
