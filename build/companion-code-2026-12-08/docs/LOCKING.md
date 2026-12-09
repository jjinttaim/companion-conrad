# 판사 칩 잠그기 (Secure Boot 와 Flash Encryption)

판사 칩을 "잠근다"는 것은, 팀의 서명 키로 서명한 펌웨어만 그 칩에서 돌게 만들고 칩 안의 내용을 밖에서 읽을 수 없게 만드는 일입니다.
CompAnIon 의 핵심 주장인 "Pi 가 장악돼도 판사의 규칙은 못 바꾼다"가 여기에 달려 있습니다.

**잠금은 되돌릴 수 없습니다.** 칩 안의 eFuse(한 번 쓰면 못 지우는 저장 칸)를 태우기 때문입니다.

- 반드시 **예비 보드**에서 처음부터 끝까지 먼저 해 봅니다.
- 이 문서를 끝까지 읽은 뒤에 시작합니다.
- 이 문서는 Claude 가 Espressif 공식 문서를 따라 썼습니다. 빌드 명령은 ESP-IDF v5.5.6 으로 글자 그대로 돌려 확인했지만,
  **보드에 올려 eFuse 를 태우는 과정은 해 보지 못했습니다.** 화면에 나오는 글이 여기 적힌 것과 다르면 멈추고, 그 글을 그대로 알려 주세요.

공식 문서: [Secure Boot v2](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/security/secure-boot-v2.html),
[Flash Encryption](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/security/flash-encryption.html)

## 1. 무엇이 잠기나

| 기능 | 하는 일 | 막는 것 |
| --- | --- | --- |
| Secure Boot v2 | 부팅할 때마다 펌웨어의 서명을 확인합니다. 팀 키로 서명하지 않은 펌웨어는 돌지 않습니다 | 판사 칩에 다른 펌웨어를 올려 규칙을 바꾸는 것 |
| Flash Encryption | 칩의 저장 공간을 칩만 아는 키로 암호화합니다 | 저장 공간을 읽어 내용을 알아내거나 고쳐 쓰는 것 |
| NVS 암호화 | "어느 기기가 끊겼는지" 같은 저장값도 암호화합니다 | 저장값을 지어내 끊긴 상태를 풀어 주는 것 |

세 가지를 켜는 설정이 `firmware/judge_idf/sdkconfig.defaults.locked` 에 들어 있습니다.

## 2. 세 가지 빌드

| 빌드 | 덧붙이는 설정 | 잠금 | 그 뒤에 펌웨어를 다시 올릴 수 있나 |
| --- | --- | --- | --- |
| 잠그지 않음 (dev) | 없음 | 없음. eFuse 를 건드리지 않습니다 | 누구나 언제든 |
| 잠금 (development) | `sdkconfig.defaults.locked` | Secure Boot + Flash Encryption 개발 모드 | 팀 키로 서명한 것만, USB 로 |
| 최종 잠금 (release) | 위에 더해 `sdkconfig.defaults.release` | 위에 더해 USB 로 읽기 불가 | **아무도, 영원히 못 올림** |

release 가 "영원히"인 이유는 셋이 겹치기 때문입니다. 암호화 키는 칩 안에서 만들어져 팀도 모르고, release 모드에서는 USB 로 올린 것을
칩이 암호화해 주지 않으며(암호화 안 된 펌웨어는 부팅되지 않습니다), 이 펌웨어에는 무선 업데이트가 없습니다.
`judge_config.h` 에 적은 MAC, 채널, 기준값도 그 보드에 굳습니다. 카메라를 바꾸면 그 보드는 쓸 수 없게 됩니다.

### 권하는 순서

1. 예비 보드에 **잠금 (development)** 을 처음부터 끝까지 연습합니다.
2. 데모 보드도 **잠금 (development)** 으로 둡니다. 대회 전에 기준값이나 기기를 바꿀 일이 생겨도 팀 키로 다시 올릴 수 있습니다.
3. release 는 선택입니다. 한다면 값이 전부 정해진 뒤, **한 번도 잠근 적 없는 새 보드**에 합니다 (6단계).

development 와 release 의 차이를 발표에서 어떻게 말할지는 맨 아래 "남는 약점"을 보세요.

## 3. 준비

- ESP-IDF v5.5 설치 ([설치 안내](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/index.html)). 설치 뒤 터미널에서 `idf.py --version` 이 나오면 됩니다.
- `firmware/judge_config/judge_config.h` 를 실제 값으로 채웁니다: 채널, 기기의 MAC, 릴레이 칸, 잰 기준값.
- 잠글 보드에서는 `JUDGE_FAIL_CLOSED_ON_BLANK 1` 을 권합니다. 누가 저장 공간을 지워도 "모두 끊긴 채로 시작해 버튼을 기다리는" 쪽으로 넘어지게 합니다.
- 잠그기 전에 Arduino 스케치나 잠그지 않은 빌드로 측정, 차단, 버튼, 복구가 전부 되는 것을 확인해 둡니다. 잠근 뒤에 버그를 찾으면 고치기가 훨씬 번거롭습니다.

아래 명령은 모두 `firmware/judge_idf` 폴더에서 실행합니다. `<포트>` 는 보드가 잡힌 포트입니다 (리눅스 `/dev/ttyUSB0` 또는 `/dev/ttyACM0`, 맥 `/dev/cu.usb...`, 윈도우 `COM3`).
빌드마다 폴더(`build/dev`, `build/locked`, `build/release`)를 따로 쓰게 해 두었습니다. 설정이 섞여서 잠금 빌드를 실수로 올리는 일을 막기 위해서입니다.

## 4. 단계

### 1단계. 잠그지 않은 빌드로 동작 확인

```bash
idf.py -B build/dev -D SDKCONFIG=build/dev/sdkconfig build
idf.py -B build/dev -D SDKCONFIG=build/dev/sdkconfig -p <포트> flash monitor
```

`HELLO`, `STAT`, `RADIO` 줄이 나오고 `firmware/README.md` 의 끊기 시험이 통과하는지 봅니다. 모니터는 `Ctrl+]` 로 나옵니다.
이 단계는 eFuse 를 건드리지 않습니다. 몇 번을 해도 됩니다.

### 2단계. 서명 키 만들기 (한 번만)

```bash
espsecure.py generate_signing_key --version 2 --scheme rsa3072 keys/secure_boot_signing_key.pem
```

- 이 파일이 팀의 서명 키입니다. **USB 메모리 두 개에 복사해 서로 다른 곳에 둡니다.**
- 키를 잃으면 잠근 보드에 다시는 펌웨어를 올릴 수 없습니다.
- 키가 새면 누구나 판사 칩에 올릴 펌웨어를 만들 수 있습니다. 깃허브, 메신저, 공유 드라이브에 올리지 않습니다.
- **라즈베리파이에 두지 않습니다.** Pi 가 장악됐을 때 같이 넘어가면 잠금의 뜻이 없어집니다.
- 예비 보드와 데모 보드에 같은 키를 써도 됩니다.

키가 없는 채로 3단계를 하면 빌드가 "Secure Boot Signing Key ... does not exist" 라며 멈춥니다. 정상입니다.

### 3단계. 잠금 빌드 만들기

```bash
idf.py -B build/locked -D SDKCONFIG=build/locked/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.locked" build
```

빌드가 끝날 때 이런 글이 나옵니다. 부트로더는 자동으로 올라가지 않으니 직접 올리라는 뜻입니다.

```
Bootloader built. Secure boot enabled, so bootloader not flashed automatically.
	... esptool.py --chip esp32s3 --port=(PORT) --baud=(BAUD) --before=default_reset --after=no_reset --no-stub write_flash --flash_mode dio --flash_freq 80m --flash_size keep 0x0 .../build/locked/bootloader/bootloader.bin
```

사건 기록 서명(칩 안의 키 방식)도 쓰려면 목록 끝에 `;sdkconfig.defaults.sign` 을 덧붙입니다.

### 4단계. 올리기 (여기서부터 되돌릴 수 없습니다)

**예비 보드인지 다시 확인하세요.** 보드는 "UART" 라고 적힌 USB 포트로 연결합니다.

```bash
# (1) 부트로더: 3단계에서 화면에 나온 명령을 그대로 쓰되, 포트와 속도만 채웁니다
esptool.py --chip esp32s3 --port <포트> --baud 460800 --before default_reset --after no_reset --no-stub write_flash --flash_mode dio --flash_freq 80m --flash_size keep 0x0 build/locked/bootloader/bootloader.bin

# (2) 나머지 (파티션 표와 펌웨어)
idf.py -B build/locked -D SDKCONFIG=build/locked/sdkconfig -p <포트> flash

# (3) 첫 부팅 지켜보기
idf.py -B build/locked -D SDKCONFIG=build/locked/sdkconfig -p <포트> monitor
```

첫 부팅 때 칩이 스스로 키를 만들고, eFuse 를 태우고, 저장 공간 전체를 암호화합니다. **1분쯤 걸릴 수 있습니다. 이 동안 전원과 USB 를 절대 빼지 마세요.**
공식 문서에 따르면 이런 줄이 지나갑니다.

```
Checking flash encryption...
flash_encrypt: Generating new flash encryption key...
flash_encrypt: bootloader encrypted successfully
flash_encrypt: Flash encryption completed
Resetting with flash encryption enabled...
```

다시 켜진 뒤 판사 칩의 `HELLO` 줄이 나오면 끝입니다.

### 5단계. 잠긴 뒤 확인

1. `firmware/README.md` 의 끊기 시험을 다시 합니다 (측정, 차단, 버튼 복구, 재부팅 뒤 유지).
2. 펌웨어를 고쳐 다시 올려 봅니다. 잠근 보드에서는 명령이 다릅니다.

```bash
idf.py -B build/locked -D SDKCONFIG=build/locked/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.locked" build
idf.py -B build/locked -D SDKCONFIG=build/locked/sdkconfig -p <포트> encrypted-app-flash monitor
```

`flash` 가 아니라 `encrypted-app-flash` 입니다. 잠근 보드에 `flash` 로 올리면 암호화되지 않은 채 들어가 부팅하지 못합니다
(그때는 `encrypted-app-flash` 로 다시 올리면 됩니다). 부트로더는 다시 올리지 않습니다.

3. (선택, 예비 보드에서만) 잠금이 실제로 막는지 보여 주는 실험: 프로젝트를 다른 폴더에 복사해 **다른 키**를 새로 만들고, 같은 방법으로 빌드해
   `encrypted-app-flash` 로 올립니다. 팀 키가 아니므로 부팅하지 않아야 합니다. 확인한 뒤 원래 폴더에서 다시 올려 되살립니다.
   발표에서 "남이 만든 펌웨어는 돌지 않는다"의 증거가 됩니다. 이 실험도 Claude 가 해 본 것은 아닙니다.

### 6단계. 최종 잠금 release (선택)

위 2장의 표를 다시 읽으세요. 이 보드는 다시는 펌웨어를 바꿀 수 없게 됩니다.

- **한 번도 잠근 적 없는 새 보드**에 합니다. development 로 이미 잠근 보드에 release 빌드를 올려도 release 로 바뀌지 않습니다
  (첫 부팅 때만 eFuse 를 태우기 때문입니다. 바꾸는 방법은 따로 있지만 이 프로젝트에는 넣지 않았고 확인하지도 못했습니다).
- `judge_config.h` 의 값이 전부 최종인지 확인합니다. `JUDGE_GUARD_ENABLED 1`, `JUDGE_FAIL_CLOSED_ON_BLANK 1`.
- 같은 값으로 development 잠금을 한 예비 보드에서 모든 시험이 통과한 뒤에 합니다.

```bash
idf.py -B build/release -D SDKCONFIG=build/release/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.defaults.locked;sdkconfig.defaults.release" build
```

올리는 방법은 4단계와 같고, 폴더 이름만 `build/release` 입니다.

## 5. Pi 와 판사 칩을 잇는 방법 (잠금만큼 중요합니다)

USB 케이블로 이으면 Pi 는 판사 칩을 "다운로드 모드"(펌웨어를 올리는 상태)로 넣을 수 있습니다. USB 에는 그 신호선이 같이 들어 있기 때문입니다.
잠근 보드라도 다운로드 모드에서 할 수 있는 일이 남아 있습니다.

| Pi 가 장악됐을 때 할 수 있는 일 | development 잠금 | release 잠금 | 선 3개로만 연결 |
| --- | --- | --- | --- |
| 다른 펌웨어를 돌린다 | 못 함 (서명 확인) | 못 함 | 못 함 |
| 저장 공간을 지워 판사 칩을 못 쓰게 만든다 | 가능 | 가능 | 못 함 |
| 예전에 떠 둔 저장값을 되써서 "끊긴 상태"를 되돌린다 | **가능** | 못 함 (읽을 수 없어 뜰 수 없음) | 못 함 |

- 저장 공간이 지워지면 판사 칩은 꺼지거나 처음 상태로 돌아갑니다. 릴레이를 NO 로 연결했으므로 판사 칩이 죽으면 기기 전원도 꺼집니다.
  `JUDGE_FAIL_CLOSED_ON_BLANK 1` 이면 저장값만 지워진 경우에도 모두 끊긴 채로 시작합니다. 즉 "뚫리는" 쪽이 아니라 "멈추는" 쪽으로 넘어집니다.
- 표의 셋째 줄이 development 잠금의 실제 약점입니다. 암호화된 저장값을 통째로 떠 두었다가 그대로 되쓰는 것은 암호를 몰라도 되기 때문입니다.

**가장 단단한 방법은 USB 대신 선 3개(TX, RX, GND)로만 잇는 것입니다.** 그러면 Pi 는 글자를 주고받을 수만 있고, 판사 칩을 다운로드 모드로 넣을 방법이 없습니다.

- 판사 칩의 UART0: TX = GPIO 43, RX = GPIO 44 (ESP32-S3-DevKitC-1 기준. 보드의 핀 이름을 확인하세요).
- Pi 의 GPIO 14(TX) 를 판사 칩의 RX 에, GPIO 15(RX) 를 판사 칩의 TX 에, GND 끼리 연결합니다. 둘 다 3.3V 라 그대로 이어도 됩니다.
- Pi 에서 시리얼을 켜고(`sudo raspi-config` 의 Interface Options > Serial Port: 로그인 셸은 "아니오", 하드웨어는 "예"),
  `config.yaml` 의 `judge.port` 를 그 포트로 바꿉니다 (Pi 5 는 보통 `/dev/ttyAMA0`. `ls /dev/ttyAMA*` 로 확인).
- 이 연결은 ESP-IDF 빌드에서 씁니다 (UART 와 USB 양쪽으로 내보내는 빌드). Arduino 스케치는 USB 쪽으로만 내보냅니다.
- 판사 칩의 전원은 Pi 가 아닌 어댑터에서 따로 줍니다.

이 연결 방법도 실제로 해 보지는 못했습니다. USB 로 먼저 전부 확인한 뒤에 바꾸기를 권합니다.

## 6. 키 관리

- 서명 키(`keys/secure_boot_signing_key.pem`)는 2단계의 규칙대로 보관합니다. 이 폴더의 `.gitignore` 가 키 파일을 깃에 올리지 않게 막고 있지만, 폴더를 통째로 압축해 보낼 때는 직접 빼야 합니다.
- Flash Encryption 키는 칩 안에서 만들어지고 밖으로 나오지 않습니다. 보관할 것이 없습니다.
- 사건 기록 서명의 공개키(`PUBKEY` 줄)는 비밀이 아닙니다. 판사 칩을 노트북에 직접 꽂아 받아 적어 두세요 (`firmware/README.md` 의 "사건 기록 서명").

## 7. 문제가 생겼을 때

| 증상 | 뜻과 할 일 |
| --- | --- |
| 첫 부팅 중에 전원이 빠졌다 | 공식 문서: 암호화되지 않은 것으로 처음부터 다시 올리면 됩니다 (4단계의 (1)부터) |
| `invalid header: 0x...` 가 되풀이된다 | 잠근 보드에 암호화되지 않은 것을 올렸습니다. `encrypted-app-flash` 로 다시 올립니다 |
| `Factory app partition is not bootable` | 위와 같음 |
| 서명 오류로 부팅하지 않는다 (`secure boot verification failed` 등) | 다른 키로 서명한 펌웨어입니다. 팀 키로 빌드한 폴더(`build/locked`)에서 다시 올립니다 |
| `Flash encryption mode is DEVELOPMENT (not secure)` 라는 줄 | development 잠금에서는 정상입니다 |
| 잠근 뒤 "USB" 포트로는 올라가지 않는다 | "UART" 라고 적힌 포트를 씁니다. 잠그면 일부 USB 기능이 꺼집니다 |
| 키를 잃어버렸다 | 그 보드는 지금 펌웨어로 계속 쓸 수는 있지만 다시 올릴 수는 없습니다. 새 보드와 새 키로 다시 합니다 |

## 8. 남는 약점 (발표 때 숨기지 않기)

- development 잠금 + USB 연결에서는 위 5장의 "저장값 되쓰기"가 가능합니다. 막으려면 선 3개 연결이나 release 가 필요합니다.
- 어떤 잠금이든, Pi 가 판사 칩을 못 쓰게 만드는 것(서비스 거부)은 USB 연결에서는 막지 못합니다. 그때 기기는 꺼집니다.
- 잠금은 "칩 안의 규칙을 못 바꾼다"만 보장합니다. 채널을 옮겨 귀를 막는 것 같은 칩 밖의 공격은 `firmware/README.md` 의 "채널 바꾸기 대응"이 다룹니다.
- 서명 키를 가진 사람은 (development 에서는) 규칙을 바꿀 수 있습니다. 키 보관이 곧 보안입니다.
- 판사 박스를 여는 사람은 릴레이 선을 직접 이을 수 있습니다. 봉인 창은 그 흔적을 남기기 위한 것입니다.

## 9. 이 문서의 검증 상태

- 확인함: 1, 3, 6단계의 빌드 명령과 2단계의 키 만들기 명령을 ESP-IDF v5.5.6 에서 글자 그대로 실행했습니다.
  잠금 빌드에서 Secure Boot, Flash Encryption, NVS 암호화가 켜지고, 잠그지 않은 빌드에서는 꺼져 있는 것을 설정 파일로 확인했습니다.
  키가 없을 때 빌드가 멈추는 것, 부트로더를 따로 올리라는 안내가 나오는 것도 확인했습니다.
- 확인 못 함: 보드에 올리기, 첫 부팅의 eFuse 태우기와 암호화, 잠긴 뒤 다시 올리기, 5단계의 다른 키 실험, release, 선 3개 연결.
  이 부분은 공식 문서의 설명을 옮긴 것입니다.
