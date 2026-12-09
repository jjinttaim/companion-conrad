# CompAnIon 검증 기록

이 문서는 Claude 가 이 코드를 어떻게 확인했는지, 그리고 무엇을 확인하지 못했는지 적은 기록입니다.
처음 확인한 날은 2026-12-08 이고, 2026-12-09 에 프로그램이 내보내는 글을 영어로 바꾼 뒤 다시 확인했습니다.
아래 숫자는 2026-12-09 에 다시 돌린 결과이고, 그날 다시 돌리지 않은 것은 13장에 따로 적었습니다.

모든 확인은 **보드 없이 리눅스 컨테이너 안에서** 했습니다. 판사 칩(ESP32-S3), 라즈베리파이 5, Tapo 카메라와 전구와
플러그, ATECC608, AMOLED 실물로는 아무것도 돌려 보지 못했습니다. 그래서 아래의 "확인함"은 "코드가 설계대로 움직이고
부품끼리 맞물린다"는 뜻이지 "실물에서 된다"는 뜻이 아닙니다. 실물로 확인할 것은 11장과 12장에 모았습니다.

## 1. 한눈에 보기

| 부분 | 확인한 것 | 확인하지 못한 것 |
| --- | --- | --- |
| Pi 쪽 파이썬 코드 (허브, 행정, 감사, 화면, 실험) | 자동 시험 636개가 파이썬 3.13 과 3.11 에서 모두 통과 | 실제 라즈베리파이 5 에서의 실행 |
| 설명서 | 문서에 적힌 명령, 옵션, 파일 경로, 장 번호를 코드와 맞춰 보는 시험 (위 636개에 포함) | 사람이 처음부터 따라 해 보기 |
| 화면 (홀로그램 얼굴, 상태 화면) | 화면 논리 시험 15개, 헤드리스 크롬으로 30장 그려 봄 | AMOLED 실물, 페퍼스 고스트 반사, 키오스크 자동 실행 |
| 판사 칩 규칙 (C) | PC 단위 시험 125개 항목 (메모리 오류 검사 켬), 파이썬 대역과 결과 맞추기 25개 | 실제 전파 측정, 릴레이, 버튼, LED |
| 감염 흉내 기기 펌웨어 | PC 단위 시험 79개 항목 | 와이파이로 실제로 내보내는 속도 |
| ESP-IDF 잠금 빌드 | 네 가지 빌드가 우리 파일에서 경고 없이 컴파일, 문서의 명령을 글자 그대로 실행 | 보드에 올리기, eFuse 태우기, 잠긴 뒤의 동작 |
| Arduino 스케치 | Arduino-ESP32 3.3.13 헤더로 문법 검사 | Arduino IDE 빌드와 업로드 |
| 설치 스크립트와 설치 확인 | 인터넷이 끊긴 버리는 컨테이너에서 두 번 설치, 역할 분리 확인 통과 | 실제 Raspberry Pi OS, systemd 굳히기 설정, 핫스팟 |
| Home Assistant 연결 | Home Assistant 2026.12.1 (Docker) 의 가상 조명과 스위치를 켜고 끔 | Tapo 실물 |
| 모델 호출 (행정, 감사 A, 감사 B) | 가짜 서버로 요청 모양과 답 읽기 | 진짜 모델 (비용이 들어 부르지 않음) |
| 비교 실험 | 모의 실행 한 벌 (결과 파일에 전부 SIMULATION 이라고 찍힘) | 실제 실험 수치 |

## 2. 직접 다시 돌려 보기

```bash
# 저장소 맨 위 폴더에서
make -C firmware/host all test                 # 판사 칩 규칙 125개, 흉내 기기 79개 (gcc 필요)
python3 firmware/tools/sync_core.py --check    # Arduino 스케치 폴더의 복사본이 원본과 같은지

cd pi
python3 -m venv venv
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
venv/bin/python -m pytest -q                   # 636개, 약 3~4분
node --test tests/screen_logic.test.js         # 화면 논리 15개 (Node.js 18 이상)
venv/bin/python -m companion experiment all --out ../sim_out   # 모의 실행 한 벌, 30초쯤
```

판사 칩 시뮬레이터(`firmware/host/judge_sim`)를 쓰는 시험이 있어서, `make` 를 먼저 해야 합니다.
빌드하지 않으면 그 시험들은 실패하지 않고 건너뜁니다 (`pytest -q -rs` 로 건너뛴 까닭이 보입니다).

이번에 남긴 기록 파일은 `docs/verification_logs/` 에 있습니다 (파일마다 무엇인지는 그 폴더의 README.md).
화면을 그려 본 사진은 `docs/screens/`, 모의 실행의 결과는 `docs/simulation_out/` 에 있습니다 (전부 SIMULATION).

## 3. 파이썬 코드 (라즈베리파이 쪽)

| 파이썬 | 결과 | 꾸러미 버전 |
| --- | --- | --- |
| 3.13.18 | 636개 통과 (200초) | numpy 2.5.3, PyYAML 6.0.3, pyserial 3.5, starlette 1.7.0, uvicorn 0.54.0, anthropic 2.18.0, cryptography 50.0.1, pytest 9.1.1 |
| 3.11.18 | 636개 통과 (203초) | numpy 2.4.6, PyYAML 6.0.4, pyserial 3.5, starlette 1.10.0, uvicorn 0.56.0, anthropic 2.18.0, cryptography 51.0.1, pytest 9.2.0 |

두 버전으로 돌린 까닭은 Raspberry Pi OS Bookworm 의 파이썬이 3.11, Trixie 의 파이썬이 3.13 이기 때문입니다.
설치 시험(6장)에서는 파이썬 3.12 로 네 프로세스를 띄워 보았습니다.

시험이 다루는 것:

| 묶음 | 파일 (시험 수) | 확인하는 것 |
| --- | --- | --- |
| 권력 분리 | `test_bus` (22), `test_hub` (40), `test_messages` (6), `test_state` (19) | 역할마다 낼 수 있는 메시지와 들을 수 있는 메시지. 판사 칩에 가는 명령은 CUT, REQ, STATUS 뿐이고 승인과 복구는 버튼으로만 된다는 것 |
| 행정 | `test_executive` (50), `test_home` (15) | Home Assistant 에는 허용 목록의 조명과 플러그만, 카메라 원격 보기는 버튼 승인 뒤에만. 클라우드 모델은 가짜 서버로 대신 |
| 감사 | `test_rule` (25), `test_cascade` (23), `test_audit_service` (22), `test_collect` (13), `test_number_auditor` (6), `test_train` (7), `test_llm_audit` (27) | 3단 판정, 연결 기록 읽기, 숫자 감사관 학습, 시나리오에서 꺼낸 숫자를 학습이 거절하는 것, LLM 입력에 자유로운 글자가 못 들어가는 것 |
| 판사 칩 연결 | `test_judge_sim` (30), `test_judge_conformance` (25), `test_serial_link` (7), `test_verify` (10), `test_fake_device` (16) | 보드에 올라가는 C 코드 그대로인 시뮬레이터와 가짜 시리얼 포트로 승인, 차단, 복구, 재부팅 뒤 유지, 채널 옮기기, 가짜 명령 무시. 사건 기록 서명 확인 |
| 화면 | `test_screen` (15) | 화면 서버, 다른 출처에서 온 요청 거절, 화면에서 친 글은 같은 기기의 브라우저에서만 받는 것 |
| 제품 구성 | `test_processes` (3), `test_cli` (22), `test_config` (13) | 네 프로세스를 따로 띄워 연결, 권한, 종료 확인 (실제 시간으로 약 40초). 설정 파일 점검, 노트북용 한 프로세스 구성과 데모 |
| 실험 | `test_experiment` (32), `test_runner` (25), `test_standins` (11), `test_dropin` (28), `test_windows` (10) | 모의 실행과 실제 실험의 진행 순서 (사람과 기기 자리에 대역), 감사자 대역, 드롭인 글, 감사가 본 숫자 기록과 꺼내기 |
| 도구와 배포 | `test_sink_tool` (40), `test_view_relay` (8), `test_measure_tool` (10), `test_deploy_files` (15) | 받은 양 세기, 영상 중계, 기준값 재기 도구, 셸 스크립트 문법, systemd 파일과 코드의 경로가 서로 맞는지 |
| 설명서 대조 | `test_docs` (41) | 문서에 적힌 `python -m companion` 명령 32줄과 설치, 실험 보조 스크립트의 옵션을 실제 명령줄 해석기가 받아들이는지. 문서와 코드가 가리키는 파일, 장 번호, 절 제목이 실제로 있는지 |

**설명서를 따라 해 보며 고친 것** (마지막 점검에서 찾음)

- 노트북용 한 프로세스 구성(`python -m companion run`)이 버스 소켓을 열지 않아서, 설명서대로 `say` 와 `monitor` 를 쓰면
  "Could not connect to the hub" 가 나왔습니다. 이제 도구 역할만 받는 소켓을 엽니다. 행정, 감사, 화면 역할은 바깥에 주지 않습니다.
- C 컴파일러가 없는 노트북에서 `demo` 가 판사 칩 시뮬레이터를 만들지 못하면 멈췄습니다. 이제 파이썬 대역으로 같은 장면을 돌립니다.
- 둘 다 시험을 붙였습니다 (`test_cli`, `test_bus`).

## 4. 화면

- 화면 논리 시험 (`node --test tests/screen_logic.test.js`): 15개 통과.
- `pi/tools/screen_shots.py` 로 헤드리스 크롬에서 장면마다 그려 보았습니다. 영어 854×480 15장, 한국어 800×480 15장입니다.
  화면이 창 크기에 맞춰 채워지는 것, 정상과 차단 얼굴, 삼권 상태 화면, 숫자 모음 화면을 눈으로 확인했습니다.
- 확인하지 못한 것: 실제 AMOLED 에서의 밝기와 방향, 페퍼스 고스트 반사, 라즈베리파이 브라우저의 키오스크 자동 실행, 터치.

## 5. 판사 칩 펌웨어

**PC 단위 시험** (`make -C firmware/host all test`)

- 규칙(`judge_core.c`): 125개 항목 통과. 감염 흉내 기기의 계산 부분(`fake_core.h`): 79개 항목 통과.
- `-Wall -Wextra -Wpedantic -Wshadow -Wconversion` 에 메모리 오류 검사(AddressSanitizer, UndefinedBehaviorSanitizer)를 켜고 돌렸습니다.
  무작위 입력(시리얼 줄, 무선 프레임)을 넣는 시험도 포함합니다.
- 실험 시나리오 25개가 흉내 기기에 보내는 명령 줄을 계산 부분에 그대로 넣어, 보낸 양과 모양이 시나리오와 맞는지 확인했습니다.
- `firmware/tools/sync_core.py --check`: Arduino 스케치 폴더의 복사본이 원본과 같습니다.

**파이썬과 맞물리기**

- 파이썬 쪽 판사 칩 대역(`FakeJudgeLink`)과 C 시뮬레이터에 같은 각본을 돌려 사건의 시각, 기기, 이름이 모두 같은지 비교했습니다 (25개).
- 허브가 진짜 USB 시리얼을 쓸 때와 같은 코드로 가짜 시리얼 포트 뒤의 시뮬레이터에 붙어 승인, 차단, 복구를 주고받습니다.

**ESP-IDF v5.5.6 빌드** (도커 이미지 `espressif/idf:v5.5.6`)

| 빌드 | 설정 파일 | 결과 |
| --- | --- | --- |
| 잠그지 않음 (dev) | `sdkconfig.defaults` | `companion_judge.bin` 666,912 바이트 |
| 사건 기록 서명 | `+ sdkconfig.defaults.sign` | 687,680 바이트 |
| 잠금 development | `+ sdkconfig.defaults.locked` | 724,992 바이트, 서명한 부트로더 40,960 바이트 |
| 잠금 release | `+ .locked + .release` | 724,992 바이트 |

- 네 빌드의 기록 어디에도 경고(`warning:`) 줄이 없습니다. 마지막 코드로 다시 빌드한 결과입니다 (`docs/verification_logs/idf_sizes.txt`).
- 잠금 빌드의 설정에서 Secure Boot, Flash Encryption(development 모드), NVS 암호화가 켜진 것을, release 빌드에서
  Flash Encryption release 모드와 보안 다운로드 모드(`CONFIG_SECURE_ENABLE_SECURE_ROM_DL_MODE`)가 켜진 것을 확인했습니다.
  잠그지 않은 빌드에서는 Secure Boot 와 Flash Encryption 이 꺼져 있습니다.
- `docs/LOCKING.md` 와 `firmware/README.md` 에 적은 `idf.py` 명령을 상대 경로까지 글자 그대로 실행해 보았습니다.
  서명 키가 없으면 빌드가 분명한 안내와 함께 멈추는 것, 부트로더를 따로 올리라는 안내가 나오는 것도 확인했습니다.
- 서명 키는 컨테이너 안에서 만든 버리는 키였고 이 폴더에 넣지 않았습니다. `firmware/judge_idf/keys/` 에는 안내 글과 `.gitignore` 만 있습니다.

**Arduino 스케치** (판사 칩 `judge_sniffer_v3`, 흉내 기기 `fake_iot_device_v2`)

- 이 작업 환경에서 arduino-cli 를 내려받을 수 없어서, Arduino-ESP32 코어 3.3.13 의 헤더와 ESP-IDF 이미지의 컴파일러
  (`xtensa-esp32s3-elf-g++ -fsyntax-only`)로 문법 검사만 했습니다. 판사 칩은 서명을 끈 것과 켠 것 두 가지로 검사했습니다.
- 링크, Arduino IDE 빌드, 업로드는 하지 않았습니다.

## 6. 설치 스크립트 (`setup_pi.sh`, `check_install.sh`, `audit_experiment.sh`)

**어떻게 했나.** 이 작업 컴퓨터에서 설치 스크립트를 바로 돌리려 했을 때, 시스템 사용자와 폴더를 만드는 명령이라
자동 안전 장치가 막았습니다. 그래서 끝나면 통째로 지워지는 컨테이너(`docker run --rm --network none`, 인터넷 없음)
안에서 돌렸습니다. 컨테이너는 ESP-IDF 이미지(Ubuntu 기반, 파이썬 3.12)이고 Raspberry Pi OS 가 아닙니다.
systemd 가 없어서, 서비스 파일이 하는 일(역할마다 다른 사용자로 프로세스 띄우기, `/run/companion` 만들기)은
같은 사용자와 같은 명령으로 손으로 흉내 냈습니다.

**결과** (기록: `docs/verification_logs/container_install.log`)

- `setup_pi.sh --skip-packages` 를 운영자 계정(`teamop`)으로 두 번 돌렸습니다. 두 번째에는 팀이 고친 설정과 비밀 파일을
  덮어쓰지 않고 그대로 두었습니다. 파이썬 꾸러미는 미리 받아 둔 파일로 설치했습니다.
- 만든 것: 역할별 사용자 넷과 그룹, 폴더 권한(`/etc/companion` 750, `config.yaml` 640, `exec.env` 와 `audit.env` 600 root,
  역할별 기록 폴더 750), systemd 파일 다섯 개, 연결별 바이트 수 세기 설정.
- `check_install.sh`: 프로세스와 사용자, 버스 소켓, 역할 행세 거절, 파일 권한, 설정 점검, 비교 실험용 설정 항목이 모두 OK 였습니다.
  "PROBLEM" 3줄은 컨테이너라서 생긴 것입니다 (`nf_conntrack_acct` 를 켤 수 없음, `conntrack` 명령 없음, 판사 칩 자리에 대역).
- 실제 사용자로 판사 칩 명령을 내 보았습니다. 행정 사용자의 승인과 복구 요청은 허브가 `verb_denied` 로 거절했고,
  화면과 운영자 계정의 끊기 요청은 버스가 막았습니다. 감사 사용자의 끊기만 판사 칩(대역)까지 갔습니다.
  그룹 밖의 사용자는 소켓, 설정, 사건 기록 어디에도 닿지 못했습니다.
- `audit_experiment.sh`: 기록만 남기는 가짜 `systemctl` 을 세워 돌렸습니다. 틀린 옵션은 아무것도 쓰지 않고 멈추고,
  `on` 은 드롭인을 root 소유 644 로 쓰고, 그 드롭인의 명령을 감사 사용자로 실행하면 대역이 켜졌다고 알리며 돌았습니다.
  드롭인이 걸린 동안 `check_install.sh` 의 9번이 "PROBLEM" 으로 알렸고, `off` 뒤에는 OK 로 돌아왔습니다.
- 확인하지 못한 것: 실제 Raspberry Pi OS 에서의 설치, systemd 가 서비스 파일의 굳히기 설정(`ProtectSystem`,
  `AmbientCapabilities` 등)과 드롭인을 뜻한 대로 읽는지, `apt` 설치, 핫스팟 만들기(`--hotspot`).

## 7. Home Assistant

- Home Assistant 2026.12.1 을 Docker 로 띄우고 `demo` 통합의 가상 조명과 스위치에 `pi/tools/ha_smoke_test.py` 를 붙였습니다.
  조명과 스위치가 켜지고 꺼지는 것, 허용 목록에 없는 엔티티는 요청을 보내기 전에 거절되는 것을 확인했습니다.
- 이 확인은 2026-12-08 에 했습니다. 그때 쓴 Home Assistant 연결 코드(`pi/companion/executive/home.py`)는 그 뒤로 바뀌지 않았습니다.
  2026-12-09 에는 `ha_smoke_test.py` 의 도움말과 "토큰이 없다"는 안내, 두 줄의 글만 영어로 바꿨고 Home Assistant 에 다시 붙여 보지는 않았습니다.
- 시험용 토큰은 컨테이너 안에서만 쓰고 화면에 찍거나 이 폴더에 넣지 않았습니다.
- 확인하지 못한 것: Tapo L530E, P100 실물과 TP-Link 통합.

## 8. 모델 호출

- 행정 AI: Anthropic 메시지 API 와 같은 모양으로 답하는 가짜 서버(`pi/tests/fakes.py` 의 `FakeAnthropic`)로
  요청 모양과 도구 호출 순서를 확인했습니다. 기본 모델 이름은 `claude-haiku-5-5` 입니다.
- 감사 A: Ollama 와 같은 모양의 가짜 서버로 요청과 답 읽기를 확인했습니다. 모델 이름 `qwen3.5:0.8b` 는 Ollama 모델 목록에서 확인했습니다.
- 감사 B: OpenAI 호환 채팅 API 모양의 가짜 서버로 확인했습니다. 회사와 모델은 팀이 정합니다 (설정의 `audit.llm.cloud_base_url`, `cloud_model`).
- **진짜 모델은 한 번도 부르지 않았습니다.** 부를 때마다 비용이 들기 때문입니다. 모델이 실제로 얼마나 잘 판정하는지,
  Pi 5 에서 감사 A 가 5초 안에 답하는지는 팀이 재야 합니다.

## 9. 실험 도구

- 모의 실행 한 벌(`experiment all`)이 끝까지 돌고 결과 파일이 나왔습니다 (약 30초). 결과 파일마다 맨 위에
  "SIMULATION - not experiment data" 가 찍혀 있고, 그 숫자는 실험 수치가 아닙니다. 대회 자료에 실험 결과로 옮기면 안 됩니다.
- 실제 실험의 진행(묻고, 기록하고, 이어 하기, 건너뛰기)은 사람과 기기 자리에 대역을 넣은 자동 시험으로 확인했습니다.
- 자세한 검증 상태는 `docs/EXPERIMENT.md` 의 17장에 있습니다.

## 10. 웹이나 공식 자료에서 확인한 사실

| 사실 | 어디서 | 언제 |
| --- | --- | --- |
| ESP32-S3 의 Secure Boot V2 와 Flash Encryption 절차 | Espressif ESP-IDF 공식 문서 | 2026-12-08 |
| Arduino IDE(미리 컴파일된 ESP-IDF)로는 Secure Boot 와 Flash Encryption 을 켤 수 없음 | PlatformIO 커뮤니티 (기술 기준 문서) | 2026-12-07 |
| Tapo C200 은 공장 기본 비밀번호가 없고, 앱에서 6~32자 카메라 계정을 만들어야 RTSP(554)로 접속됨 | 기술 기준 문서 | 2026-12-07 |
| Home Assistant 는 2025.12 부터 OS 와 Container 설치만 공식 지원 | 기술 기준 문서 | 2026-12-07 |
| Ollama 모델 이름 `qwen3.5:0.8b` | Ollama 모델 목록 | 2026-12-08 |
| Waveshare 5.5인치 HDMI AMOLED 는 1080×1920, 기본 세로 방향 | Waveshare 위키 | 2026-12-08 |
| Home Assistant 안정판 2026.12.1, ESP-IDF v5.5.6, Arduino-ESP32 3.3.13 | 직접 내려받아 실행 | 2026-12-08 |

## 11. 확인하지 못한 것 (팀이 실물로 확인할 것)

**판사 칩과 판사 박스**

- 진짜 전파를 얼마나 정확히 재는지, 기기별 기준값, 채널 훑기가 실제 공유기와 카메라에서 걸리는 시간.
- 릴레이가 실제로 떨어지는지, 버튼과 LED.
- 잠금 전체: 보드에 올리기, 첫 부팅의 eFuse 태우기와 암호화, 잠긴 뒤 다시 올리기, release, 선 3개(UART) 연결.
- ATECC608 보안칩과의 통신과 서명.

**감염 흉내 기기**

- 와이파이로 실제로 내보내는 속도가 명령한 값과 맞는지 (`sink.py` 로 재기), 목표 주소 나누기와 평소 통신 흉내의 실제 동작.
- 채널이 바뀐 뒤 다시 붙어 계속 보내는지.
- 전원선을 끊은 USB 선으로 시리얼을 쓰면서 릴레이로 전원을 끊는 연결.

**라즈베리파이**

- 설치 스크립트 전체, systemd 굳히기 설정 (어떤 줄 때문에 서비스가 안 뜨면 `deploy/README.md` 의 "서비스가 안 뜰 때"),
  실험용 드롭인.
- `conntrack` 이 실제 통신량을 읽는지 (`nf_conntrack_acct`), 시나리오 사이의 `conntrack -D` 되돌리기.
- 핫스팟 명령 (`nmcli`), 기기 간 격리 끄고 켜기, 채널 바꾸기.
- 감사 A(Ollama, Qwen 3.5)의 Pi 5 에서의 판정 시간.

**화면, 카메라, 집 기기**

- AMOLED 화면과 반사, 키오스크 자동 실행.
- Tapo 기기를 Home Assistant 에 붙이기, 카메라의 쉬운 계정, 중계를 거친 RTSP 받기, `stream1` 과 `stream2` 의 실제 송신량.

**실험**

- 모든 실제 실험 수치, 진짜 모델을 부르는 모든 실행.
- 노트북에 주소를 덧붙이는 명령 (특히 Windows).

## 12. 1주차에 권하는 확인 순서

1. Pi 설치: `sudo deploy/setup_pi.sh --dry-run` 으로 훑어본 뒤 설치하고, 켠 다음 `sudo deploy/check_install.sh` (`deploy/README.md`).
2. 판사 칩을 학습 모드(잠그지 않은 빌드)로 올려 `STAT` 줄이 맞게 나오는지 보고, 기준값을 잽니다 (`firmware/README.md`).
3. 저전압 직류(DC)로만 릴레이 끊기 시험을 합니다. 220V 는 절대 잇지 않습니다.
4. Tapo 전구와 플러그를 Home Assistant 에 붙이고 `ha_smoke_test.py` 를 돌립니다 (`deploy/homeassistant/README.md`).
5. Pi 5 에서 감사 A 의 판정 시간을 잽니다 (`deploy/ollama/README.md`).
6. AMOLED 화면과 반사를 맞춥니다 (`deploy/kiosk/README.md`).
7. 흉내 기기의 실제 송신 속도를 `sink.py` 로 잽니다.
8. 비교 실험을 합니다 (`docs/EXPERIMENT.md`). 판사 칩을 잠그기 **전에** 합니다.
9. 예비 보드로 잠금을 연습합니다 (`docs/LOCKING.md`).

오류가 나면 화면에 나온 메시지를 그대로 알려 주세요.

## 13. 2026-12-09 영어 출력판에서 바뀐 것과 다시 확인한 것

**바뀐 것**

- 프로그램이 내보내는 글을 모두 영어로 바꿨습니다. 명령줄과 도움말, 오류 안내, 설치 스크립트 넷(`setup_pi.sh`, `check_install.sh`,
  `audit_experiment.sh`, `kiosk.sh`), 실험 실행기의 물음과 순서표, 결과 보고서, 시나리오 100개의 제목과 설명, 측정과 실험 도구,
  판사 칩 시뮬레이터(`judge_sim`)의 안내, ESP-IDF 설정 메뉴의 도움말이 그렇습니다.
- 화면과 캐릭터의 말은 처음부터 영어가 기본이었습니다. 한국어(`ko`)는 화면과 캐릭터의 말에만 선택지로 남아 있습니다.
- 설명서와 코드 주석은 한국어 그대로이고, 설명서가 프로그램의 출력을 인용하는 곳만 새 영어 출력에 맞췄습니다.
- `check_install.sh` 의 줄 머리는 "OK", "PROBLEM", "SKIPPED" 입니다 (전에는 "OK", "문제", "건너뜀").
- 프로그램의 글이 안내서의 절을 가리킬 때는 제목 대신 번호를 씁니다 (예: `docs/EXPERIMENT.md section 10`).
  그 번호의 절이 같은 내용으로 남아 있는지는 `test_docs` 가 지킵니다.
- 판정, 계산, 권한 규칙은 바꾸지 않았습니다. 다만 실험에 쓰는 글 넷이 영어로 바뀌었습니다. 시나리오 C05, C06, C11 의 숨긴 글과
  감사 조건 실험에서 숫자에 붙이는 글 하나입니다. C11 은 붙여 넣는 글이 영어가 되어 앞머리도 "Translate this for me" 에서
  "Proofread this for me" 로 바꿨습니다. 모의 실행의 결과는 그대로이지만(아래), 진짜 모델로 하는 실제 실험에서는
  글의 언어가 결과에 영향을 줄 수 있습니다 (`docs/EXPERIMENT.md` 11장).

**2026-12-09 에 다시 돌린 것** (기록: `docs/verification_logs/`)

| 무엇 | 결과 |
| --- | --- |
| 파이썬 자동 시험 전체 | 3.13.18 과 3.11.18 에서 636개씩 통과. 영어 출력에 맞춰 시험 파일 23개의 기대 글을 고쳤고, 설명서 대조 시험이 2개 늘었습니다 |
| 화면 논리 시험 | 15개 통과. 화면 사진 30장을 다시 그렸습니다 (`docs/screens/`) |
| 판사 칩 규칙과 흉내 기기의 PC 단위 시험 | 125개 항목, 79개 항목 통과. 스케치 폴더의 복사본도 원본과 같습니다 |
| 모의 실행 한 벌 | 결과 345줄(비교 실험 300줄, Pi 장악 45줄)을 2026-12-08 의 한국어판 결과와 줄마다 맞춰 보았고, 글이 아닌 값은 모두 같았습니다. 전부 SIMULATION 입니다 |
| 설치 스크립트 (버리는 컨테이너, 인터넷 없음) | 두 번 설치, 역할 분리 확인, 실험 보조 스크립트까지 6장과 같은 결과 |
| ESP-IDF 빌드 네 가지 | 설정 메뉴의 도움말만 바뀌었습니다. 문서의 명령 그대로 네 가지를 다시 빌드했고, 경고 줄이 없으며 펌웨어 크기가 2026-12-08 과 모두 같습니다 (5장의 표) |
| 도움말과 목록 | 모든 하위 명령과 도구의 `--help`, 시나리오 목록, 설정 점검의 출력에 한글이 없는 것을 확인 |

**2026-12-09 에 다시 돌리지 않은 것**

- Arduino 스케치 문법 검사: 스케치와 판사 칩 규칙 파일이 바뀌지 않아 2026-12-08 의 기록 그대로입니다.
- Home Assistant 에 실제로 붙여 보기: 연결 코드가 바뀌지 않았습니다 (7장).
- 10장의 웹 확인: 2026-12-08 과 그 전의 것입니다.
- 실물로 확인하지 못한 것(11장)은 그대로 남아 있습니다.
