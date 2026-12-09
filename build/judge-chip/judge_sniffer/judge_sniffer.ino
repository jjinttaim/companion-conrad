/*
  CompAnIon 판사 칩 v0.2 (여러 IoT 기기 지원, 1주차 가능성 시험용)
  보드: ESP32-S3 (ESP32 일반 보드에서도 동작)

  하는 일
  1. 와이파이 전파를 엿들어(promiscuous 모드) 목록의 IoT 기기(카메라 등)가 내보내는 데이터 양을 1초마다 잰다.
     암호화된 통신이어도 프레임의 길이와 보낸 기기 주소(MAC)는 보인다.
  2. 승인 없이 대량 송신이 기기별 sustainSec초 이어지면 릴레이로 그 기기의 전원을 끊는다.
  3. 승인과 복구는 물리 버튼으로만 한다. Pi(USB 시리얼)는 "끊어 달라"와 "승인을 요청한다"만 보낼 수 있다.
     즉 Pi가 장악돼도 판사 칩을 더 위험한 쪽으로 움직일 수 없다.

  시리얼 출력 (115200bps, 한 줄씩)
    STAT,<ms>,<device>,<bytes>,<frames>,<rssi_avg>,<state>,<kind>
    EVENT,<ms>,<cam>,<what>
  시리얼 입력 (Pi에서)
    CUT <cam>      해당 카메라 전원 차단 (안전한 방향이라 허용)
    REQ <cam>      승인 요청. 버튼 LED가 깜빡이고, 30초 안에 사람이 눌러야 승인
    STATUS         현재 상태 출력

  주의: 팀 소유 기기의 MAC만 CAMERAS에 넣을 것. 남의 기기 통신을 재는 데 쓰지 말 것.
*/

#include <WiFi.h>
#include "esp_wifi.h"

// ===== 팀이 바꿀 설정 =====
static const uint8_t WIFI_CHANNEL = 6;   // IoT 네트워크(공유기나 Pi 핫스팟) 채널. 고정해 둘 것

// 지키는 기기 목록. 카메라뿐 아니라 와이파이로 붙는 IoT 기기는 무엇이든 넣을 수 있다.
// 기기마다 평소 송신량이 다르므로 기준값(threshBps)과 지속 시간(sustainSec)을 따로 둔다.
struct Device {
  const char* name;        // 시리얼과 Pi에서 부르는 이름
  const char* kind;        // camera, plug, sensor 등 (기록용)
  uint8_t mac[6];
  int relayPin;            // 4채널 릴레이 중 이 기기 전원을 맡는 핀
  uint32_t threshBps;      // 1초 송신량이 이 값을 넘으면 '대량 송신'
  uint8_t sustainSec;      // 몇 초 연속이면 차단할지
};

// MAC은 기기 앱, 공유기 접속 목록, 또는 Pi에서 `ip neigh`로 확인. 팀 소유 기기만 넣을 것
// 기준값은 README의 "기준값 정하기"로 기기마다 측정해서 정한다. 아래 숫자는 임시값
Device CAMERAS[] = {
  {"living", "camera", {0x00, 0x00, 0x00, 0x00, 0x00, 0x01}, 5, 50000, 3},
  {"fakeplug", "plug", {0x00, 0x00, 0x00, 0x00, 0x00, 0x02}, 6, 5000, 3},  // 가짜 감염 IoT 기기
  // {"door", "camera", {0x00, 0x00, 0x00, 0x00, 0x00, 0x03}, 7, 50000, 3},
  // {"spare", "sensor", {0x00, 0x00, 0x00, 0x00, 0x00, 0x04}, 15, 5000, 3},
};
static const int NUM_CAMS = sizeof(CAMERAS) / sizeof(CAMERAS[0]);

static const bool RELAY_ACTIVE_LOW = true;   // 대부분의 릴레이 모듈은 LOW에서 켜짐. 반대면 false
static const int BUTTON_PIN = 0;             // 승인 버튼 (다른 쪽은 GND). 0번은 보드의 BOOT 버튼
static const int LED_PIN = 2;                // 버튼 LED

// 판정 기준은 기기 목록(위)에 기기마다 있다
static const bool GUARD_ENABLED = false;     // false = 측정만 함(학습 모드), true = 실제로 차단
static const uint32_t APPROVE_SEC = 300;             // 버튼 승인 유지 시간
static const uint32_t REQUEST_TIMEOUT_MS = 30000;    // 승인 요청 대기 시간
// ===========================

enum CamState : uint8_t { ST_NORMAL = 0, ST_APPROVED = 1, ST_CUT = 2 };
static const char* STATE_NAME[] = {"normal", "approved", "cut"};

struct CamRuntime {
  volatile uint32_t bytes;
  volatile uint32_t frames;
  volatile int32_t rssiSum;
  uint8_t overCount;
  CamState state;
  uint32_t approvedUntil;
};
CamRuntime rt[8];
static_assert(sizeof(CAMERAS) / sizeof(CAMERAS[0]) <= 8, "기기는 8개까지");

portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
int pendingRequest = -1;
uint32_t requestStarted = 0;

// 와이파이 작업 안에서 불리므로 짧게 끝낸다
void snifferCallback(void* buf, wifi_promiscuous_pkt_type_t type) {
  if (type != WIFI_PKT_DATA) return;
  const wifi_promiscuous_pkt_t* pkt = (const wifi_promiscuous_pkt_t*)buf;
  const uint16_t len = pkt->rx_ctrl.sig_len;
  if (len < 24) return;
  const uint8_t* hdr = pkt->payload;
  const uint8_t flags = hdr[1];
  const bool toDS = flags & 0x01;
  if (!toDS) return;                 // 기기 -> 공유기 방향(업로드)만 센다
  const uint8_t* transmitter = hdr + 10;  // addr2 = 보낸 기기
  for (int i = 0; i < NUM_CAMS; i++) {
    if (memcmp(transmitter, CAMERAS[i].mac, 6) == 0) {
      portENTER_CRITICAL(&mux);
      rt[i].bytes += len;
      rt[i].frames += 1;
      rt[i].rssiSum += pkt->rx_ctrl.rssi;
      portEXIT_CRITICAL(&mux);
      return;
    }
  }
}

void setPower(int cam, bool on) {
  const bool level = RELAY_ACTIVE_LOW ? !on : on;
  digitalWrite(CAMERAS[cam].relayPin, level ? HIGH : LOW);
}

void event(int cam, const char* what) {
  Serial.printf("EVENT,%lu,%s,%s\n", (unsigned long)millis(), cam >= 0 ? CAMERAS[cam].name : "-", what);
}

void cut(int cam, const char* why) {
  if (rt[cam].state == ST_CUT) return;
  rt[cam].state = ST_CUT;
  setPower(cam, false);
  event(cam, why);
}

void approveAll() {
  const uint32_t until = millis() + APPROVE_SEC * 1000UL;
  for (int i = 0; i < NUM_CAMS; i++) {
    if (rt[i].state == ST_CUT) {
      setPower(i, true);
      event(i, "restored_by_button");
    }
    rt[i].state = ST_APPROVED;
    rt[i].approvedUntil = until;
    rt[i].overCount = 0;
  }
  pendingRequest = -1;
  event(-1, "approved_by_button");
}

int camIndex(const String& arg) {
  for (int i = 0; i < NUM_CAMS; i++) {
    if (arg == CAMERAS[i].name || arg == String(i)) return i;
  }
  return -1;
}

void handleSerial() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  const int sp = line.indexOf(' ');
  const String cmd = sp < 0 ? line : line.substring(0, sp);
  const String arg = sp < 0 ? "" : line.substring(sp + 1);

  if (cmd == "CUT") {
    const int c = camIndex(arg);
    if (c >= 0) cut(c, "cut_by_pi_request");
  } else if (cmd == "REQ") {
    const int c = camIndex(arg);
    if (c >= 0) {
      pendingRequest = c;
      requestStarted = millis();
      event(c, "approval_requested");
    }
  } else if (cmd == "STATUS") {
    for (int i = 0; i < NUM_CAMS; i++) event(i, STATE_NAME[rt[i].state]);
  } else if (line.length() > 0) {
    // APPROVE, RESTORE 같은 명령은 일부러 없다. 승인은 버튼으로만.
    event(-1, "ignored_command");
  }
}

void handleButton() {
  static bool last = HIGH;
  static uint32_t lastChange = 0;
  const bool now = digitalRead(BUTTON_PIN);
  if (now != last && millis() - lastChange > 50) {
    lastChange = millis();
    last = now;
    if (now == LOW) approveAll();
  }
}

void updateLed() {
  bool anyCut = false, anyApproved = false;
  for (int i = 0; i < NUM_CAMS; i++) {
    anyCut |= rt[i].state == ST_CUT;
    anyApproved |= rt[i].state == ST_APPROVED;
  }
  const uint32_t t = millis();
  bool on;
  if (anyCut) on = (t / 150) % 2;                 // 빠르게 깜빡임: 차단됨
  else if (pendingRequest >= 0) on = (t / 500) % 2;  // 느리게 깜빡임: 승인 대기
  else on = anyApproved;                          // 켜짐: 승인 중
  digitalWrite(LED_PIN, on ? HIGH : LOW);
}

void everySecond() {
  for (int i = 0; i < NUM_CAMS; i++) {
    uint32_t bytes, frames;
    int32_t rssiSum;
    portENTER_CRITICAL(&mux);
    bytes = rt[i].bytes; frames = rt[i].frames; rssiSum = rt[i].rssiSum;
    rt[i].bytes = 0; rt[i].frames = 0; rt[i].rssiSum = 0;
    portEXIT_CRITICAL(&mux);

    const int rssiAvg = frames ? rssiSum / (int32_t)frames : 0;

    if (rt[i].state == ST_APPROVED && millis() > rt[i].approvedUntil) {
      rt[i].state = ST_NORMAL;
      event(i, "approval_expired");
    }

    if (rt[i].state == ST_NORMAL) {
      if (bytes > CAMERAS[i].threshBps) {
        if (rt[i].overCount < 255) rt[i].overCount++;
      } else {
        rt[i].overCount = 0;
      }
      if (rt[i].overCount >= CAMERAS[i].sustainSec) {
        if (GUARD_ENABLED) cut(i, "cut_unapproved_upload");
        else if (rt[i].overCount == CAMERAS[i].sustainSec) event(i, "would_cut_learn_mode");
      }
    }

    Serial.printf("STAT,%lu,%s,%lu,%lu,%d,%s,%s\n", (unsigned long)millis(), CAMERAS[i].name,
                  (unsigned long)bytes, (unsigned long)frames, rssiAvg, STATE_NAME[rt[i].state], CAMERAS[i].kind);
  }

  if (pendingRequest >= 0 && millis() - requestStarted > REQUEST_TIMEOUT_MS) {
    event(pendingRequest, "approval_timeout");
    pendingRequest = -1;
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  for (int i = 0; i < NUM_CAMS; i++) {
    pinMode(CAMERAS[i].relayPin, OUTPUT);
    rt[i].bytes = 0; rt[i].frames = 0; rt[i].rssiSum = 0;
    rt[i].overCount = 0; rt[i].approvedUntil = 0;
    rt[i].state = ST_NORMAL;
    setPower(i, true);
  }

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  wifi_promiscuous_filter_t filter = {};
  filter.filter_mask = WIFI_PROMIS_FILTER_MASK_DATA;
  esp_wifi_set_promiscuous_filter(&filter);
  esp_wifi_set_promiscuous_rx_cb(&snifferCallback);
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);

  Serial.printf("EVENT,%lu,-,boot_channel_%u_guard_%s\n", (unsigned long)millis(), WIFI_CHANNEL,
                GUARD_ENABLED ? "on" : "off");
}

void loop() {
  static uint32_t lastTick = 0;
  handleSerial();
  handleButton();
  updateLed();
  if (millis() - lastTick >= 1000) {
    lastTick += 1000;
    everySecond();
  }
  delay(5);
}
