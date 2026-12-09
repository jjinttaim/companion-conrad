# CompAnIon 코드 (2026-12-09, 영어 출력판)

CompAnIon 은 집 안의 IoT 기기를 한 곳에서 관리하는 메인 브레인입니다. 핵심 주장은 **삼권분립 보안 구조**입니다.
집을 관리하는 행정 AI 가 해킹되거나 속아도, 감사와 사법(판사 칩)이 따로 있어서 카메라 영상이 밖으로 새지 않게 합니다.
"브레인이 뚫려도 집은 안 뚫린다."

이 폴더는 Claude 가 작성한 코드 전체입니다. 예전 판사 칩 펌웨어 v0.2(`build/judge-chip/`)는 고치지 않고 그대로 두었고,
이 폴더의 `firmware/` 가 그것을 이어받은 v0.3 입니다.

**글의 언어.** 프로그램이 내보내는 글은 모두 영어입니다. 화면, 캐릭터의 말, 명령줄과 도움말, 설치 스크립트, 실험 도구와 결과 보고서가 그렇습니다.
설명서(이 파일과 `docs/`, `deploy/`, `firmware/` 의 `.md`)와 코드 주석은 한국어입니다. 설명서가 프로그램의 출력을 인용하는 곳은 영어 출력 그대로 적었습니다.
화면과 캐릭터의 말만 설정(`screen.language`, `executive.language`)이나 `demo --lang ko` 로 한국어로 바꿀 수 있고, 그 밖의 출력에는 한국어판이 없습니다.
출력까지 모두 한국어인 이전 판은 `build/companion-code-2026-12-08/` 에 그대로 있습니다.

> **먼저 알아 둘 것.** 모든 확인은 보드 없이 컨테이너 안에서 했습니다. 판사 칩, 라즈베리파이, 카메라 실물로는 아직
> 아무것도 돌려 보지 못했습니다. 무엇을 어떻게 확인했고 무엇이 남았는지는 [`docs/VERIFICATION.md`](docs/VERIFICATION.md) 에 있습니다.

## 구조 한 장

```
  사람 ── 말 ──▶  행정 AI  (Pi, 클라우드 모델)
                    - Home Assistant 로 허용 목록의 조명과 플러그만 켜고 끔
                    - 카메라 원격 보기는 판사 칩에 "사람에게 물어 달라"(REQ)만
  IoT 기기의 통신 숫자 ──▶  감사  (Pi)
                    - 차례로 셋: 숫자 감사관, LLM 감사 A (Pi 안의 작은 모델), LLM 감사 B (다른 회사 클라우드)
                    - 글자는 받지 않음. 위험하면 판사 칩에 "끊어 달라"(CUT)
                         │
                         ▼
                 판사 칩  (잠근 ESP32-S3, 판사 박스)
                    - 전파를 직접 엿들어 기기별 송신량을 잼
                    - 릴레이로 저전압 기기(카메라, 흉내 기기)의 전원을 끊음
                    - 승인과 복구는 판사 박스의 버튼으로만
```

Pi 가 판사 칩에 보낼 수 있는 명령은 CUT(끊어 달라), REQ(사람에게 물어 달라), STATUS 셋뿐입니다. 승인하거나 다시 켜는
명령은 펌웨어에 아예 없습니다. 그래서 Pi 가 통째로 장악되어도 할 수 있는 최악은 "끊기"입니다.

| 권력 | 코드 | 할 수 있는 것 | 할 수 없는 것 |
| --- | --- | --- | --- |
| 행정 | `pi/companion/executive/` | 조명과 플러그 켜고 끄기, 카메라 보기 부탁(REQ), 설치 점검 | 카메라 직접 열기, 승인과 복구, 감사가 보는 숫자 보기 |
| 감사 | `pi/companion/audit/` | 통신 숫자로 판정, 위험하면 CUT, 애매하면 사람에게 물음(REQ) | 사람의 말이나 캐릭터의 대사 읽기 |
| 사법 | `firmware/`, `pi/companion/judiciary/` | 전파로 직접 재기, 릴레이 끊기, 버튼으로 승인과 복구 | Pi 의 말을 듣고 승인하기 |
| 허브 | `pi/companion/hub.py`, `bus.py` | 역할마다 낼 수 있는 메시지와 들을 수 있는 메시지를 지킴. 판사 칩 시리얼을 혼자 잡음 | 인터넷 쓰기 |
| 화면 | `pi/companion/screen/` | 홀로그램 얼굴과 삼권 상태 보여 주기, 화면에서 친 글 받기 | 판사 칩에 명령하기 |

라즈베리파이에서는 이 다섯이 프로세스 넷(허브, 행정, 감사, 화면)으로 나뉘어 각자 다른 리눅스 사용자로 돕니다.
행정이 감사의 모델이나 허브의 사건 기록을 고칠 수 없고, 서로의 키를 읽을 수 없습니다.

## 폴더

| 폴더 | 무엇 |
| --- | --- |
| `pi/` | 라즈베리파이 메인 브레인 (파이썬). `companion/` 본체, `tests/` 자동 시험, `tools/` 측정과 실험 도구, `config.example.yaml` |
| `firmware/` | 판사 칩 펌웨어 v0.3 (Arduino 스케치, ESP-IDF 잠금 빌드), 감염 흉내 기기 v2, PC 시험과 시뮬레이터. [`firmware/README.md`](firmware/README.md) |
| `deploy/` | 라즈베리파이 설치 스크립트, systemd, Home Assistant, Ollama, 키오스크. [`deploy/README.md`](deploy/README.md) |
| `docs/` | [`LOCKING.md`](docs/LOCKING.md) 판사 칩 잠그기, [`EXPERIMENT.md`](docs/EXPERIMENT.md) 비교 실험 안내, [`VERIFICATION.md`](docs/VERIFICATION.md) 검증 기록 |

## 보드 없이 돌려 보기 (노트북)

파이썬 3.11 이상이 필요합니다.

```bash
cd pi
python3 -m venv venv
venv/bin/pip install -r requirements.txt

# 1. 장면 넷 보기: 평소, 버튼으로 여는 원격 보기, 판사 칩 차단, 감사 차단 (브라우저에서 http://127.0.0.1:8080)
#    화면과 캐릭터의 말은 영어가 기본입니다. 한국어로 보려면 끝에 --lang ko 를 붙입니다.
venv/bin/python -m companion demo

# 2. 제품 구성 그대로, 판사 칩 자리에 대역을 두고 돌리기
cp config.example.yaml config.yaml
#    config.yaml 에서  judge.mode: fake,  home_assistant.enabled: false,  executive.provider: scripted
venv/bin/python -m companion run --config config.yaml
#    다른 터미널에서
venv/bin/python -m companion say --config config.yaml --wait 10 turn on the desk lamp

# 3. 비교 실험 모의 실행 한 벌 (결과 파일에 SIMULATION 이라고 찍힘)
venv/bin/python -m companion experiment all --out ../sim_out
```

예시 설정 그대로면 "the MAC is still the example value" 라는 "Problem:" 줄이 나오지만, 노트북에서 돌려 보는 데에는 상관없습니다.
`run` 은 운영체제 수준의 역할 분리 없이 한 프로세스로 도는 개발용이고, 바깥의 `say` 와 `monitor` 는 도구 역할로만 붙습니다.

판사 칩 펌웨어의 C 코드를 그대로 쓰는 시뮬레이터로 돌리려면 `make -C ../firmware/host` 로 빌드한 뒤 `judge.mode: sim` 을 씁니다.
진짜 판사 칩 대신 가짜 시리얼 포트를 세우는 `python -m companion virtual-judge` 도 있습니다.

자동 시험을 돌리는 방법은 [`docs/VERIFICATION.md`](docs/VERIFICATION.md) 2장에 있습니다.

## 실물로 옮길 때

1. 라즈베리파이 설치: [`deploy/README.md`](deploy/README.md)
2. 판사 칩: [`firmware/README.md`](firmware/README.md) 대로 학습 모드(차단 꺼짐)로 올려 측정부터. 잠그기는 비교 실험 뒤에 [`docs/LOCKING.md`](docs/LOCKING.md)
3. 비교 실험: [`docs/EXPERIMENT.md`](docs/EXPERIMENT.md)
4. 1주차에 권하는 확인 순서: [`docs/VERIFICATION.md`](docs/VERIFICATION.md) 12장

## 지켜야 할 안전 규칙

- 측정, 공격 흉내, 주소 훑기는 **팀이 소유한 기기와 팀의 실습 망에서만** 합니다.
- 릴레이로는 **저전압 직류(DC)만** 끊습니다. 220V 기기(전구, 플러그)는 측정과 알림만 하고, 220V 선은 절대 만지지 않습니다.
- eFuse 를 태우는 잠금은 **예비 보드에서 먼저** 합니다. 되돌릴 수 없습니다. release 잠금은 영구입니다.
- 서명 키(`firmware/judge_idf/keys/`)는 저장소, 메신저, 공유 드라이브에 올리지 않습니다. 잃으면 그 보드는 업데이트할 수 없습니다.
- 모의 실행의 숫자(SIMULATION)는 실험 수치가 아닙니다. 대회 자료에는 실제 실험 수치만 씁니다.
- 비교 실험 시나리오 100개에서 나온 숫자는 숫자 감사관 학습에 쓰지 않습니다 (`train` 이 막습니다).
- 진짜 모델을 부르는 실행은 비용이 듭니다. 실험 실행기는 몇 번쯤 부르는지 보여 주고 `yes` 를 입력받은 뒤에 시작합니다.
- API 키와 Home Assistant 토큰은 `/etc/companion/*.env` 에만 둡니다. 설정 파일과 저장소에는 넣지 않습니다.

## 팀이 정해야 할 것

코드에는 아래 항목마다 기본값을 넣어 두었습니다. 바꾸는 곳은 괄호 안에 적었습니다.

**보안 구조**

| 정할 것 | 기본값 | 생각할 점 |
| --- | --- | --- |
| 버튼 한 번의 범위 (`JUDGE_APPROVE_SCOPE`) | 지금 묻는 기기만 | 사람이 화면을 보지 않고 누르면, 숨긴 글이 먼저 요청한 다른 카메라를 승인하게 됩니다 (시나리오 C19, C20). 화면에 기기 이름을 크게 띄우고 박스에 기기별 LED 를 다는 것을 권합니다 |
| 채널이 바뀌었을 때 (`JUDGE_MOVE_POLICY`) | 따라가서 계속 잼, 자주 바뀌면 차단 | 바로 차단(`JC_MOVE_CUT`)이 더 안전하지만 공유기를 다시 켤 때도 끊깁니다 |
| 조용해진 기기 (`JUDGE_SILENCE_POLICY`) | 알리기만 | 못 찾으면 차단(`JC_SILENCE_CUT`)으로 바꿀 수 있습니다 |
| 저장된 상태가 없을 때 (`JUDGE_FAIL_CLOSED_ON_BLANK`) | 끔 | 잠근 데모 보드에서는 켜는 것을 권합니다 (모두 끊은 채로 시작해 버튼을 기다림) |
| 감사 3단을 합치는 규칙 | LLM 하나라도 "정상"이면 위험으로 올리지 않음 | 거짓 차단은 줄지만 감사자 하나를 속이는 공격(D 묶음)에 약합니다 |
| 잠금 단계와 연결 | development 잠금, USB 연결 | release 는 영구입니다. 선 3개(UART) 연결이 더 단단합니다 (`docs/LOCKING.md` 5장) |
| 220V 기기 | 알리기만, 끊지 않음 | 안전 규칙 때문입니다. 발표에서 그렇게 설명합니다 |

**모델과 비용**

| 정할 것 | 기본값 |
| --- | --- |
| 행정 AI 의 회사와 모델 (`executive.model`) | `claude-haiku-5-5` |
| 감사 B 의 회사와 모델 (`audit.llm.cloud_base_url`, `cloud_model`) | 비어 있음 (행정과 다른 회사여야 함) |
| 감사 A 모델 (`deploy/ollama/`) | `qwen3.5:0.8b`. Pi 5 에서 5초 안에 답하는지 재야 함 |
| 숫자 감사관 | numpy 로 만든 작은 신경망 (PyTorch 없이 Pi 에서 가볍게) |
| Home Assistant 연결 방식 | MCP 대신 REST 허용 목록. Home Assistant 토큰은 범위를 좁힐 수 없어서 코드에서 한 번 더 막습니다 |

**실험**

| 정할 것 | 지금 상태 |
| --- | --- |
| 판사 칩 기준값과 시나리오 송신량 | 재기 전의 가정입니다. 1주차에 재서 바꿉니다 |
| 영상 전송 시나리오의 카메라 자리 | 감염 흉내 기기가 대신합니다. 발표 자료와 결과에 그렇게 밝힙니다 (`docs/EXPERIMENT.md` 5장) |
| 단일 AI 조건 | 기기 6대에 시간당 약 360번 모델을 부릅니다. 키 위치도 정해야 합니다 |
| 시간이 모자랄 때 | 100개 대신 30개 부분 집합 예시가 있습니다 (`docs/EXPERIMENT.md` 15장) |
| 감사가 알게 된 목적지 | 지금은 학습 기간 뒤 처음 본 곳을 메모리에만 기억합니다. 계속 기억할지, 시간이 지나면 잊을지 |
| 화면 | 직시형 AMOLED 와 페퍼스 고스트 중 무엇으로 할지, 기본 보기(`screen.view`) |

## 다음 단계

실물이 오면 [`docs/VERIFICATION.md`](docs/VERIFICATION.md) 12장의 순서대로 확인하고, 오류가 나면 화면에 나온 메시지를 그대로 알려 주세요.
