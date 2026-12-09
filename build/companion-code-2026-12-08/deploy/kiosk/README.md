# 화면 자동 실행 (홀로그램 얼굴)

라즈베리파이가 켜지면 데스크톱에 자동 로그인하고, 브라우저가 전체 화면으로 CompAnIon 화면을 띄우게 합니다.

```bash
sudo raspi-config        # System Options > Boot / Auto Login > Desktop Autologin
mkdir -p ~/.config/autostart
cp /opt/companion/deploy/kiosk/companion-kiosk.desktop ~/.config/autostart/
sudo reboot
```

끄려면 `~/.config/autostart/companion-kiosk.desktop` 을 지웁니다. 전체 화면에서 빠져나오려면 Alt+F4 입니다.

## 화면 맞추기 (`/etc/companion/config.yaml` 의 `screen:`)

| 상황 | 설정 |
| --- | --- |
| 화면을 직접 볼 때 (AMOLED 직시형) | `view: auto`, `flip: none` |
| 페퍼스 고스트로 반사시켜 볼 때 | `view: face`, `flip: vertical` (반사된 얼굴이 뒤집혀 보이면 `none` 으로) |
| 발표 때 노트북에 삼권 상태를 따로 띄울 때 | `host: 0.0.0.0` 으로 바꾸고 노트북에서 `http://<Pi 주소>:8080/?view=powers` |

`host` 를 `0.0.0.0` 으로 바꿀 때는 `companion-screen.service` 의 `IPAddressAllow`, `IPAddressDeny` 두 줄도 지워야 합니다.
화면에서 글로 말 걸기는 그때도 Pi 자신의 브라우저에서만 받습니다.

화면 크기는 창에 맞춰 스스로 채웁니다 (해상도를 설정에 적을 필요가 없습니다).

Waveshare 5.5인치 HDMI AMOLED 를 쓴다면: 이 패널은 1080×1920 이고 기본이 세로 방향입니다
([Waveshare 위키](https://www.waveshare.com/wiki/5.5inch_HDMI_AMOLED)). 가로로 쓰려면 데스크톱의 화면 설정
(Screen Configuration)에서 방향을 돌립니다. 위키에 적힌 `config.txt` 줄(`hdmi_timings` 등)은 예전 방식의 운영체제용
설명이라, Pi 5 의 지금 운영체제에서 그대로 필요한지는 패널이 온 뒤에 확인해야 합니다. 터치는 USB 로 따로 연결합니다
(CompAnIon 화면은 터치 없이도 씁니다).

검증 상태: 화면 자체는 크롬에서 854×480 과 800×480 으로 그려 확인했습니다. 이 자동 실행 설정과 실제 AMOLED,
홀로그램 반사는 아직 확인하지 못했습니다.
