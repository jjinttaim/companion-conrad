<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/companion-lockup-dark.svg">
    <img src="assets/logo/companion-lockup-light.svg" alt="CompAnIon" width="340">
  </picture>
</p>

<p align="center">
  <b>One brain for every device in your home.</b><br>
  Hack the brain, and your home still holds.
</p>

<p align="center">
  <sub>CONRAD CHALLENGE 2026-27 &nbsp;&nbsp;|&nbsp;&nbsp; CYBER-TECHNOLOGY AND SECURITY &nbsp;&nbsp;|&nbsp;&nbsp; INNOVATION STAGE</sub>
</p>

<p align="center">
  <img src="assets/readme/hero.jpg" alt="CompAnIon 완성품 컨셉 렌더: 홀로그램 얼굴이 뜨는 AI 코어, 봉인 창과 승인 버튼이 있는 판사 박스, 지키는 카메라" width="760">
</p>

<br>

CompAnIon 은 집 안의 IoT 기기를 한 곳에서 관리하는 메인 브레인입니다. 핵심은 **삼권분립 보안 구조**예요.
행정 AI(메인 브레인)가 해킹되거나 속아도, 감사 AI와 잠긴 판사 칩이 따로 있어서 카메라 영상이 밖으로 새지 않게 합니다.
"브레인이 뚫려도 집은 안 뚫린다."

| 권⁠력 | 장치 | 하는 일 |
| --- | --- | --- |
| <img src="assets/logo/power-exec.svg" width="12" alt=""> **행⁠정** | 메인 브레인 AI (Raspberry Pi 5) | 조명과 플러그를 켜고 끔. 카메라는 직접 못 열고 사람에게 물어 달라고만 함 |
| <img src="assets/logo/power-audit.svg" width="12" alt=""> **감⁠사** | 숫자 감사관 + LLM 감사 2개 | 글자는 안 읽고 통신 숫자만 봄. 위험하면 판사 칩에 끊어 달라고 함 |
| <picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo/power-judge-dark.svg"><img src="assets/logo/power-judge-light.svg" width="12" alt=""></picture> **사⁠법** | 판사 칩 ESP32-S3 + 승인 버튼 | 전파를 직접 재서 카메라 전원을 끊음. 승인과 복구는 버튼으로만 |

이 리포는 지금까지 만든 결과물(코드, 3D 모델, 3D 프린트 파일, 웹사이트, 리포트, 계획 문서)을 한곳에 모은 것입니다.
2026-12-09(KST) 기준 스냅샷이고, **대회 제출 전이라 비공개(private)** 로 만들었습니다.

> 모든 코드는 보드 없이 컨테이너 안에서만 확인했습니다. 라즈베리파이, 판사 칩(ESP32-S3), 카메라, 화면 실물로는 아직 돌려 보지 않았어요.
> 무엇을 어떻게 확인했는지는 [`build/companion-code-2026-12-08/docs/VERIFICATION.md`](build/companion-code-2026-12-08/docs/VERIFICATION.md) 에 있습니다.

## 폴더 지도

| 폴더 | 내용 |
| --- | --- |
| [`build/companion-code-2026-12-08/`](build/companion-code-2026-12-08/) | **전체 코드.** Pi 메인 브레인(허브, 행정, 감사, 화면), 판사 칩 펌웨어 v0.3(공통 코어 C, Arduino판, ESP-IDF 잠금 빌드), 가짜 감염 IoT 기기, 라즈베리파이 설치 스크립트, 실험 도구, 검증 기록, 화면 캡처 |
| [`build/judge-chip/`](build/judge-chip/) | 옛 판사 칩 v0.2 (1주차 전파 측정 시험용 Arduino 코드). v0.3 의 출발점이라 원본 그대로 보관 |
| [`build/3d/`](build/3d/) | Blender 완성품 컨셉 모델 **원본(5인치 LCD)**, 설명 렌더 9장, 생성 스크립트 |
| [`build/3d-amoled/`](build/3d-amoled/) | 같은 모델의 **5.5인치 AMOLED판** (화면만 바꿈) |
| [`build/3d/print/`](build/3d/print/) | **3D 프린트 파일.** STL 14개, STEP 14개 + 조립 STEP 2개, 아크릴 레이저 컷 DXF 2개, CadQuery 생성 스크립트, 출력 안내서 |
| [`build/purchase/`](build/purchase/) | 부품 구매 리스트 엑셀 (LCD판, AMOLED판) |
| [`design-system/`](design-system/) | 디자인 시스템 화면 그림 (기기 홈 화면, 삼권 상태 화면) |
| [`website/3d-site/`](website/3d-site/) | 3D 스크롤 웹사이트. `site/` 는 올린 파일 그대로, `src/main.js` 가 원본, `tools/` 는 빌드·확인 도구 |
| [`reports/`](reports/) | 현황 리포트 PDF (2026-12-08, A4 11쪽)와 원본 HTML·이미지·폰트 |
| [`assets/`](assets/) | README 로고와 그림. 로고는 `assets/logo/make_logo.py` 로 다시 만들 수 있음 |
| [`docs/`](docs/) | 계획 문서 스냅샷 6개 (수정 계획, 기술 기준, 제작 계획, 일정 트래커, Brief 초안, 독창성 검증). [`docs/README.md`](docs/README.md) 참고 |

폴더 안의 README 들은 원래 작업 폴더 경로(`/mnt/project-files/build/...`)를 적어 둔 곳이 있는데, 이 리포에서는 맨 앞 `/mnt/project-files/` 만 빼고 같은 자리에 있습니다.

## 화면 두 가지: LCD 원본과 AMOLED판

화면을 5인치 LCD 에서 5.5인치 AMOLED 로 바꿀지 아직 정하지 않아서 둘 다 넣었습니다. 되돌리고 싶으면 원본 쪽 파일을 쓰면 됩니다.

| | LCD 원본 | AMOLED판 |
| --- | --- | --- |
| 3D 모델 | `build/3d/` | `build/3d-amoled/` |
| 프린트 상판 | `build/3d/print/STL/core_top_panel_LCD5.stl` | `build/3d/print/STL/core_top_panel_AMOLED55.stl` + `amoled_clip_x2.stl` |
| 조립 STEP | `_assembly_lcd.step` | `_assembly_amoled.step` |
| 구매 리스트 | `CompAnIon_구매리스트.xlsx` | `CompAnIon_구매리스트_AMOLED.xlsx` |

## 어디서부터 보면 되나

- **코드 돌려 보기**: [`build/companion-code-2026-12-08/README.md`](build/companion-code-2026-12-08/README.md). 보드 없이 돌리는 시험은
  `make -C firmware/host all test`, `cd pi && pytest -q`. 라즈베리파이 설치는 [`deploy/README.md`](build/companion-code-2026-12-08/deploy/README.md), 실험 방법은 [`docs/EXPERIMENT.md`](build/companion-code-2026-12-08/docs/EXPERIMENT.md).
- **3D 프린트**: [`build/3d/print/README.md`](build/3d/print/README.md). 서포트 없이 뽑히게 방향까지 잡아 둔 STL 이고, 한 세트 약 36시간, 600 g (0.2 mm 기준).
- **3D 모델 열기**: Blender 5.3 이면 `CompAnIon_prototype.blend`, 5.1~5.2 면 `CompAnIon_prototype_blender5.1.blend`. 정상/차단 상태 전환법은 각 폴더 README.
- **웹사이트 다시 빌드**: [`website/3d-site/README.md`](website/3d-site/README.md).

## 이 리포에 넣지 않은 것

- **대화에 올린 참고 자료 원본 4개** (이미지 3장, PDF 1개): 우리가 만든 결과물이 아니라서 뺐습니다.
- **캐시 파일**: `__pycache__/`, `*.pyc` 5개.
- **비밀값**: 원래 없습니다. 키·토큰 모양 문자열을 전부 검사했고, 있는 건 값이 빈 예시 파일(`*.env.example`)과 시험용 가짜 값뿐입니다. 진짜 키를 채운 `companion.env`, `exec.env`, `audit.env` 는 `.gitignore` 로 막아 두었어요.
- **온라인에만 있는 페이지** (파일이 아니라 링크로만 둠):
  - 3D 웹사이트 라이브 페이지: https://claude.ai/artifact/HtENeRPDbJwGC1fL16HRs7
  - 디자인 시스템: https://claude.ai/artifact/1tfMJ2geA3TjpLm2vmcteV
  - 웹사이트 디자인 캔버스(평면 시안): https://claude.ai/artifact/CFLixt2Pf1XoZbuvsjNMiK
  - `docs/` 의 문서 6개는 스냅샷이고, 계속 고쳐지는 원본은 [`docs/README.md`](docs/README.md) 의 링크입니다.

100 MB 를 넘는 파일은 없어서 Git LFS 는 쓰지 않았습니다. 가장 큰 파일은 조립 STEP 두 개(각 약 8 MB)입니다.

## 주의

- 진짜 API 키나 Home Assistant 토큰을 넣은 파일은 올리지 마세요.
- 공개(public)로 바꾸기 전에 팀과 먼저 정하세요. 웹사이트와 영상을 공개하기 전에 특허 임시출원을 정하자는 메모가 Brief 초안에 있습니다.
- 팀원은 GitHub 리포의 Settings → Collaborators 에서 초대할 수 있습니다.
