# CompAnIon 완성품 3D 모델 (컨셉), AMOLED판

원본 모델(`build/3d/`)을 복사해서 홀로그램 화면만 5인치 LCD에서 **Waveshare 5.5인치 HDMI AMOLED**로 바꾼 버전입니다. 원본은 그대로 있으니 되돌리려면 `build/3d/`를 쓰면 됩니다.

## 원본과 달라진 점

- 화면: 외곽 140.4 x 74.76 mm(모서리 r4), 표시 영역 121.76 x 68.70 mm, AMOLED+PCB 두께 4.8 mm (Waveshare 치수 도면 기준). 뒷면 파란 PCB, 표준 HDMI 단자, 전원 마이크로 USB, 오디오 잭, 터치 마이크로 USB를 실제 위치에 넣음. 단자 쪽 긴 변을 앞쪽(-y)에 둬서 HDMI 플러그 자리를 확보
- 상판 화면 창: 110 x 66 mm → 124 x 70.4 mm
- 얼굴 이미지: 800 x 480(5:3) → 854 x 480(16:9, 실제 1920 x 1080 비율)
- 재질 이름: Screen_5inch → Screen_AMOLED_5.5inch (cm_states.py도 같이 고침)
- 후드, 반투명 판, 본체 크기는 그대로. 화면 반사 높이는 원본과 거의 같아서 후드 창은 고치지 않음
- 렌더 9장 전부 다시 뽑음(Cycles 64샘플 + 디노이즈). 화면이 안 보이는 각도(판사 박스, 뒷면, 위)는 원본과 거의 같음

Blender로 만든 "다 만들었을 때 이런 모습" 모델입니다. 외관 치수는 팀이 아직 정하지 않아서 제안값으로 만들었고, 안에 들어가는 부품은 구매 리스트의 실제 크기를 따랐습니다.

## 파일

| 파일 | 내용 |
| --- | --- |
| `CompAnIon_prototype.blend` | Blender 파일 (Blender 5.3에서 저장, 텍스처와 서체 포함) |
| `CompAnIon_prototype_blender5.1.blend` | 같은 모델을 Blender 5.1로 저장한 파일. Blender 5.1이나 5.2에서는 이 파일을 여세요 |
| `renders/01_hero.png` | 전체 모습 |
| `renders/02_hologram_front.png` | 눈높이에서 본 홀로그램 얼굴 |
| `renders/02b_hologram_calm_vs_blocked.png` | 얼굴 표정: 정상과 차단 |
| `renders/03_judge_box.png` | 판사 박스 근접 (봉인 창, 승인 버튼, 표시등) |
| `renders/04_rear_ports_cables.png` | 뒷면 포트와 케이블 연결 |
| `renders/05_top_dimensions.png` | 위에서 본 배치와 치수 |
| `renders/06_exploded_annotated.png` | 분해도 (부품 설명) |
| `renders/07_normal_vs_blocked.png` | 정상 상태와 차단 상태 비교 |
| `renders/raw/` | 글자 없는 원본 렌더 |
| `scripts/` | 모델을 다시 만드는 파이썬 스크립트 |

## 가정한 크기 (확정 아님)

- 받침판 600 x 320 x 10 mm, 검은 회색(#2D2D2D), 기기 이름과 역할 인쇄
- 본체(AI core) 170 x 140 x 148 mm: 바닥 상자 56 mm + 홀로그램 후드 92 mm. 후드 위 모서리는 반지름 12 mm로 둥글게 해서 로고의 "화면 얼굴"과 같은 모양
- 판사 박스 160 x 100 x 55 mm (버튼 포함 70 mm), 세로 모서리 6 mm 모따기
- 카메라 Tapo C200 85.4 x 86.8 x 117.7 mm (제조사 데이터시트)

## 들어간 부품 (실제 크기 기준)

- 본체: Raspberry Pi 5 + 액티브 쿨러, 5.5인치 HDMI AMOLED(외곽 140.4 x 74.76 mm, 표시 영역 121.76 x 68.70 mm)를 위로 눕혀 상판 창 아래에 양면 폼테이프(VHB)로 붙임, 45도 하프미러 아크릴, USB 스피커, 삼권 LED 3개(행정 초록, 감사 보라, 사법 흰색)
- 판사 박스: ESP32-S3 보드(70 x 28 mm) + ATECC608 보드를 만능기판에 꽂아 봉인 창 바로 아래에 둠, 바닥에 4채널 릴레이(77 x 54 mm, 기기 하나에 채널 하나, 1번 채널이 카메라 9V), 뚜껑에 60 mm 흰색 승인 버튼, 앞면 CAMERA POWER(흰색)와 BLOCKED(빨강) 표시등, 뒷면 PI LINK(USB-C), 9V IN, CAMERA OUT
- 케이블: 카메라 9V 어댑터 > 판사 박스(릴레이) > 카메라, 판사 박스 USB-C > Pi USB, Pi 전원 USB-C

## 홀로그램을 실제로 만들 때 주의

- 화면은 위를 보게 눕히고, 반투명 판은 아래 모서리를 뒤쪽에, 위 모서리를 관객 쪽으로 45도 기울입니다. 반대로 기울이면 반사가 관객에게 가지 않습니다.
- 화면에 띄우는 이미지는 위아래만 뒤집습니다(좌우는 그대로).
- 후드 안쪽에 빛을 먹는 검정 융지(flocking)를 붙이면 얼굴만 떠 보입니다.
- 위에서 내려다보면 화면이 직접 보입니다. 화면에 사생활 보호(루버) 필름을 붙이면 낮은 각도에서는 화면이 안 보이고 반사만 보입니다. 렌더에도 이 필름 효과를 넣었습니다.

## Blender에서 상태 바꾸기

1. `.blend` 파일을 엽니다. 맨 위 Scripting 탭으로 갑니다.
2. Text Editor에서 `cm_states.py`를 고릅니다(위쪽 텍스트 목록).
3. 맨 아래 두 줄을 고치고 Run Script(Alt+P)를 누릅니다.

```python
STATE = "blocked"   # "normal"(정상) 또는 "blocked"(차단)
EXPLODED = 0.0      # 0.0 조립 상태, 1.0 분해도
```

차단 상태에서는 앞면 CAMERA POWER 등이 꺼지고 빨간 BLOCKED 등과 승인 버튼 불이 켜지며, 홀로그램 얼굴의 두 눈이 납작한 막대로 바뀐 차단 얼굴이 됩니다. 분해도에서는 케이블이 렌더에서만 숨겨집니다.

카메라는 CAM_Hero, CAM_Front_Hologram, CAM_Judge_Closeup, CAM_Rear, CAM_Top_Ortho, CAM_Exploded, CAM_Front_Wide 7개입니다. 크기는 mm로 만들고 `COMPANION_ROOT`가 0.001배로 줄여 m 단위로 맞춥니다. 렌더는 Cycles, 색 관리는 Standard(AgX는 네온색이 파스텔처럼 바래서 뺐습니다)입니다.

## 다시 만들기

`scripts/` 순서: `make_textures.py`(화면 얼굴, 봉인 스티커 등) > `build_scene.py`(.blend 생성) > `render_views.py`(렌더) > `annotate.py`(설명 글자). 치수를 바꾸려면 `build_scene.py` 위쪽의 값을 고치면 됩니다. 스크립트는 Blender를 파이썬 모듈로 설치한 `bpy`(pip)로 화면 없이 돌렸습니다.
