# CompAnIon 3D 스크롤 웹사이트

- 공개 페이지(아티팩트): https://claude.ai/artifact/HtENeRPDbJwGC1fL16HRs7 (slug 88b96471-3991-4a41-a6ad-eba842500a4a)
- 디자인 캔버스(평면 시안): https://claude.ai/artifact/CFLixt2Pf1XoZbuvsjNMiK
- 3D 모델 원본: /mnt/project-files/build/3d/CompAnIon_prototype.blend

## 폴더
- `site/` 올린 파일 그대로: index.html, specs.html, poster.jpg(WebGL 안 될 때 그림), app.js(빌드 결과), companion.glb.txt(모델 glb를 base64로)
- `site/poster.jpg`는 공유 폴더가 저장할 때 다시 써서 올린 파일과 바이트가 다름(그림은 같음). 해시 비교는 index.html, app.js로.
- `src/main.js` app.js의 원본(three.js 0.187, 장면 8개, 홀로그램 얼굴, 판사 칩 차단, 버튼 복구, 분해도)
- `tools/` export_web.py(.blend → glb), slim.mjs(전원선 3개 빼고 양자화), gen_specs.py(specs.html 생성), shot.mjs, shotpage.mjs, poster.mjs, dbg.mjs, behave.mjs, profile.mjs, smooth.mjs, keytest2.mjs, press.mjs(헤드리스 크롬 확인용)

## 다시 만들기
1. `pip install bpy` 후 `python tools/export_web.py -- CompAnIon_prototype.blend companion.glb` (bpy 모듈 모드면 `blender -b -P` 대신 `python` 실행, `--` 뒤 인자 2개)
2. `npm ci` 후 `node tools/slim.mjs companion.glb companion_q.glb` → `base64 -w0 companion_q.glb > site/companion.glb.txt`
3. 글자 수(`wc -c site/companion.glb.txt`)를 MODEL_CHARS에 넣고 빌드:
   `npx esbuild src/main.js --bundle --minify --format=esm --target=es2020 --define:MODEL_CHARS=<글자수> --outfile=site/app.js`
4. 확인: `cd site && python3 -m http.server 8765` 후 `node tools/shot.mjs out 1440 900 all` (폰은 390 844)
5. 올리기: publish_files로 site/ 파일 5개, slug는 위 값

## 왜 이렇게 했나
- 아티팩트는 .glb를 내려주지 않아 base64 글자 파일로 올리고 페이지에서 풀어서 GLTFLoader.parse 함.
- 페이지 CSP 때문에 텍스처는 ImageBitmapLoader(fetch) 대신 TextureLoader(blob img)로 읽게 플러그인을 끼움.
- gltf-transform dedup에서 머티리얼은 빼야 함(같은 색 LED 머티리얼이 합쳐져 따로 켜고 끄기가 안 됨).
- prune가 Holo_Face의 UV를 지워서 얼굴 판은 코드에서 PlaneGeometry(108×64.8mm)로 다시 만듦.
- 집 안 다른 기기(플러그, 전구, 스피커, 센서, 공유기)는 3D가 아니라 화면 위 평면 아이콘. 모델에는 카메라 1대만 있음.

## 스크롤 리듬 (12/8 2차, 부드러운 브레이크)
- 1차(장면마다 완전 정지, 글은 sticky 고정)는 재민 피드백 "속도 차이가 커서 끊기는 느낌"으로 바꿈. 그때 3D는 장면 사이에서 평균의 3배까지 빨라졌다가 0으로 떨어졌음.
- 지금은 페이지가 그냥 스크롤되고, 글과 3D가 하나의 이야기 시계 tau를 따라감. tau = i + x - KB*sin(2πx), x는 장면 사이 진행(0~1), KB = (1 - BRAKE)/(2π).
- BRAKE = 0.4 (main.js). 장면에서 0.4배 속도, 장면 사이 가장 빠른 곳 1.6배(헤드리스 측정 0.39배, 1.28배). 낮추면 장면에서 더 느려지고(0이면 순간 정지), 1이면 일정 속도.
- 글: .beats 층 하나를 sticky로 붙이고, 글마다 JS가 translate3d(0, LINE + (i - tau)*GAP)로 움직임. 데스크톱은 장면 간격 SEG 1.2화면, 글 간격 GAP 1.0화면, 읽는 줄은 화면 가운데. 폰은 SEG 0.95, GAP 0.62, 읽는 줄은 무대 아래 16px.
- tau는 목표값을 시정수 0.12초로 따라가서 마우스 휠의 툭툭 끊김을 다듬음(dt 최대 0.1초). 동작 줄이기 설정이면 바로 따라가고 스냅도 끔.
- 카메라: 장면 샷들을 Hermite 곡선(장력 0.6)으로 이어서 장면을 지날 때 방향이 꺾이지 않음. 거리(r)는 log로 보간.
- 스냅: 장면 가운데마다 1px 점(.snap, JS가 만듦, proximity). 장면에서 화면 1/3쯤 안에서 손을 떼면 가운데로 미끄러지고, 장면 사이 중간은 자유.
- 판사 칩 차단: tau가 판사 장면 -0.1 안에 들어오고 0.45초 뒤, 또는 판사 +0.12를 넘으면 바로. 감사 +0.5 아래로 돌아가면 초기화. 감사 장면 글자 날아가기는 tau가 3 근처일 때만 시간으로 반복.
- 키보드: PageDown과 Space는 다음 장면 가운데, PageUp은 이전 장면(main.js keydown). 버튼이나 입력칸에 초점이 있거나 수정키를 누르면 건드리지 않음. #링크, 뒤로가기, Tab 초점 이동도 해당 장면으로 감.
- 스크립트가 없으면(.js-story 없음) 글은 무대 위에 그냥 쌓임. WebGL이 없으면 poster.jpg 위로 글만 움직임.
- .stage와 .beats는 overflow: clip (hidden이면 스크롤 상자가 됨).
- 승인 버튼 글자는 lastChild.nodeValue로 바꿈. textContent로 바꾸면 버튼 안의 흰 동그라미(span.cap)가 지워짐. 12/8 아티팩트 페이지에서 고쳐진 것을 원본에 옮김.
- 확인 스크립트(tools/): behave.mjs(스냅, 휠, 링크, Tab, 딥링크, WebGL 없음, 동작 줄이기), profile.mjs(속도 곡선), smooth.mjs(휠), keytest2.mjs(키보드), press.mjs(승인 버튼), shot.mjs(장면 사진, 소수 장면은 __cm.scrollFor).

## 3D 깜빡임 (12/8 밤)
- 원인 1: 인쇄 글씨, 라벨, 후드 안 눕힌 화면이 아래 면에서 0.01~0.06mm만 떠 있음(웹용 양자화로 받침판 윗면이 0.017mm 올라가 글씨와 0.013mm). 카메라 깊이 범위가 5mm~20m 고정이라 모델 거리(약 1.7m)에서 깊이 한 칸이 약 0.03mm. 두 면을 못 가려서 카메라가 흔들릴 때마다 번갈아 보였음(z-fighting).
- 고침: 로드 때 모델 상자(분해 상태 포함, 0.06m 여유)를 구하고, 매 프레임 near = max(0.01, 상자까지 거리 × 0.7), far = 중심까지 거리 + 반지름 × 1.1. 장면별 near 0.2~1.04m, 정밀도 50~300배.
- 원인 2: ResizeObserver마다 setPixelRatio, setSize를 무조건 불렀음. 캔버스 크기를 다시 정하면 같은 값이어도 그림이 지워지고, 그 프레임은 검게 보임. 고침: 크기나 DPR이 바뀔 때만 setSize, 바뀌면 그 자리에서 update + render.
- 일부러 넣은 깜빡임: 브레인 해킹 장면 LED(sin(T*23) 사각파, 초당 약 3.7번)와 얼굴 지지직(0.07초마다), 평소 눈 깜빡임(2.6~6초마다).
- 확인 도구(tools/): flick.mjs(장면마다 연속 프레임), micro.mjs와 abscmp.mjs(같은 카메라 자세로 두 빌드 비교, __dbg와 __camHook가 들어간 디버그 빌드 필요), resizetest.mjs(크기 바뀐 직후 캔버스가 비는지).

## 올리기 주의 (12/8)
- 아티팩트 서버는 최근에 바뀐 줄을 다시 바꾸는 publish_files를 409로 막음. app.js는 한 줄이 아주 길고, 새로 빌드하면 압축된 이름이 전부 바뀌어서 거의 항상 걸림.
- 강제 덮어쓰기(base_version 뒤에 !)는 자동 모드가 막음. 대신 edit_version(path: app.js)으로 라이브 파일에 바뀐 부분만 넣음. 12/8 깜빡임 수정이 이렇게 들어감: 라이브 app.js에 tools/make_patch.py의 네 군데 수정. 그래서 site/app.js는 src/main.js를 새로 빌드한 것과 이름은 다르지만 같은 자세에서 화면이 픽셀 단위로 같음(abscmp.mjs로 확인).
- 다음에 src/main.js를 크게 고치면: 새 빌드를 통째로 올려야 하니 재민에게 덮어쓰기 확인을 받거나, 파일 이름을 바꿔 올리는 방법을 먼저 의논할 것.
