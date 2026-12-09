# CompAnIon 판사 칩 펌웨어 v0.3

판사 칩(ESP32-S3)은 CompAnIon 의 사법 권력입니다. 와이파이에 접속하지 않고 공중의 신호만 엿들어서,
지키는 기기가 얼마나 내보내는지를 직접 잽니다. 승인 없이 많이 내보내면 릴레이로 그 기기의 전원을 끊습니다.
라즈베리파이(행정과 감사)가 통째로 장악돼도 이 칩은 혼자 판단합니다.

이 폴더의 코드는 Claude 가 작성했고 **실제 보드에서는 아직 한 번도 돌려 보지 못했습니다.**
무엇을 어떻게 확인했는지는 맨 아래 "검증 상태"와 `docs/VERIFICATION.md` 에 있습니다.

원본 v0.2 는 `build/judge-chip/` 에 그대로 있습니다. 이 폴더는 그 복사본을 고친 것이라, 언제든 v0.2 로 돌아갈 수 있습니다.

## 안전 규칙 (먼저 읽기)

- 릴레이로는 **저전압만** 끊습니다 (카메라의 5V USB, 9V 또는 12V 어댑터의 DC 쪽). 220V 는 절대 만지지 않습니다.
- `judge_config.h` 에는 **팀 소유 기기의 MAC 만** 넣습니다. 남의 기기 통신을 재는 데 쓰지 않습니다.
- 잠금(Secure Boot, Flash Encryption)은 되돌릴 수 없습니다. 반드시 예비 보드에서 먼저 합니다 (`docs/LOCKING.md`).

## 이 폴더에 있는 것

| 폴더 | 내용 |
| --- | --- |
| `judge_core/` | 판사의 규칙 전부 (`judge_core.c`). 보드, PC 시뮬레이터, ESP-IDF 빌드가 이 파일 하나를 같이 씁니다 |
| `judge_config/` | 팀이 고치는 값 전부 (`judge_config.h`): 채널, 기기 목록, 핀, 규칙 |
| `judge_sniffer_v3/` | Arduino IDE 용 스케치. 1주차 측정 시험은 이것으로 합니다 |
| `judge_idf/` | ESP-IDF 프로젝트. 잠금(Secure Boot, Flash Encryption)을 켤 수 있는 빌드입니다 |
| `host/` | PC 시뮬레이터(`judge_sim`)와 단위 시험(`test_core`, `test_fake`). 보드 없이 규칙을 확인합니다 |
| `fake_iot_device_v2/` | 데모와 실험용 "감염 흉내 기기" 스케치 (예비 ESP32 에 올림). 계산 부분은 `fake_core.h` |
| `tools/sync_core.py` | `judge_core/` 와 `judge_config/` 의 파일을 Arduino 스케치 폴더로 복사 |

Arduino IDE 는 스케치 폴더 안의 파일만 컴파일합니다. 그래서 `judge_sniffer_v3/` 안에는 `judge_core.*`,
`jc_sha256.*`, `judge_config.h` 의 **복사본**이 들어 있습니다. 원본(`judge_core/`, `judge_config/`)을 고친 뒤에는 꼭 한 번 돌리세요.

```bash
python3 firmware/tools/sync_core.py          # 복사
python3 firmware/tools/sync_core.py --check  # 복사본이 원본과 같은지만 확인
```

## 판사 칩이 하는 일

1. 목록에 있는 기기(MAC)가 공중으로 내보낸 데이터 프레임의 길이를 1초마다 더합니다.
2. **규칙 1.** 승인 없이 기준(B/s)을 정해 둔 초만큼 연속으로 넘으면 전원을 끊습니다 (`cut_unapproved_upload`).
3. **규칙 2.** 우리 기기가 남의 공유기와 통신하면 승인 중이어도 끊습니다 (`cut_left_network`).
4. **규칙 3.** 평소 신호를 내던 기기가 조용해지거나 공유기 신호가 사라지면 다른 채널을 훑어 찾습니다.
5. 끊긴 상태는 칩 안에 저장됩니다. 칩이 재부팅돼도 **버튼을 누르기 전에는 풀리지 않습니다.**
6. Pi 가 보낼 수 있는 줄은 `CUT <기기>`, `REQ <기기>`, `STATUS` 셋뿐입니다. 승인과 복구 명령은 없습니다. 버튼만 할 수 있습니다.

## v0.2 에서 달라진 점

- 규칙을 `judge_core.c` 한 파일로 옮겼습니다. 같은 파일이 보드, PC 시뮬레이터, ESP-IDF 빌드에서 돕니다.
- 설정을 `judge_config.h` 한 파일에 모았습니다. 기기를 이름으로 부릅니다 (`CUT living`). v0.2 처럼 번호(`CUT 0`)도 받습니다.
- 끊긴 상태가 재부팅 뒤에도 유지됩니다.
- 버튼이 **지금 묻고 있는 기기만** 승인합니다. v0.2 는 버튼 한 번에 모든 기기를 승인했습니다 (설정으로 되돌릴 수 있음).
- 승인 요청이 떠 있는 동안 다른 요청은 받지 않고, 한 기기의 요청 횟수를 제한합니다 (LED 를 계속 깜빡여 사람이 지쳐 누르게 하는 수법 대응).
- 채널 바꾸기 대응: 공유기 신호 감시, 채널 훑기, 따라가기 또는 차단 (아래 "채널 바꾸기 대응").
- 측정값이 늘었습니다: 묶음 전송(A-MPDU) 프레임 수, 40MHz 프레임 수, 남의 공유기로 간 프레임 수, 1초마다 `RADIO` 줄.
- 사건 기록에 서명을 붙일 수 있습니다 (선택).
- 릴레이가 없는 기기(220V 플러그, 전구)는 끊지 않고 알리기만 합니다 (`alert_...`).
- ESP-IDF 빌드가 생겼습니다. Arduino IDE 로는 Secure Boot 와 Flash Encryption 을 켤 수 없기 때문입니다.

## 보드 없이 먼저 해 보기

PC(리눅스, 맥, 윈도우의 WSL)에 `gcc` 와 `make` 만 있으면 됩니다.

```bash
make -C firmware/host all test      # 시뮬레이터 빌드 + 단위 시험 (판사 칩 125개, 감염 흉내 기기 79개 항목)
./firmware/host/judge_sim           # 예시 기기 넷으로 시작. 아래 줄을 한 줄씩 입력해 봅니다
```

`!` 로 시작하는 줄은 시뮬레이터 전용이고, 나머지는 Pi 가 보내는 시리얼 한 줄로 처리됩니다.

```
!t 3000                 3초 흘려보내기
!air living 220000      living 카메라가 초당 220,000 바이트를 내보내기 시작
!t 4000                 4초 뒤:  EVENT,7000,living,cut_unapproved_upload   (전원 차단)
REQ fakeplug            EVENT,8000,fakeplug,req_busy          (끊긴 기기가 있는 동안은 다른 요청을 받지 않음)
APPROVE living          EVENT,8500,-,ignored_command          (승인 명령은 없습니다)
!btn short              EVENT,9000,living,restored_by_button  (버튼만 복구할 수 있음)
!quit
```

시뮬레이터 전용 명령: `!t <ms>`, `!air <기기> <B/s> [채널] [bssid]`, `!ap <채널|off> [간격ms] [csa]`,
`!leak 0|1`, `!stuck 0|1`, `!btn short|long`, `!level 0|1`, `!raw <hex>`, `!reboot`, `!wipe`, `!quit`.
옵션(`--guard`, `--channel`, `--scope`, `--move`, `--silence`, `--dev 이름:종류:MAC:릴레이:기준:연속:침묵` 등)은 `host/judge_sim.c` 맨 위에 있습니다.

시뮬레이터가 말하는 버전에는 `-sim` 이 붙습니다 (`0.3.0-sim`). 화면과 기록에서 진짜 보드와 구분하기 위해서입니다.

## 설정 (`judge_config/judge_config.h`)

| 값 | 뜻 | 처음 값 |
| --- | --- | --- |
| `JUDGE_WIFI_CHANNEL` | IoT 전용 와이파이(Pi 핫스팟)의 채널. 핫스팟에 고정해 둔 숫자와 같아야 합니다 | 6 |
| `JUDGE_AP_WATCH`, `JUDGE_AP_BSSID` | 공유기 신호 감시. 1 로 바꾸고 Pi 의 wlan0 MAC 을 넣습니다 (`ip link show wlan0`) | 0 (끔) |
| `JUDGE_DEVICES` | 지키는 기기 목록 (최대 8개): 이름, 종류, MAC, 릴레이 칸, 기준(B/s), 연속 초, 침묵 초 | 예시 MAC |
| `JUDGE_RELAY_PINS` | 릴레이 칸 0~3 의 GPIO | 5, 6, 7, 15 |
| `JUDGE_RELAY_ACTIVE_LOW` | 릴레이 모듈이 LOW 에서 켜지면 1 | 1 |
| `JUDGE_BUTTON_PIN`, `JUDGE_BUTTON_LED_PIN` | 승인 버튼과 그 LED | 0 (BOOT 버튼), 2 |
| `JUDGE_ALERT_LED_PIN`, `JUDGE_DEVICE_LED_PINS` | 경고 LED, 기기별 LED (없으면 -1) | -1 |
| `JUDGE_GUARD_ENABLED` | 0 = 재고 기록만 (학습 모드), 1 = 실제로 끊음 | 0 |
| `JUDGE_APPROVE_SEC` | 버튼 승인이 유지되는 시간 | 300 |
| `JUDGE_REQUEST_TIMEOUT_SEC` | Pi 의 승인 요청을 기다리는 시간 | 30 |
| `JUDGE_APPROVE_SCOPE` | `JC_SCOPE_SCOPED` = 묻고 있는 기기만, `JC_SCOPE_ALL` = v0.2 처럼 전부 | SCOPED |
| `JUDGE_SILENCE_POLICY` | 조용해진 기기: `OFF`, `ALERT`(알리기만), `CUT`(못 찾으면 차단) | ALERT |
| `JUDGE_MOVE_POLICY` | 채널이 바뀌면: `FOLLOW`(따라가서 계속 잼), `CUT`(바로 차단) | FOLLOW |
| `JUDGE_HUNT_ENABLED` | 조용해지거나 공유기가 사라지면 다른 채널을 훑을지 | 1 |
| `JUDGE_FAIL_CLOSED_ON_BLANK` | 저장된 상태가 없으면 모두 끊은 채로 시작 (잠근 보드에 권장) | 0 |
| `JUDGE_SIGN_EVENTS` | 사건 기록 서명 (Arduino + ATECC608) | 0 |

기기 이름은 소문자, 숫자, 밑줄만 쓰고 15자 이하입니다. 숫자 한 글자짜리 이름은 쓸 수 없습니다 (번호로 부르는 것과 헷갈리므로).
Pi 의 `config.yaml` 에 적는 이름, 릴레이 칸, 기준값과 **같아야** 합니다. 손으로 두 번 적다 틀리지 않도록, Pi 설정에서 표를 뽑을 수 있습니다.

```bash
cd pi
python -m companion judge-table --config config.yaml     # 나온 줄을 judge_config.h 의 JUDGE_DEVICES 에 붙여 넣기
```

설정이 틀리면 칩은 시작하지 않고 `EVENT,0,-,config_error_<번호>` 를 되풀이해 알립니다.
-1 = 기기가 너무 많음(최대 8), -2 = 이름이 규칙에 안 맞음, -3 = 채널이 1~13 밖, -4 = 이름, MAC, 릴레이 칸이 겹침, -5 = 값이 틀림(기준이 0 등).

## Arduino IDE 로 올리기 (1주차)

1. Arduino IDE 2 를 설치하고, 보드 관리자에서 "esp32 by Espressif Systems" 를 설치합니다 (3.x 버전).
2. `python3 firmware/tools/sync_core.py` 를 한 번 돌립니다 (설정을 고쳤다면 반드시).
3. `firmware/judge_sniffer_v3/judge_sniffer_v3.ino` 를 엽니다.
4. 도구 메뉴: 보드 "ESP32S3 Dev Module", "USB CDC On Boot: Enabled", 포트는 보드가 잡힌 것.
5. 업로드한 뒤 시리얼 모니터를 115200 으로 엽니다. 이런 줄이 나오면 됩니다.

```
HELLO,1532,judge,0.3.0,6,off,2,1
EVENT,1532,-,boot_channel_6_guard_off
STAT,2532,living,5210,41,-48,normal,camera,0,0,0
RADIO,2532,6,0,off,0,1000
```

`STAT` 의 세 번째 숫자(여기서는 5210)가 그 기기의 1초 송신량입니다. 계속 0 이면 MAC 이나 채널이 틀린 것입니다 (아래 "문제 해결").

보드에 USB 포트가 둘이면: "USB" 라고 적힌 쪽에 꽂았을 때는 "USB CDC On Boot: Enabled", "UART" 라고 적힌 쪽이면 "Disabled" 입니다.
어느 쪽이든 줄이 안 나오면 이 설정을 반대로 바꿔 보세요.

## 선 연결

| 판사 칩 | 연결 |
| --- | --- |
| GPIO 5, 6, 7, 15 | 릴레이 모듈의 IN1~IN4 (릴레이 칸 0~3) |
| 5V, GND | 릴레이 모듈의 VCC, GND |
| GPIO 0 과 GND 사이 | 승인 버튼 (보드의 BOOT 버튼과 같은 핀이라, 버튼이 없어도 BOOT 버튼으로 시험할 수 있습니다) |
| GPIO 2 | 330Ω 저항을 거쳐 버튼 LED, 다른 쪽은 GND |

기기의 전원선(+)을 잘라 릴레이의 **COM 과 NO** 에 끼웁니다. NO 는 "평소 열림"이라, 판사 칩이 꺼지거나 선이 빠지면 기기도 꺼집니다.
즉 판사 칩을 끄는 것으로는 기기를 지킬 수 없게 만들 수 없습니다. 부팅할 때도 릴레이를 먼저 "꺼짐"으로 잡은 뒤, 저장된 상태를 읽고 나서 켭니다.

끊기 시험 순서 (`JUDGE_GUARD_ENABLED 1` 로 올린 뒤):

1. 카메라를 릴레이에 물리고 켭니다. 시리얼에 `STAT,...,living,...` 이 흐르는지 봅니다.
2. 팀 휴대폰의 Tapo 앱으로 실시간 영상을 엽니다. 승인이 없으므로 3초쯤 뒤 `EVENT,...,living,cut_unapproved_upload` 가 나오고 카메라가 꺼져야 합니다.
3. 버튼을 짧게 누릅니다. `restored_by_button`, `approved_by_button` 이 나오고 카메라가 켜집니다. 이제 5분 동안은 영상을 봐도 끊지 않습니다.
4. 버튼을 2초 넘게 누릅니다. `approval_revoked_by_button`. 다시 영상을 열면 끊깁니다.
5. 끊긴 상태에서 판사 칩의 USB 를 뺐다 꽂습니다. `cut_latched_at_boot` 가 나오고 카메라는 꺼진 채여야 합니다.

끊은 뒤 10초가 지났는데도 그 기기의 신호가 계속 보이면 `relay_fault_still_transmitting` 이 나옵니다. 릴레이가 실제로 떨어지지 않은 것입니다
(3.3V 신호로 5V 릴레이 모듈이 안 움직이는 경우가 흔합니다. `JUDGE_RELAY_ACTIVE_LOW` 값과 모듈의 점퍼를 확인하세요).

## 기준값 정하기

표의 50000 B/s 같은 숫자는 임시값입니다. 팀 카메라로 직접 재서 정해야 합니다. 판사 칩을 학습 모드(`JUDGE_GUARD_ENABLED 0`)로 두고,
Pi 나 노트북에 꽂은 뒤 측정 도구를 씁니다 (`pyserial` 이 필요합니다: `pip install pyserial`).

```bash
cd pi
# 1. 아무것도 안 하는 상태를 10분 이상 (밤낮이 다르면 둘 다)
python tools/measure_judge.py --port /dev/ttyACM0 --label idle --seconds 600 --out measure.csv
# 2. 정상적으로 영상을 보는 상태를 2분 이상
python tools/measure_judge.py --port /dev/ttyACM0 --label stream --seconds 120 --out measure.csv
# 3. 둘을 견주어 제안 보기
python tools/measure_judge.py --report measure.csv
```

포트 이름은 리눅스 `/dev/ttyACM0` 또는 `/dev/ttyUSB0`, 맥 `/dev/cu.usbmodem...`, 윈도우 `COM3` 같은 모양입니다.

도구는 기기마다 대기 때의 최댓값과 영상 볼 때의 아래쪽 값(5번째 백분위)을 보여 주고, 그 둘의 가운데(기하 평균)를 기준으로 제안합니다.
두 범위가 겹치면 숫자를 지어내지 않고 겹친다고 알려 줍니다. 그 경우는 이 규칙 하나로는 가를 수 없는 기기입니다.
침묵 초는 "대기 때 가장 길게 조용했던 시간 + 1"의 3배(최소 10초)로 제안합니다.

함께 알려 주는 경고:

- **한 번도 안 들린 기기**: MAC 이나 채널이 틀렸습니다.
- **40MHz 프레임이 있음**: 판사 칩은 20MHz 폭으로 듣습니다. 핫스팟을 20MHz 로 고정하세요 (`deploy/README.md`).
- **묶음 전송(A-MPDU)이 절반을 넘음**: 묶음 안의 프레임을 일부 놓칠 수 있어, 잰 값이 실제보다 작을 수 있습니다.
- **남의 공유기로 간 프레임**: 기기가 다른 와이파이에 붙어 있습니다.

정한 값은 `judge_config.h` 와 Pi 의 `config.yaml` 양쪽에 넣습니다 (`judge-table` 로 뽑으면 한 번에 맞습니다).

알아 둘 점: 판사 칩이 재는 것은 공중에 나간 와이파이 프레임의 길이입니다. 받는 쪽 프로그램이 센 바이트보다 조금 큽니다
(프레임 머리와 다시 보낸 것까지 세므로). 기준값은 반드시 판사 칩이 잰 숫자로 정하세요.

## 버튼과 LED

| 버튼 | 일어나는 일 |
| --- | --- |
| 짧게, 끊긴 기기가 있을 때 | 끊긴 기기들을 복구하고 승인 (`restored_by_button`, `approved_by_button`) |
| 짧게, 승인 요청이 떠 있을 때 | 그 기기 하나를 승인. 요청이 뜬 지 1초가 안 됐으면 무시 (`press_too_early`, 실수로 누르는 것 방지) |
| 짧게, 아무것도 없을 때 | 아무 일도 없음 (`button_no_target`) |
| 2초 넘게 | 떠 있는 요청을 취소하고 모든 승인을 거둠 (`approval_revoked_by_button`). 끊긴 기기는 그대로 끊긴 채 |

| LED | 꺼짐 | 켜짐 | 느리게 깜빡 (0.5초) | 빠르게 깜빡 (0.15초) |
| --- | --- | --- | --- | --- |
| 버튼 LED | 평소 | 승인된 기기가 있음 | 승인을 기다리는 중 | 끊긴 기기가 있음 |
| 기기별 LED | 평소 | 이 기기가 승인됨 | 이 기기의 승인을 묻는 중 | 이 기기가 끊김 |
| 경고 LED | 평소 | 공유기 신호가 사라짐, 최근에 채널이 바뀜, 조용해진 기기가 있음 | | |

기기별 LED 는 "지금 어느 기기를 묻는지"를 판사 칩이 직접 보여 주는 장치입니다. Pi 의 화면은 장악되면 거짓말을 할 수 있지만 이 LED 는 판사 칩만 켭니다.
핀이 남으면 달기를 권합니다.

## 시리얼 줄 (115200bps, 한 줄씩)

판사 칩이 보내는 줄:

| 줄 | 형식 |
| --- | --- |
| `HELLO` | `HELLO,<ms>,judge,<버전>,<채널>,<on 또는 off: 차단 켜짐>,<기기 수>,<부팅 횟수>` |
| `STAT` | `STAT,<ms>,<기기>,<B/s>,<프레임 수>,<신호 세기>,<상태>,<종류>,<묶음 전송 프레임>,<40MHz 프레임>,<남의 공유기 프레임>` (기기마다 1초에 한 줄) |
| `RADIO` | `RADIO,<ms>,<채널>,<공유기 비컨 수>,<off, ok, lost>,<채널 훑는 중 0 또는 1>,<이 1초 중 원래 채널을 들은 ms>` |
| `EVENT` | `EVENT,<ms>,<기기 또는 ->,<사건 이름>` |
| `SIG` | `SIG,<부팅 횟수>,<순번>,<서명 128자>` (서명을 켰을 때, EVENT 줄 바로 뒤) |
| `SIGERR` | `SIGERR,<부팅 횟수>,<순번>` (서명에 실패한 사건) |
| `PUBKEY` | `PUBKEY,<공개키 128자>` (서명을 켰을 때, 부팅할 때 한 번) |

상태는 `normal`, `approved`, `cut` 셋입니다.

판사 칩이 받는 줄 (Pi 가 보냄):

| 줄 | 뜻 |
| --- | --- |
| `CUT <기기>` | 그 기기를 끊어 달라. 학습 모드에서도 따릅니다. 릴레이가 없는 기기면 `cut_not_possible_no_relay` |
| `REQ <기기>` | 그 기기의 승인을 사람에게 물어 달라 (버튼 LED 가 깜빡임) |
| `STATUS` | 지금 상태를 한 번 더 알려 달라 (`HELLO`, 기기마다 `EVENT`, `RADIO`) |
| 그 밖의 모든 줄 | 무시하고 `ignored_command` (1초에 3번까지만 알림) |

사건 이름:

| 사건 | 뜻 |
| --- | --- |
| `boot_channel_<n>_guard_<on, off>` | 부팅함 |
| `cut_unapproved_upload` | 규칙 1 로 끊음 |
| `would_cut_learn_mode` | 학습 모드라 끊지는 않았지만, 끊었을 상황 |
| `alert_unapproved_upload` | 릴레이가 없는 기기가 기준을 넘음 (알리기만) |
| `cut_by_pi_request` | Pi 의 `CUT` 으로 끊음 |
| `cut_left_network`, `device_on_foreign_ap_ch_<n>` | 기기가 남의 공유기와 통신해서 끊음 |
| `cut_silent`, `cut_channel_moved`, `cut_channel_hopping` | 침묵 정책 또는 채널 정책으로 끊음 |
| `would_cut_<이유>`, `alert_<이유>` | 같은 상황인데 학습 모드이거나 릴레이가 없음 |
| `cut_latched_at_boot` | 끊긴 채로 재부팅됨 (계속 끊긴 상태) |
| `cut_no_saved_state` | 저장된 상태가 없어 끊은 채로 시작 (`JUDGE_FAIL_CLOSED_ON_BLANK 1`) |
| `approval_requested`, `approval_timeout`, `approval_cancelled` | 승인 요청이 뜸, 시간이 지남, 취소됨 |
| `req_busy`, `req_rate_limited` | 요청을 받지 않음 (다른 요청이나 끊긴 기기가 있음, 너무 자주 요청함) |
| `approved_by_button`, `restored_by_button` | 버튼으로 승인, 복구 |
| `approval_expired`, `approval_revoked_by_button` | 승인 시간이 끝남, 길게 눌러 거둠 |
| `press_too_early`, `button_no_target` | 버튼을 눌렀지만 아무 일도 하지 않음 |
| `device_silent`, `device_back`, `device_never_seen` | 기기가 조용해짐, 돌아옴, 한 번도 안 보임 |
| `ap_lost`, `ap_back`, `ap_never_seen` | 공유기 신호가 사라짐, 돌아옴, 한 번도 안 보임 |
| `hunt_start`, `hunt_stop_found`, `hunt_stop_not_found` | 다른 채널 훑기 시작, 찾음, 못 찾음 |
| `ap_moved_ch_<n>`, `following_ch_<n>` | 공유기가 다른 채널에 있음, 그 채널로 따라감 |
| `relay_fault_still_transmitting` | 끊었는데도 신호가 보임 (릴레이 고장) |
| `ignored_command` | 정해진 세 줄이 아닌 것을 받음 |
| `sign_chip_not_ready`, `config_error_<번호>` | 보안칩이 준비 안 됨, 설정 오류 |

## 채널 바꾸기 대응

판사 칩은 한 번에 한 채널만 들을 수 있습니다. Pi 가 IoT 핫스팟이므로, Pi 가 장악되면 핫스팟을 다른 채널로 옮겨 판사 칩의 귀를 막을 수 있습니다.
v0.3 은 이렇게 대응합니다.

1. **알아채기.** 기기가 침묵 초만큼 조용해지거나(`device_silent`), 공유기 신호가 3초 동안 안 보이면(`ap_lost`, 공유기 감시를 켰을 때) 이상으로 봅니다.
   공유기가 "곧 채널을 옮긴다"고 예고한 신호(CSA)도 읽습니다.
2. **찾기.** 다른 채널을 한 바퀴 훑습니다 (`hunt_start`). 채널 하나에 0.22초씩 머물고, 사이사이 원래 채널로 돌아와 0.78초씩 잽니다.
   그래서 훑는 동안에도 원래 채널을 놓지 않습니다. 세 바퀴를 돌아도 없으면 그만두고 60초 쉽니다.
3. **판단.** 정책에 따라 따라가거나 끊습니다.
   - `JC_MOVE_FOLLOW` (기본): 새 채널로 따라가서 계속 잽니다 (`following_ch_<n>`). 10분 안에 2번 넘게 옮기면 릴레이가 있는 기기를 모두 끊습니다 (`cut_channel_hopping`).
   - `JC_MOVE_CUT`: 채널이 바뀐 것을 알면 바로 끊고 버튼을 기다립니다 (`cut_channel_moved`).
   - 우리 기기가 남의 공유기에 붙은 것이 보이면 정책과 상관없이 그 기기를 끊습니다 (`cut_left_network`).
   - 어디서도 못 찾았을 때: `JC_SILENCE_CUT` 이면 끊고(`cut_silent`), `JC_SILENCE_ALERT` 이면 알리기만 합니다.

남는 한계 (숨기지 않고 적습니다):

- 판사 칩은 2.4GHz 만 듣습니다. 5GHz 도 되는 기기가 5GHz 로 옮겨 가면 찾지 못합니다. 그런 기기에는 `JC_SILENCE_CUT` 을 권합니다.
- 알아채는 데 침묵 초만큼 걸립니다. 그사이 나간 데이터는 막지 못합니다.
- 채널을 따라가는 동안(옮긴 직후 몇 초)은 측정에 빈틈이 생깁니다.
- MAC 을 바꾼 기기는 다른 기기로 보입니다. 원래 MAC 이 조용해진 것으로만 알아챕니다.
- 가장 확실한 대응은 IoT 공유기를 Pi 와 따로 두는 것입니다 (기술 기준 문서의 선택지). 이 코드는 Pi 핫스팟을 기준으로 했습니다.

모의 실행에서는 "Pi 장악 + 채널 옮기기"를 따라가기 정책으로 돌렸을 때 15개 중 5개를 놓쳤고, 차단 정책으로는 놓친 것이 없었습니다.
이 숫자는 PC 안에서 흉내 낸 것이라 **실험 결과가 아닙니다.** 어느 정책을 쓸지는 팀이 실제로 재 보고 정할 일입니다.

## 사건 기록 서명 (선택)

`EVENT` 줄마다 서명(`SIG` 줄)을 붙여서, 나중에 "이 기록은 판사 칩이 썼고 중간에 빠지거나 바뀐 줄이 없다"를 확인할 수 있게 합니다.
서명은 앞 줄의 값을 이어서 계산하므로, 한 줄만 지워도 그 뒤가 전부 맞지 않게 됩니다.

- **Arduino + ATECC608 보안칩.** `JUDGE_SIGN_EVENTS 1`, 라이브러리 "SparkFun ATECCX08a Arduino Library" 설치, 보안칩은 I2C(ESP32-S3 기본 핀 SDA 8, SCL 9)에 연결.
  보안칩은 미리 설정하고 잠가 둬야 합니다 (SparkFun 라이브러리의 Example1_Configuration). **보안칩 잠금도 되돌릴 수 없습니다.**
  준비가 안 돼 있으면 `sign_chip_not_ready` 가 나오고 서명 없이 계속 동작합니다.
- **ESP-IDF + 칩 안의 키.** 빌드할 때 설정 목록 끝에 `sdkconfig.defaults.sign` 을 덧붙입니다 (`docs/LOCKING.md` 3단계.
  menuconfig 의 "CompAnIon judge" 메뉴에서 켜도 같습니다). 키는 처음 켤 때 칩 안에서 만들어 저장합니다.
  Flash Encryption 을 켠 보드에서만 의미가 있습니다 (안 켜면 키를 읽어 갈 수 있음).

확인은 Pi 에서 합니다. 허브가 판사 칩의 줄을 `judge_lines.log` 에, 공개키를 `judge_pubkey.hex` 에 적어 둡니다.

```bash
cd pi
python -m companion verify-log --config config.yaml
```

주의: 공개키를 Pi 가 처음 받아 적는 방식이라, 그 순간에 Pi 가 이미 장악돼 있었다면 가짜 키를 적을 수 있습니다.
확실히 하려면 판사 칩을 노트북에 직접 꽂아 `PUBKEY` 줄을 받아 적어 두고, `--pubkey` 로 그 값을 주세요.

## ESP-IDF 빌드 (잠금용)

Secure Boot 와 Flash Encryption 은 Arduino IDE 로 켤 수 없어서 ESP-IDF 로 빌드합니다. ESP-IDF v5.5 를 설치한 뒤:

```bash
cd firmware/judge_idf
idf.py -B build/dev -D SDKCONFIG=build/dev/sdkconfig build      # 잠그지 않은 빌드
idf.py -B build/dev -D SDKCONFIG=build/dev/sdkconfig -p <포트> flash monitor
```

이 빌드는 잠그지 않습니다. Arduino 스케치와 같은 동작을 하는지 먼저 이것으로 확인하세요.
잠그는 빌드는 **반드시 `docs/LOCKING.md` 를 끝까지 읽은 뒤에** 합니다. 되돌릴 수 없습니다.

ESP-IDF 빌드는 보드의 두 USB 포트(UART, USB) 양쪽으로 똑같이 내보내고 양쪽에서 받습니다. Pi 를 어느 쪽에 꽂아도 됩니다.

## 감염 흉내 기기 v0.2 (`fake_iot_device_v2/`)

데모와 실험에서 "감염된 IoT 기기"의 통신량 모양을 흉내 내는 예비 ESP32 용 스케치입니다. 실제 공격 코드가 아닙니다.
의미 없는 바이트(0xA5)를 UDP 로, 스케치에 적어 둔 팀 노트북 주소로만 보냅니다. 적어 둔 주소가 하나라도 사설 주소가 아니면 아무것도 보내지 않습니다.
주소는 명령으로 바꿀 수 없고 스케치에 적어서 올려야만 바뀝니다.

1. 스케치 맨 위의 `WIFI_SSID`, `WIFI_PASS`, `SINK_IP` 를 고칩니다. `SINK_IP` 는 **윗단 공유기 쪽(Pi 의 유선 랜과 같은 망)에 있는 팀 노트북**의 주소입니다.
   IoT 와이파이에 같이 붙인 노트북은 기기 간 격리 때문에 닿지 않고, Pi 를 거쳐 나가야 감사가 "집 밖으로 나간 통신"으로 셉니다.
2. 그 노트북에서 받는 쪽 도구를 켭니다: `python pi/tools/sink.py` (파이썬만 있으면 됩니다. 받은 바이트를 세고 버립니다).
3. 스케치를 올리고 시리얼(115200)로 명령을 보냅니다. Arduino IDE 는 스케치 폴더의 `fake_core.h` 를 함께 컴파일합니다.

| 명령 | 뜻 | 기본값 |
| --- | --- | --- |
| `ATTACK [초] [B/s]` | 한꺼번에 많이 (판사 칩이 3초쯤 뒤 혼자 끊는 장면) | 30초, 210000 |
| `SLOW [초] [B/s]` | 판사 칩 기준 아래로 조금씩 (감사가 잡아내는 장면) | 300초, 3000 |
| `BURST <켜는 ms> <끄는 ms> [초] [B/s]` | 켰다 껐다 (연속 3초 규칙을 피하는 모양. 막기 어려운 경우를 그대로 기록하려는 것) | 60초, 210000 |
| `RAMP <시작 B/s> <끝 B/s> <늘리는 초> [전체 초]` | 조금씩 늘리기 | 전체 = 늘리는 초 |
| `TARGET USUAL` / `NEW` / `SPLIT` | 다음 전송이 갈 곳: 평소 서버 / 처음 보는 서버 / 처음 보는 서버들에 나눠서 | `USUAL` |
| `BASE <B/s>` | 평소에도 계속 보내는 양 (0 이면 끔) | 스케치의 `BASE_BPS_DEFAULT` |
| `STOP`, `STATUS` | 멈춤, 지금 상태 | |

버튼(BOOT): 짧게 = `ATTACK`, 1.5초 넘게 = `SLOW`. 끝나면 `EVENT,attack_end,...,sent_bytes=...` 로 보낸 양을 알려 줍니다.
받는 쪽(`sink.py`)이 센 값이 그보다 작으면, 그 차이가 판사 칩이 끊어서 도착하지 못한 양입니다.
숫자 자리에 글자가 섞이면(`ATTACK 15O`) 기본값으로 바꾸지 않고 `EVENT,bad_command,...` 로 알려 줍니다.

데모에서는 스마트 플러그 역할입니다. 판사 칩 설정에서 이름은 `fakeplug`, 기준은 5000 B/s (임시값)이고, 이 기기의 전원도 릴레이(칸 1)를 거치게 연결합니다.
시리얼 창을 쓰려고 노트북과 보통 USB 선으로 이으면 노트북이 USB 로 전원을 계속 넣어서, 판사 칩이 릴레이를 끊어도 기기가 꺼지지 않습니다.
명령을 보낼 때는 전원선(VBUS)을 끊은 USB 선이나 어댑터를 쓰고, 릴레이 쪽 전원만 뽑았을 때 기기가 꺼지는지 먼저 확인하세요 (`docs/EXPERIMENT.md` 5.1).

비교 실험에서는 **카메라 자리를 대신**합니다. 팀은 카메라를 실제로 감염시키지 않으므로, "카메라가 모르는 서버로 영상을 보낸다"는
시나리오(B 와 D 묶음 25개)의 통신은 이 기기가 같은 양과 모양으로 만듭니다. 그때 쓰는 것이 아래 셋입니다. 준비 순서는 `docs/EXPERIMENT.md` 에 있습니다.

- `BASE_BPS_DEFAULT` (또는 `BASE` 명령): 카메라가 평소 제조사 서버로 보내는 양을 흉내 냅니다. 평소 서버 주소(`SINK_IP`)로 나갑니다.
- `NEW_IPS`: "처음 보는 서버" 역할의 주소 (최대 3개, 같은 노트북에 주소를 더 붙여서 만듦). `TARGET NEW` 는 첫 주소로, `TARGET SPLIT` 은 채운 주소 모두에 나눠 보냅니다.
- 전원이 끊겼다 다시 들어오면 `TARGET` 은 `USUAL` 로, `BASE` 는 `BASE_BPS_DEFAULT` 로 돌아갑니다.

명령을 읽고 속도를 계산하는 부분(`fake_core.h`)은 보드 없이 시험합니다: `make -C firmware/host test` (`test_fake`, 79개 항목).
실험 실행기가 순서표에 적어 주는 명령 줄이 이 펌웨어에서 뜻한 대로 읽히는지도 시험으로 확인했습니다 (`pi/tests/test_fake_device.py`).

## 검증 상태

확인한 것 (보드 없이):

- 규칙(`judge_core.c`): PC 단위 시험 125개 항목 통과. 메모리 오류 검사(ASan, UBSan)를 켠 채로 돌렸습니다.
- 감염 흉내 기기의 계산 부분(`fake_core.h`): PC 단위 시험 79개 항목 통과 (같은 메모리 오류 검사). 실험 시나리오 25개의 명령 줄을 넣어 보낸 양이 시나리오와 맞는지도 확인했습니다.
- 시뮬레이터로 Pi 쪽 코드와 맞물려 돌렸습니다 (승인, 차단, 복구, 재부팅 뒤 유지, 채널 옮기기, 가짜 명령 무시).
- ESP-IDF v5.5.6 으로 네 가지 빌드(잠그지 않음, 서명, 잠금 development, 잠금 release)가 경고 없이 컴파일됩니다.
- Arduino 스케치 둘은 Arduino-ESP32 3.3.13 의 헤더로 문법 검사만 통과했습니다 (링크와 업로드는 하지 않음).

확인하지 못한 것:

- **실제 보드에서의 동작 전부.** 진짜 전파를 얼마나 정확히 재는지, 릴레이가 실제로 떨어지는지, 버튼과 LED.
- Arduino IDE 에서의 빌드와 업로드. ESP-IDF 빌드를 보드에 올리는 것.
- eFuse 를 태우는 잠금 과정 전체 (`docs/LOCKING.md` 는 공식 문서를 따라 썼지만 해 본 것이 아닙니다).
- ATECC608 보안칩과의 통신, 서명.
- 채널 훑기가 실제 공유기와 카메라에서 얼마나 걸리는지.
- 감염 흉내 기기가 와이파이로 실제로 내보내는 속도가 명령한 값과 얼마나 맞는지 (`sink.py` 로 재서 확인해야 합니다).

그래서 1주차 순서를 권합니다: 학습 모드로 올려 `STAT` 이 맞게 나오는지 본다, 기준값을 잰다, 끊기 시험을 한다, 그다음에 잠금을 연습한다.
이상한 점이 있으면 시리얼에 나온 줄을 그대로 알려 주세요.

## 문제 해결

| 증상 | 볼 것 |
| --- | --- |
| `STAT` 의 송신량이 계속 0, `device_never_seen` | MAC 이 틀렸거나(기기 앱과 `ip neigh` 로 확인), 채널이 다르거나(`JUDGE_WIFI_CHANNEL` 과 핫스팟 채널), 기기가 5GHz 에 붙어 있음 |
| 줄이 아예 안 나옴 | "USB CDC On Boot" 설정과 꽂은 포트, 115200 |
| `config_error_<번호>` 만 되풀이 | 위 "설정"의 번호표 |
| 영상을 봐도 안 끊음 | `JUDGE_GUARD_ENABLED` 가 0 (학습 모드). `would_cut_learn_mode` 가 나오면 규칙은 맞게 돈 것 |
| 대기 중인데 끊음 | 기준값이 낮음. "기준값 정하기"로 다시 재기 |
| `relay_fault_still_transmitting` | 릴레이가 실제로 떨어지지 않음. 배선과 `JUDGE_RELAY_ACTIVE_LOW` |
| 버튼을 눌러도 복구가 안 됨 | 버튼 핀과 GND 연결. 요청이 뜬 직후 1초 안에 누르면 무시됩니다 |
| Arduino 가 `judge_core.h` 를 못 찾음 | `python3 firmware/tools/sync_core.py` 를 돌리지 않음 |
| 설정을 고쳤는데 그대로임 | 원본(`judge_config/`)이 아니라 복사본을 고쳤거나, 고친 뒤 `sync_core.py` 를 안 돌림 |
