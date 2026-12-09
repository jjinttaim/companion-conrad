# 검증 기록 파일 (2026-12-09)

`docs/VERIFICATION.md` 에 적은 결과의 원래 출력입니다. 전부 보드 없이 컨테이너 안에서 나온 것입니다.
프로그램의 출력을 영어로 바꾼 뒤(2026-12-09) 다시 돌린 기록이고, 다시 돌리지 않은 것은 표에 날짜를 적었습니다.

| 파일 | 무엇 | 돌린 날 |
| --- | --- | --- |
| `pytest_py313.log`, `pytest_py311.log` | 파이썬 자동 시험 전체 (3.13.18, 3.11.18) | 2026-12-09 |
| `screen_logic.log` | 화면 논리 시험 (`node --test tests/screen_logic.test.js`) | 2026-12-09 |
| `host_tests.log` | 판사 칩 규칙과 흉내 기기 계산 부분의 PC 단위 시험 (`make -C firmware/host all test`) | 2026-12-09 |
| `sync_core.log` | Arduino 스케치 폴더의 복사본이 원본과 같은지 (`firmware/tools/sync_core.py --check`) | 2026-12-09 |
| `arduino_judge_plain.log`, `arduino_judge_sign.log`, `arduino_fake.log` | Arduino 스케치 문법 검사 (Arduino-ESP32 3.3.13 헤더, `-fsyntax-only`). 판사 칩은 서명 끔과 켬 | 2026-12-08 (스케치가 그 뒤로 바뀌지 않음) |
| `idf_doc_check.log` | 문서의 `idf.py` 명령을 글자 그대로 실행 (ESP-IDF v5.5.6: 잠그지 않음, 키 없이 잠금, 키 만들고 잠금, 부트로더, release, 서명) | 2026-12-09 |
| `idf_sizes.txt` | 위 빌드들이 만든 펌웨어의 크기와 잠금 설정 (빌드 기록에서 뽑음) | 2026-12-09 |
| `container_install.log` | 설치 스크립트와 설치 확인, 실험 보조 스크립트를 버리는 컨테이너에서 돌린 전체 출력 | 2026-12-09 |
| `sim_all.log` | 모의 실행 한 벌 (`experiment all`). 결과는 `docs/simulation_out/` 이고 실험 수치가 아닙니다 | 2026-12-09 |

`container_install.log` 의 `ANTHROPIC_API_KEY=placeholder-not-a-key` 는 "설치를 다시 돌려도 비밀 파일을 덮어쓰지 않는지"를
보려고 넣은 가짜 값입니다. 진짜 키나 토큰은 어느 기록에도 없습니다.

`container_install.log` 에서 `##########` 로 시작하는 줄과 `---` 로 시작하는 줄은 프로그램이 낸 글이 아니라 시험을 돌린 쪽에서 단계마다 붙인 제목입니다.
그 기록에 남아 있는 한글은 설정 파일(`config.yaml`)의 주석뿐입니다.
