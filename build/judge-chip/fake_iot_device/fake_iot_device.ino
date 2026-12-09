/*
  CompAnIon 데모용 "가짜 감염 IoT 기기" v0.1
  보드: ESP32-S3 (예비 ESP32 아무거나)

  평소에는 스마트 플러그처럼 5초마다 작은 상태 보고(약 100바이트)만 보낸다.
  BOOT 버튼을 누르거나 시리얼에 ATTACK을 보내면 30초 동안 팀 노트북으로 대량 전송을 한다.
  감염된 기기가 데이터를 밖으로 빼돌리는 상황을 흉내 내서, 판사 칩이 카메라가 아닌 기기도
  잡아내는지 보여 주는 용도다. 실제 공격 코드가 아니라 UDP로 의미 없는 바이트를 보낼 뿐이다.

  반드시 팀 IoT 네트워크와 팀 노트북 주소로만 쓸 것.
*/
#include <WiFi.h>
#include <WiFiUdp.h>

// ===== 팀이 바꿀 설정 =====
const char* WIFI_SSID = "CompAnIon-IoT";      // 팀 IoT 네트워크 이름 (판사 칩과 같은 채널)
const char* WIFI_PASS = "change-me";
const IPAddress SINK_IP(192, 168, 50, 10);     // 대량 전송을 받을 팀 노트북 주소 (공격자 서버 역할)
const uint16_t SINK_PORT = 9999;
const int BUTTON_PIN = 0;                      // 보드의 BOOT 버튼
const int LED_PIN = 2;
const uint32_t HEARTBEAT_MS = 5000;
const uint32_t ATTACK_MS = 30000;
const uint32_t ATTACK_PACKETS_PER_SEC = 150;   // 1400바이트 x 150 = 약 210kB/s
// ===========================

WiFiUDP udp;
uint8_t junk[1400];
bool attacking = false;
uint32_t attackStart = 0, lastHeartbeat = 0, lastPacket = 0;

void startAttack() {
  if (attacking) return;
  attacking = true;
  attackStart = millis();
  Serial.println("EVENT,attack_start");
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  memset(junk, 0xA5, sizeof(junk));
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) { delay(300); Serial.print("."); }
  Serial.printf("\nEVENT,connected,%s,mac=%s\n", WiFi.localIP().toString().c_str(), WiFi.macAddress().c_str());
  // 이 MAC을 판사 칩의 기기 목록(fakeplug)에 넣는다
}

void loop() {
  const uint32_t now = millis();
  if (digitalRead(BUTTON_PIN) == LOW) startAttack();
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "ATTACK") startAttack();
  }

  if (now - lastHeartbeat >= HEARTBEAT_MS) {
    lastHeartbeat = now;
    udp.beginPacket(SINK_IP, SINK_PORT);
    udp.printf("{\"dev\":\"fakeplug\",\"power\":\"on\",\"watt\":12.5,\"uptime\":%lu}", (unsigned long)(now / 1000));
    udp.endPacket();
  }

  if (attacking) {
    if (now - attackStart > ATTACK_MS) {
      attacking = false;
      Serial.println("EVENT,attack_end");
    } else if (now - lastPacket >= 1000 / ATTACK_PACKETS_PER_SEC) {
      lastPacket = now;
      udp.beginPacket(SINK_IP, SINK_PORT);
      udp.write(junk, sizeof(junk));
      udp.endPacket();
    }
  }
  digitalWrite(LED_PIN, attacking ? ((now / 100) % 2) : HIGH);
  delay(1);
}
