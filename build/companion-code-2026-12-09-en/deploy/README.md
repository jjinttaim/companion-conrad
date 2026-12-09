# 라즈베리파이 설치 안내

CompAnIon 메인 브레인을 라즈베리파이 5 에 설치하고 켜는 순서입니다. 처음부터 끝까지 한 번에 하지 말고,
단계마다 결과를 확인하며 진행하세요.

> 이 폴더의 스크립트는 Claude 가 작성했고, 인터넷이 끊긴 버리는 컨테이너 안에서만 돌려 보았습니다
> (`docs/VERIFICATION.md` 6장). 실제 라즈베리파이에서는 아직 돌려 보지 못했습니다. 처음에는 꼭 `--dry-run` 으로
> 훑어보고, 오류가 나면 메시지를 그대로 알려 주세요.

## 이 폴더에 있는 것

| 파일 | 하는 일 |
| --- | --- |
| `setup_pi.sh` | 설치: 역할별 사용자, 코드 복사, 파이썬 가상환경, 폴더와 권한, 설정 파일, systemd 등록, (선택) IoT 전용 와이파이 |
| `check_install.sh` | 설치 확인: 역할 분리가 실제로 걸려 있는지 봅니다. 아무것도 바꾸지 않습니다 |
| `audit_experiment.sh` | 비교 실험 때만: 감사 서비스를 감사자 대역과 함께 잠깐 다시 켜기 (`docs/EXPERIMENT.md` 10장) |
| `make_pi_config.py` | `setup_pi.sh` 가 부릅니다. 예시 설정을 설치용 경로로 바꿔 `/etc/companion/config.yaml` 을 만듭니다 |
| `systemd/` | 서비스 파일 네 개와 묶음(`companion.target`), 비밀 파일 예시(`exec.env.example`, `audit.env.example`) |
| `homeassistant/` | Home Assistant 설치와 행정 전용 토큰 만들기 |
| `ollama/` | 기기 안 감사 A (Ollama, Qwen 3.5) 설치 |
| `kiosk/` | 켜지면 홀로그램 얼굴을 전체 화면으로 띄우기 |
| `companion.env.example` | 노트북에서 개발용으로 돌릴 때만 씁니다 (Pi 설치에서는 쓰지 않음) |

## 설치된 모습

| 위치 | 주인과 권한 | 무엇 |
| --- | --- | --- |
| `/opt/companion` | root, 다른 사용자는 읽기만 | 코드와 파이썬 가상환경 (`venv/`). 서비스들은 코드를 고칠 수 없습니다 |
| `/etc/companion/config.yaml` | root:companion 640 | 설정. 그룹 companion 만 읽습니다 |
| `/etc/companion/exec.env` | root 600 | 행정의 키 (클라우드 모델, Home Assistant 토큰) |
| `/etc/companion/audit.env` | root 600 | 감사 B 의 키 |
| `/var/lib/companion/hub` | companion-hub 750 | 사건 기록, 판사 칩이 보낸 줄, 판사 칩 공개키 |
| `/var/lib/companion/audit` | companion-audit 750 | 숫자 감사관 모델, 평소 기준, 정상 수집 숫자 |
| `/run/companion/bus.sock` | companion-hub:companion 660 | 권력 사이의 메시지 버스 (허브가 켜질 때 만듦) |

리눅스 사용자는 역할마다 하나씩입니다: `companion-hub`, `companion-exec`, `companion-audit`, `companion-screen`.
비밀 파일 두 개는 root 만 읽고, systemd 가 각 서비스에만 넘겨 줍니다. 그래서 행정은 감사의 키를, 감사는 행정의 키를
읽지 못합니다. 버스는 리눅스 사용자를 보고 역할을 정하므로, 행정 프로세스가 "나는 감사다"라고 해도 받아들여지지 않습니다.

## 0. 준비물

- 라즈베리파이 5, Raspberry Pi OS 64비트 (Bookworm 또는 Trixie).
- **유선 인터넷(eth0).** 내장 와이파이(wlan0)는 IoT 전용 핫스팟이 되므로, Pi 의 인터넷은 유선으로 씁니다.
- 이 폴더 전체를 Pi 의 홈 폴더에 복사합니다 (예: `~/CompAnIon`). USB 메모리로 옮겨도 됩니다.
- 판사 칩: `firmware/README.md` 대로 올린 ESP32-S3 와 USB **데이터** 선.

## 1. 설치

```bash
cd ~/CompAnIon
sudo bash deploy/setup_pi.sh --dry-run     # 무엇을 할지 보기만 (아무것도 바꾸지 않음)
sudo bash deploy/setup_pi.sh               # 설치 (핫스팟은 건드리지 않음)
```

IoT 전용 와이파이(2.4GHz, 채널 고정, 기기끼리 격리)까지 만들려면 `--hotspot` 을 붙입니다. 이때 wlan0 의 다른 와이파이
연결은 끊기므로, 모니터와 키보드를 꽂았거나 유선으로 접속한 상태에서 하세요. 비밀번호(12자 이상)를 물어봅니다.

```bash
sudo bash deploy/setup_pi.sh --hotspot
```

- 여러 번 돌려도 됩니다. 이미 있는 설정 파일과 비밀 파일은 덮어쓰지 않습니다.
- `sudo` 로 실행한 사람이 그룹 companion 에 들어가 `say`, `monitor`, 실험 실행기를 쓸 수 있게 됩니다. **다시 로그인**해야 적용됩니다.
- 인터넷이 없을 때는 `--skip-packages` 로 `apt` 와 `pip` 를 건너뛸 수 있습니다. 나중에 화면에 나온 `pip install` 명령을 직접 돌립니다.
- `~/CompAnIon` 의 코드를 고쳤다면 `setup_pi.sh` 를 다시 돌려야 `/opt/companion` 에 반영됩니다 (설정과 키는 그대로 둡니다).

## 2. 설정 고치기

```bash
sudo nano /etc/companion/config.yaml
```

꼭 고칠 곳:

| 항목 | 무엇을 넣나 |
| --- | --- |
| `devices:` 의 `mac` | 기기마다 실제 MAC (Tapo 앱의 기기 정보, 또는 기기가 핫스팟에 붙은 뒤 `ip neigh`) |
| `devices:` 의 `relay_channel`, `thresh_bps` | 판사 박스의 릴레이 번호 (저전압 기기만), `firmware/README.md` 의 "기준값 정하기"로 잰 값 |
| `devices:` 의 `ha_entity` | 조명과 플러그의 Home Assistant 엔티티 이름 |
| `network.wifi_channel` | 핫스팟 채널. 판사 칩의 `JUDGE_WIFI_CHANNEL` 과 같아야 합니다 |
| `home_assistant.allow_entities` | 행정이 켜고 끌 수 있는 조명과 플러그의 엔티티 이름 (카메라는 넣을 수 없음) |
| `audit.llm.cloud_base_url`, `cloud_model` | 감사 B. 행정과 **다른 회사**의 모델. 비워 두면 감사 B 를 끕니다 |
| `screen:` | 화면 방향과 반사 보정 (`deploy/kiosk/README.md`) |

고친 뒤에는 점검합니다. "Problem:" 으로 시작하는 줄이 없어야 합니다.

```bash
cd /opt/companion/pi
sudo -u companion-hub ../venv/bin/python -m companion check --config /etc/companion/config.yaml
```

판사 칩 설정(`judge_config.h`)에 붙여 넣을 기기 표는 같은 설정에서 뽑습니다. 나온 표를 판사 칩을 올리는 노트북의
`firmware/judge_config/judge_config.h` 에 붙여 넣고 다시 올립니다.

```bash
../venv/bin/python -m companion judge-table --config /etc/companion/config.yaml
```

## 3. 키와 토큰

```bash
sudo nano /etc/companion/exec.env      # ANTHROPIC_API_KEY, HA_TOKEN
sudo nano /etc/companion/audit.env     # AUDIT_B_API_KEY (감사 B 를 쓸 때만)
```

- 행정의 클라우드 모델 키는 Claude Console 에서 만든 API 키입니다. 비워 두면 정해진 말만 알아듣는 대역이 대신합니다.
- Home Assistant 토큰은 `deploy/homeassistant/README.md` 3번대로 **관리자가 아닌** 사용자로 만듭니다.
- 이 두 파일을 깃허브, 메신저, 공유 드라이브에 올리지 마세요.

## 4. Home Assistant, 감사 A, 판사 칩

1. Home Assistant: `deploy/homeassistant/README.md` (설치, Tapo 등록, 토큰, `ha_smoke_test.py` 로 확인).
2. 감사 A: `deploy/ollama/README.md` (`companion-audit` 모델 만들기). 없어도 고정 규칙이 대신 판정합니다.
3. 판사 칩: `firmware/README.md` 대로 올리고 USB 로 꽂습니다. 잠그기(`docs/LOCKING.md`)는 비교 실험이 끝난 뒤에 합니다.

## 5. 켜기와 보기

```bash
sudo systemctl start companion.target           # 네 서비스를 한 번에 켜기
systemctl status 'companion-*'                  # 상태
journalctl -u companion-hub -f                  # 허브의 기록 (exec, audit, screen 도 같은 모양)
sudo bash /opt/companion/deploy/check_install.sh   # 역할 분리가 실제로 걸려 있는지 확인
```

`check_install.sh` 의 줄은 모두 "OK" 로 시작해야 합니다. 판사 칩이 꽂혀 있지 않거나 핫스팟을 아직 만들지 않았다면 그 줄은
"PROBLEM" 이나 "SKIPPED" 로 시작합니다.

설정을 고친 뒤에는 `sudo systemctl restart companion.target` 으로 다시 켭니다. 끄려면 `sudo systemctl stop companion.target`.

운영자 계정(설치할 때 `sudo` 를 친 사람)으로 말을 걸거나 오가는 메시지를 볼 수 있습니다.

```bash
cd /opt/companion/pi
../venv/bin/python -m companion say --config /etc/companion/config.yaml --wait 10 turn on the desk lamp
../venv/bin/python -m companion monitor --config /etc/companion/config.yaml --topic 'judge.*'
```

## 6. 평소 통신 모으기와 숫자 감사관 학습

설치 직후의 숫자 감사관은 모의 데이터로 만든 연습용 모델입니다. 1주쯤 평소 통신을 모은 뒤 학습합니다.
순서는 `docs/EXPERIMENT.md` 의 4.2 에 있습니다 (`audit.learn_baseline: true` 로 모으고, `false` 로 되돌린 뒤 `train`).
비교 실험 시나리오 100개에서 나온 숫자는 학습에 쓰지 않습니다. `train` 이 그런 줄을 발견하면 멈춥니다.

## 7. 화면 자동 실행

`deploy/kiosk/README.md`. 화면 서버는 같은 Pi 의 브라우저만 받습니다 (`http://127.0.0.1:8080`).

## 8. 카메라 원격 보기 (버튼 승인 뒤에만)

행정 AI 에게 "Show me the living camera" 처럼 말하면, 행정은 판사 칩에 승인 요청(REQ)만 보냅니다. 판사 박스의 버튼을
누르면 승인 시간(기본 300초) 동안만 원격 보기가 열리고, 시간이 끝나거나 차단되면 닫힙니다.

설정의 `executive.remote_view_command` 를 비워 두면 화면 상태만 바뀝니다. 실제 영상을 윗단 망의 노트북에서 보려면
중계를 씁니다.

```yaml
executive:
  remote_view_command: "/opt/companion/venv/bin/python tools/view_relay.py --to {ip}:554"
```

승인된 동안에만 노트북이 `rtsp://<Pi 의 유선 주소>:8554/stream1` 로 볼 수 있습니다. `{ip}` 는 Pi 의 이웃 표에서
그 카메라의 MAC 으로 찾은 지금 주소로 바뀝니다. 카메라 계정은 `docs/EXPERIMENT.md` 의 4.3 을 보세요.

## 9. 서비스가 안 뜰 때

서비스 파일에는 역할마다 할 수 있는 일을 좁히는 굳히기 설정이 들어 있습니다. Raspberry Pi OS 에서 어떤 줄이
맞지 않아 서비스가 안 뜨면, 먼저 기록을 봅니다.

```bash
systemctl status companion-audit
journalctl -u companion-audit -n 50 --no-pager
```

| 증상 | 볼 것 |
| --- | --- |
| `status=226/NAMESPACE` 같은 시작 실패 | `ProtectSystem=strict`, `ReadWritePaths`, `PrivateTmp` 줄 |
| 감사가 `conntrack` 을 못 읽음 (`Operation not permitted`) | 감사의 `AmbientCapabilities=CAP_NET_ADMIN`. `sysctl net.netfilter.nf_conntrack_acct` 가 1 인지도 |
| 허브가 판사 칩 포트를 못 엶 | 포트 이름(`judge.port`, 보통 `/dev/ttyACM0`), 허브의 `SupplementaryGroups=dialout` |
| 다른 기기에서 화면이 안 보임 | 일부러 막아 둔 것입니다. `deploy/kiosk/README.md` 의 `host: 0.0.0.0` 설명 |
| 행정이 Home Assistant 나 클라우드에 못 닿음 | 토큰과 키(`exec.env`), `home_assistant.base_url`, 유선 인터넷 |

어떤 줄을 잠깐 풀어야 한다면 원본 파일을 고치지 말고 덮어쓰기 파일을 씁니다.

```bash
sudo systemctl edit companion-audit       # 열린 편집기에 예:  [Service]  다음 줄에  ProtectSystem=full
sudo systemctl restart companion-audit
```

푼 줄과 그 까닭(오류 메시지)을 기록해 두세요. 그 줄이 지키던 분리가 그만큼 약해집니다. 되돌릴 때는
`sudo systemctl revert companion-audit` 입니다.

## 10. 비교 실험 때만 쓰는 것

- 감사자 대역: `sudo bash /opt/companion/deploy/audit_experiment.sh on --standin number=blind` 처럼 켜고,
  끝나면 반드시 `sudo bash /opt/companion/deploy/audit_experiment.sh off`. 걸려 있는 동안은 `check_install.sh` 가 "PROBLEM" 줄로 알립니다.
  재부팅하면 저절로 사라집니다. 자세한 것은 `docs/EXPERIMENT.md` 10장.
- 보호 방식(`protection`)을 `none` 이나 `single_ai` 로 바꾸는 것도 실험 때만입니다. 끝나면 `separation` 으로 되돌립니다
  (`docs/EXPERIMENT.md` 16장의 되돌릴 것 목록).

## 11. 업데이트와 되돌리기

- 새 코드: 새 폴더를 Pi 에 복사하고 그 폴더의 `deploy/setup_pi.sh` 를 다시 돌린 뒤 `sudo systemctl restart companion.target`.
- 되돌리기: 예전 폴더를 지우지 말고 두었다가, 그 폴더의 `deploy/setup_pi.sh` 를 다시 돌리면 예전 코드로 돌아갑니다.
  설정과 키, 기록은 그대로 남습니다. 새 코드가 설정에 새 항목을 요구하면 `check` 가 알려 줍니다.
