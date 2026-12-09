# Home Assistant 붙이기

CompAnIon 의 행정은 집 안 기기의 등록, 상태 보기, 켜고 끄기를 Home Assistant 에 맡깁니다.
행정 AI 가 Home Assistant 에서 할 수 있는 일은 **설정에 적어 둔 조명과 플러그를 켜고 끄는 것**뿐입니다.

## 1. 설치

```bash
curl -fsSL https://get.docker.com | sudo sh        # Docker 가 없을 때만
cd /opt/companion/deploy/homeassistant
sudo docker compose up -d
```

브라우저에서 `http://<Pi 주소>:8123` 을 열어 관리자 계정을 만듭니다.

## 2. 기기 등록

1. Tapo 전구(L530E)와 플러그(P100)를 Tapo 앱으로 **IoT 전용 와이파이**(Pi 핫스팟)에 붙입니다.
2. Home Assistant 의 설정 > 기기 및 서비스 > 통합 구성요소 추가 > "TP-Link Smart Home" 으로 등록합니다.
3. 엔티티 이름을 확인합니다 (예: `light.desk_lamp`, `switch.desk_plug`). 이름이 다르면 `config.yaml` 의
   `ha_entity` 와 `allow_entities` 를 실제 이름에 맞춥니다.

카메라는 Home Assistant 에 등록하지 않아도 됩니다. 등록하더라도 `allow_entities` 에는 넣을 수 없습니다
(넣으면 CompAnIon 이 시작하지 않습니다). 원격 보기는 판사 박스의 버튼 승인으로만 열립니다.

## 3. 행정 전용 사용자와 토큰

1. 설정 > 사람 > 사용자 추가로 **관리자가 아닌** 사용자를 하나 만듭니다 (예: `companion`).
2. 그 사용자로 로그인해서 프로필 > 보안 > 장기 액세스 토큰을 만듭니다.
3. 토큰을 `/etc/companion/exec.env` 의 `HA_TOKEN=` 뒤에 붙여 넣습니다.

알아 둘 한계: Home Assistant 의 토큰은 "이 엔티티만"처럼 범위를 좁힐 수 없습니다. 그 사용자가 할 수 있는
일은 전부 할 수 있습니다. 그래서 CompAnIon 쪽에서 한 번 더 막습니다. 행정의 코드가 Home Assistant 에 보내는
요청은 `allow_entities` 에 적힌 조명과 플러그의 켜기, 끄기, 상태 읽기뿐이고, 그 밖의 요청은 보내기 전에
거절합니다. 행정 프로세스가 통째로 장악되면 이 울타리도 넘어갈 수 있으니, 카메라처럼 민감한 기기는
이 토큰의 사용자가 볼 수 없게 두는 것이 안전합니다.

## 4. 확인

```bash
cd /opt/companion/pi
export HA_TOKEN=...          # 3번에서 만든 토큰
../venv/bin/python tools/ha_smoke_test.py --url http://127.0.0.1:8123 --light light.desk_lamp --switch switch.desk_plug
```

조명과 플러그가 켜졌다 꺼지고, 허용 목록에 없는 엔티티는 요청 전에 거절된다고 나오면 됩니다.
끝나면 조명과 플러그를 원래 상태로 돌려놓습니다.

검증 상태: 이 확인 도구와 행정 코드는 진짜 Home Assistant(2026.12.1, Docker)에 붙여 조명과 스위치를
켜고 끄는 것까지 확인했습니다. 다만 그때의 조명과 스위치는 Home Assistant 안의 가상 기기였고,
Tapo 실물로는 아직 해 보지 못했습니다.
