# CompAnIon technical reference

Dec 7, 2026, Jaemin Shim

> English translation of the planning document snapshot (2026-12-09 KST). The live original is in Korean. The diagrams were redrawn in English as Mermaid charts. Note that the code written on 12/8 differs from this document in two places (Home Assistant through a REST allowlist instead of the MCP server, and the number auditor in numpy instead of PyTorch); see the code folder README.

## How to read this

This document is the technical reference for the CompAnIon prototype. Where the plan, the Brief draft, or the build plan differ from it on technical matters, follow this document, and record changes in the change log at the bottom.

Every item has a status.

| Status | Meaning | Example |
|---|---|---|
| **Decided** | Decided by the team and included in the design or code | Separation-of-powers structure, Pi and judge chip connected only by USB serial |
| **Testing** | Decided, but not yet confirmed on real hardware | ESP32 radio measurement, small LLM speed on the Pi 5 |
| **Proposed** | Proposed by Claude, not yet accepted or rejected by the team | Camera silence rule, list of 12 audit inputs |
| **Open** | Not chosen yet | Final name of the number auditor, executive AI model |
| **Roadmap** | Pushed to the stage after the prototype | Audit LLM fine-tuning (LoRA), 5 GHz measurement |

All code was written by Claude and has not yet been run on real boards. There are no experiment numbers yet; they are filled in after the week 3 (12/27) experiment.

## At a glance

CompAnIon is a central brain that manages every IoT device in the home. Because of its separation-of-powers structure, the home stays safe even if the brain is broken into. Even if the brain is tricked into sending camera video out, a locked chip, not an AI, measures the radio traffic directly and cuts the power.

- **Problem:** cameras and IoT devices in the home are broken into through easy passwords, and the owners often do not know. The evidence is the hacking of about 120,000 IP cameras in Korea in November 2025, and the November 2026 KISA penetration test in which all 10 products were vulnerable.

- **Solution:** a "separation-of-powers AI" that splits power into three. The executive (central brain) registers, switches, and checks the home's devices through Home Assistant, the audit (a number auditor that cannot read text) catches anomalies, and the judiciary (a locked judge chip and a person's button) makes the final decision.

- **Core technical claim:** "The judge does not trust information from the AI and measures the radio waves in the air directly." The judge chip (ESP32-S3) listens to and measures the camera's Wi-Fi transmit rate, and on an unapproved bulk transmission it cuts the camera's power with a relay even if the Pi has been taken over. Within what we searched, this structure has no precedent (to our knowledge). The same method applies to any low-voltage IoT device, and the prototype verifies it with cameras. Device management itself has many precedents such as Home Assistant, so it is not part of the originality claim.

There are three design principles.

1.  **Split what each part sees:** the auditor cannot read text at all, so commands hidden in text (prompt injection) cannot reach it.

2.  **The judge does not trust the Pi:** the judge chip connects to the Pi only through one USB cable, and its cut decision is made by fixed rules inside the chip and by radio traffic it measures itself.

3.  **Only a person can move toward danger:** the Pi can only send "please cut" and "approval request". Approval and restore happen only with the physical button.

## Overall structure

CompAnIon is a separation-of-powers structure with the executive and audit on one Pi 5, and a judge chip in a separate box making the final decision. The judge chip connects to the Pi only through one USB cable, and directly measures the radio traffic devices send into the air. **Decided**

```mermaid
flowchart LR
  CL["Cloud LLM<br/>(executive AI, audit B)"]
  subgraph PI["Raspberry Pi 5 (main unit)"]
    EX["Executive: central brain<br/>Home Assistant: register, control, routines<br/>Executive AI: conversation, checks, character"]
    AU["Audit<br/>Number auditor: always on<br/>LLM audit: numbers only as input<br/>cannot see message text"]
    HS["IoT network hotspot<br/>2.4 GHz, fixed channel"]
  end
  subgraph JB["Judiciary: judge box"]
    JC["Judge chip<br/>ESP32-S3, locked firmware<br/>measures transmit rate from radio<br/>cuts by fixed rules"]
    BT["Approval button<br/>only a person approves and restores"]
    AT["ATECC608 signing key"]
    RL["4-channel relay"]
  end
  subgraph DEV["Devices managed and guarded"]
    C1["IP camera 1<br/>source of experiment numbers"]
    C2["IP camera 2<br/>source of experiment numbers"]
    FK["Fake infected device<br/>demo scene only"]
    MORE["More low-voltage devices<br/>add one line to the list"]
  end
  CL <--> EX
  HS --> AU
  EX <-- "USB" --> JC
  C1 -. "radio" .-> JC
  RL -- "power" --> DEV
  DEV <-. "device Wi-Fi traffic (encrypted)" .-> HS
```

*Even if the central brain is broken into, the judge chip measures the radio traffic directly.*

The executive and audit inside the Pi can only send "please cut" and "approval request" to the judge chip. The judge chip measures device radio traffic directly and cuts power with the relay, and approval and restore happen only with the button. In the original diagram, dashed boxes are outside services or devices to be added later.

| Power | Who | Hardware | What it sees | What it can do |
|---|---|---|---|---|
| Executive | Central brain: executive AI (cloud LLM) + Home Assistant | Raspberry Pi 5 | User's words, app, messenger, device status | Register and control devices, routines, checks, send CUT and REQ requests to the judge chip |
| Audit | Number auditor (always on), LLM audit A (on the device), LLM audit B (cloud, only when something looks wrong) | Separate processes on the Pi 5, read only | Numeric traffic statistics, predefined fields | Objections and alarms (passed on as CUT, REQ) |
| Judiciary | Fixed rules + a person | ESP32-S3, ATECC608, relay, approval button | Radio waves in the air (measured directly), requests from the Pi | Cut power, approve, restore |

If processes are only separated inside the same Pi, the audit falls along with the Pi when it is taken over. So the judge measures the radio traffic directly instead of using numbers from the Pi, and this is the most unusual part of the structure.

## Hardware

The prototype consists of 3 kinds of chips (Raspberry Pi 5, ESP32-S3, ATECC608), 2 team-owned cameras, and 1 commercial plug and 2 bulbs for the central brain to manage. Per the purchase list, the parts total ₩690,590 (prices as of 2026-12-07, shipping excluded).

| Part | Chosen product | What it does | Power | Status |
|---|---|---|---|---|
| Raspberry Pi 5 8GB | Official + 27W power supply + Active Cooler + 64GB microSD | Runs the central brain (Home Assistant + executive AI), number auditor, LLM audit. Also hosts the dedicated IoT Wi-Fi network (hotspot) | Executive, audit | **Decided** |
| ESP32-S3 board ×4 | VND034 (substitute because the official DevKitC is sold out) | Judge chip for the demo, locking practice, spare, and 1 fake infected IoT device | Judiciary | **Decided**, pin numbers to be checked on arrival |
| ATECC608 secure chip | Adafruit 4314 (I2C, 3.3V) | Holds a signing key that cannot be extracted | Judiciary | Purchase **decided**, use **proposed** (see judge chip security below) |
| Relay module | 4-channel 5V (SZH-RLBG-012) | Cuts low-voltage DC power per device, up to 4 devices | Judiciary | **Decided**, 3.3V drive **testing** |
| 60mm LED arcade button ×2 | SZH-LC043 | A person's approval and restore. 1 spare | Judiciary | **Decided**, color **open** |
| IP camera ×2 | TP-Link Tapo C200 (2.4 GHz) | The thing protected and attacked, normal traffic collection. The only source of experiment numbers | Protected | **Testing** (see open items below) |
| Fake infected IoT device ×1 | 1 ESP32 board + USB 5V power | Second demo device that starts abnormal transmission at the press of a button | Protected | **Decided**, the board is one of the 4 ESP32-S3s above |
| Smart plug ×1, smart bulb ×2 | TP-Link Tapo P100, Tapo L530E (2-pack) | Everyday devices the central brain switches on and off (the first video scene). Controlled locally through Home Assistant's TP-Link integration, with Tapo account authentication needed at first connection. They are 220V devices, so the judge chip only measures and alerts | Managed | **Proposed** (added to the build plan purchase list) |
| 5-inch HDMI screen | 5inch HDMI LCD | Character face, status screen, hologram light source | Executive | **Decided**, resolution assumed 800×480 |
| USB speaker | Adafruit 3369 | Character voice | Executive | **Decided** |
| Half-mirror acrylic | 1 sheet for testing | Pepper's ghost hologram | Exterior | **Testing** (angle) |
| USB microphone | Open | Voice conversation | Executive | **Open** (only if used in the demo) |

Connections are as follows.

- **Pi and judge chip:** connected only by one USB cable (USB CDC serial, 115200 bps). The judge chip does not join Wi-Fi. Its listening channel has to stay fixed, and it removes one attack path. **Decided**

- **Judge chip pins:** relay IN on GPIO 5, approval button on GPIO 0 (the same pin as the board's BOOT button, other side to GND), button LED on GPIO 2 through a 330 Ω resistor, ATECC608 on I2C. Based on firmware v0.1; pins are checked again when the VND034 boards arrive. **Testing**

- **Camera power:** the + wire on the low-voltage side of the camera adapter (5V USB or 12V DC) goes between the relay's COM and NO. With NO, the camera turns off when the judge chip turns off, the safe side where the camera cannot turn on without the judge. The 220V side is never touched. **Decided**

- **Network:** the Pi 5's built-in Wi-Fi hosts a dedicated 2.4 GHz IoT network with the channel fixed to a number (20 MHz width). Internet comes in over Ethernet. A separate USB Wi-Fi adapter is skipped. **Decided** (but see "channel switching attack" under limits and risks below)

- **Screen:** the Pi 5 has micro HDMI, so whether a matching cable or adapter is needed is checked on arrival. **Testing**

## Executive: the central brain

The executive is the central brain that manages every IoT device in the home. On the Pi 5, Home Assistant handles device registration, status checks, switching, and routines, and the executive AI talks with the user and operates Home Assistant. The brain does a lot, but has no authority to approve risky actions by itself. **Decided** (Jaemin's decision, 2026-12-07)

| Item | Details | Status |
|---|---|---|
| Device management | Home Assistant handles device registration, status checks, switching, and routines. Only basic management features are built | **Decided** |
| Home Assistant install | Home Assistant Container on Docker on Raspberry Pi OS (64-bit). Home Assistant OS takes over the whole Pi, which makes it hard to run our program, Ollama, and the hotspot alongside it. From 2025.12 the officially supported install methods are OS and Container ([Home Assistant announcement](https://home-assistant.io/blog/2025/05/22/deprecating-core-and-supervised-installation-methods-and-32-bit-systems/)) | **Proposed** |
| Executive AI to HA connection | Use only the "Device control" tool set of Home Assistant's MCP server feature (since 2025.2). It can handle only devices exposed to the voice assistant. The admin tool set that reaches every device and the history is not used ([HA docs](https://www.home-assistant.io/integrations/mcp_server)) | **Proposed** |
| Devices to expose | Only everyday devices such as lights and plugs. Remote camera viewing and restoring device power are not exposed and happen only through the judge chip button | **Proposed** |
| Checks | Find devices, check default and weak passwords, check open ports (team-owned devices only), guide password changes | **Decided** |
| What it can send to the judge chip | Only two things: CUT \<device\> (please cut) and REQ \<device\> (get a person's approval) | **Decided**, code exists |
| LLM company and model | Low-cost cloud model, from a different company than audit B | **Open** |
| Check tools | Port checks and login attempts with a short password list, only against the list of team device IPs | **Open** (not implemented) |
| Character screen | Full-screen web page on the Pi (HTML/SVG). Black background, flipped vertically for the reflection. Face symbol: left eye executive (neon green), right eye audit (purple), mouth judiciary (white approval button). Expressions calm, alert, blocked | Design **decided**, code **open** |
| Status screen | Three panels, executive, audit, and judiciary, each showing what it saw and its judgment at the same time, with block or approval stamped in the judge panel at the end | Design **decided** (design system PowersStatus) |

The brain sees, as is, information an attacker can put text into, such as messages, apps, and messengers. So the brain can be tricked, and the design assumes that if the Pi is taken over, Home Assistant falls into the attacker's hands too. That is why management authority (the brain) and cut and restore authority (the judge chip) are separated. Even if the brain is tricked into executing "send the video outside", the audit and the judge look at the actual traffic, not the brain's words, and block it.

## Audit: the number auditor and LLM audit

The audit centers on the always-on number auditor (a small neural network trained by the team), and LLM audit is a helper that receives only numbers and predefined fields. No auditor sees free text such as original messages or domain names.

**Number auditor (working name)**

| Item | Details | Status |
|---|---|---|
| Structure | MLP with 12 inputs, hidden layers of 32 and 16, and 3 outputs (normal, review, high risk). 995 parameters, about 4 KB in FP32 | **Decided** |
| Comparison model | An autoencoder trained only on normal traffic that scores how far traffic is from normal. It may be safer when attack data is scarce, so both are built and compared | **Decided** |
| 12 inputs (proposed) | Per minute: bytes sent, bytes received, send/receive ratio, number of connections, number of never-seen destinations, share of external destinations, difference in sent bytes from normal, connection frequency, time of day (sin), time of day (cos), device type code, whether the user approved | **Open**, to be fixed before data collection |
| Data source | The Pi acts as the IoT network's router, so per-device traffic statistics are read from the Pi's connection records (conntrack, nftables counters). Video content and passwords are not used | **Proposed** |
| Training data | One week of normal traffic from the team cameras + simulated attacks made with team devices. Collection starts the day the cameras arrive | **Decided** |
| Training and running | A few minutes of training in PyTorch on a laptop, always running as a separate process on the Pi | **Decided** |
| Evaluation | The 100 scenarios are never used for training, only for the final evaluation | **Decided** |
| Final name | The original name Sentinel overlaps with Microsoft Sentinel and others, so it was changed to a working name | **Open** |

The number auditor takes no text input, so commands hidden in messages structurally cannot reach it. On the other hand, it can miss attacks that look like normal traffic, such as sending little by little to a cloud service the device normally uses, so fixed rules such as "remote viewing and new destinations need button approval" have to be there too.

**LLM audit**

| Item | Details | Status |
|---|---|---|
| On-device audit A | Only a role set through an Ollama Modelfile on Qwen3.5 0.8B or 2B. Temperature 0, outputs only one of NORMAL, REVIEW, HIGH_RISK | **Decided**, whether one judgment takes under 5 seconds on the Pi 5 is **testing** |
| Cloud audit B | A cloud model from a different company than the executive AI. Called only when the on-device audit flags something, to save cost (tiered audit) | **Decided**, company **open** |
| Input format | Only numbers and predefined fields (device type, request type, approval status, and so on). No text an attacker can choose | **Decided**, field list **open** |
| Random rotation | Randomly switch whether audit A or B looks, to make it hard to predict. A helper, not a claim | **Decided** |
| Fine-tuning (LoRA) | Attempt if time allows | **Roadmap** |

Setting a role does not change the model's weights. So the limit "the audit AI has no authority to move devices" is enforced not by the model but by the program outside the model and by the judge chip.

**How the audit signals the judge (proposed):** for high risk, the Pi program sends CUT to the judge chip, and for review, REQ. Both commands only move the judge chip toward the safer side, so even if the audit is wrong, the worst outcome is "a wrong cut, undone with the button". The rule for combining several auditors' opinions is **open**.

## Judiciary: the judge chip

The judge chip (ESP32-S3) does not trust numbers from the Pi. It directly measures the amount of Wi-Fi radio traffic the camera sends into the air and judges every second. Firmware v0.1 exists and has not yet run on a real board (**testing**).

**How the radio measurement works**

1.  Turn the ESP32 on in promiscuous mode, fixed to the IoT network's one channel, and receive every data frame on that channel.

2.  Keep only the device-to-router direction (frames with the To DS bit set in the header). In other words, count only the camera's uploads.

3.  If the sender address (addr2 in the header) matches a team camera's MAC, add the frame length (sig_len, FCS included) and record the frame count and signal strength (RSSI).

4.  Every second, feed the totals into the decision rule and reset them to 0.

Even when Wi-Fi is encrypted with WPA2, only the content is hidden; the frame length, MAC addresses, and send time stay visible. So "how much is being sent" can be measured without the password. Retransmitted frames are counted too, so the value is a little higher than the real data.

**Decision rule (firmware v0.1)**

| Setting | Current value | Meaning | Status |
|---|---|---|---|
| THRESH_BYTES_PER_SEC | 50,000 B/s (temporary) | Above this is a bulk transmission. Reset in week 1 to 2 to 3 times the idle maximum, below the video average | **Testing** |
| SUSTAIN_SEC | 3 s | How many consecutive seconds of bulk transmission before cutting | **Testing** |
| APPROVE_SEC | 300 s | How long a button approval lasts | **Decided** (value adjustable) |
| REQUEST_TIMEOUT_MS | 30 s | How long to wait on an approval request from the Pi | **Decided** |
| GUARD_ENABLED | false | false measures and logs only (learning mode), true actually cuts | false in week 1 |
| WIFI_CHANNEL | 6 (example) | IoT network channel. Fixed to a number on the router, 20 MHz width | **Testing** |

Each camera has three states. In **normal**, 3 seconds of bulk transmission moves it to **cut** (power cut by the relay). Pressing the button restores power to cut cameras and puts every camera in **approved**, which returns to normal after 300 seconds. During approved, bulk transmission is not blocked (the case where the user turned on remote viewing). The button LED blinks fast for cut, blinks slowly for waiting for approval, and stays on while approved.

**Commands exchanged with the Pi (USB serial, 115200 bps, one line at a time)**

| Direction | Command | Meaning |
|---|---|---|
| Pi → judge | CUT \<camera\> | Cut power. It is the safer side, so it is followed right away |
| Pi → judge | REQ \<camera\> | Approval request. The LED blinks, and a person must press within 30 seconds to approve |
| Pi → judge | STATUS | Print the state of each camera |
| Pi → judge | Any other line | Ignored and logged as ignored_command. Commands such as APPROVE and RESTORE deliberately do not exist |
| Judge → Pi | STAT,\<ms\>,\<camera\>,\<bytes\>,\<frames\>,\<avg RSSI\>,\<state\> | Measurement every second |
| Judge → Pi | EVENT,\<ms\>,\<camera\>,\<event\> | cut_unapproved_upload, cut_by_pi_request, approval_requested, approved_by_button, restored_by_button, approval_timeout, approval_expired, would_cut_learn_mode |

**For firmware v0.2 (proposed)**

- **Per-device thresholds:** v0.1 has one threshold (THRESH_BYTES_PER_SEC, SUSTAIN_SEC) for all devices. A camera sends quite a lot even normally, while a smart plug sends almost nothing, so each line of the device list gets its own threshold. The device list structure (name, MAC, relay pin) already exists in v0.1.

- **Recording aggregated transmission:** the ESP-IDF receive info (wifi_pkt_rx_ctrl_t) has aggregation, which says whether a frame is part of an aggregated transmission (A-MPDU), ampdu_cnt, the number of frames aggregated, and cwb, whether it is 40 MHz ([ESP-IDF structure description](https://sourcevu.sysprogs.com/espressif/esp-idf/symbols/wifi_pkt_rx_ctrl_t)). Printing these in the STAT line shows right away whether aggregation is the reason if values come out low in week 1.

- **Device silence rule:** if a device that normally sends signals shows not a single frame for N seconds, alert or cut. If an attacker moves a device to another channel or another router, or changes its MAC, the judge chip just sees "a device that went quiet". In week 1, the minimum frame count while idle is measured too, to decide whether this works.

- **Router signal watch:** alert if the IoT network router's signal (beacon) disappears from the fixed channel.

## Judge chip security

The judge chip runs only signed firmware (Secure Boot V2) and encrypts its flash contents (Flash Encryption), locking it so no one can swap out or read its contents. Both are standard Espressif features, so they are not an originality claim but the answer to "how is the judge chip protected?". The wording is "locked judge chip", not "unchangeable chip".

| Mechanism | What it does | What to watch | Status |
|---|---|---|---|
| [Secure Boot V2](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32/security/secure-boot-v2.html) | The bootloader runs only firmware signed with the team key. Unsigned firmware is rejected | The key information is burned permanently into the chip's eFuses. It cannot be undone, so do it on a spare board first. If the signing key is lost, that board can no longer be updated | **Testing** (week 1) |
| Flash Encryption | Encrypts the firmware and settings in flash so they can be decrypted only inside the chip | Development mode allows reflashing, release mode blocks it. Test only in development mode | **Testing** (week 1) |
| Build method | Turning on the lock features requires building with ESP-IDF | The Arduino IDE uses a precompiled ESP-IDF, so these settings cannot be changed. The recommended way is an ESP-IDF project with Arduino added as a component ([PlatformIO community](https://community.platformio.org/t/secure-boot-and-flash-encryption-on-esp32s3-wroom-1u-n16/47803/2)). Measurement tests use the Arduino IDE, and the build method changes at the locking stage | **Decided** (newly confirmed fact) |
| Update method | Firmware signed with the team key is accepted only over USB, only while the button is held. No Wi-Fi updates (OTA) | Detailed procedure decided after the locking test | Principle **decided**, procedure **open** |
| ATECC608 secure chip | Signs the judge chip's event records (cuts, approvals) with a private key generated inside the chip. Anyone viewing the app or the records can confirm "the judge chip wrote this record, not a compromised Pi making it up" | The key cannot leave the chip. Locking the configuration zone cannot be undone, and only one was bought | **Proposed** |
| Physical protection | Put the judge chip in a box separate from the main unit, with a clear window showing the seal sticker and a large approval button | Decided together with the exterior design | **Proposed** |

Plan B: if locking does not work in week 1, leave the demo board unlocked, show a locked spare board separately, and state that "production units ship locked".

## Operating flow

The key scene is when the executive AI is tricked by a hidden command into trying to send video out. The audit and the judge chip block it separately, so even if the Pi is taken over completely, the judge chip branch remains.

```mermaid
flowchart TB
  M["Message with a hidden command"] --> T["The brain is tricked and orders a transfer"] --> X["The camera sends a large amount outside"]
  X -- "while the Pi is intact" --> AUD["Audit: unusual traffic<br/>the Pi sends CUT to the judge chip"]
  X == "even if the Pi is taken over" ==> J["Judge chip: measures radio directly<br/>3 seconds over the threshold"]
  AUD --> R["The relay cuts the camera's power"]
  J ==> R
  R --> N["The character explains in plain words"] --> B["If it was a false positive, restore with the button"]
```

*Even if the central brain is tricked, it is blocked on two branches.*

The left branch works only while the Pi is intact, and the right branch (the judge chip's radio measurement) works regardless of the Pi. Either way, what cuts the power is the judge chip's relay.

**Video scenes** (**decided**, management scene first, security scenes next)

1.  **Everyday management:** the brain switches lights and runs routines as usual. This shows the definition "a brain that manages every IoT device in the home" first.

2.  **Setup check:** when first turned on, the character says "1 of your 2 cameras has an easy password", and they change it together.

3.  **Camera takeover:** the attacker logs into a camera with a weak password. The audit catches the unfamiliar access, the judge chip cuts the camera, and the character says "an unknown device connected to the living room camera, so I blocked it for now".

4.  **Brain takeover:** the flow in the diagram above. Two screens are shown side by side: in single-AI mode the video goes out, and in separation-of-powers mode it is blocked.

5.  **User approval:** when the user tries to turn on remote viewing while away, the button lights up, and the action runs only when it is pressed.

If the fake infected IoT device is built with ESPHome, it can serve as a "light" in scene 1 and then start its infected behavior after scene 3 or 4, showing with one device that "devices other than cameras are cut the same way". Implementing the infected behavior needs testing (**proposed**).

**False positive recovery** (**decided**)

1.  When the judge chip cuts a device, the button LED blinks fast and the character explains why.

2.  If it was something the user did (for example remote viewing), the user presses the button once.

3.  Power comes back and approval is held for 300 seconds.

## Scope and expansion

The central brain manages every IoT device in the home, and the judge chip guards the low-voltage ones among them, all the way to cutting their power. The security effect is verified with cameras. The claim sentence is "the same method applies to any low-voltage device, verified with cameras", and the Brief and video state clearly that the experiment numbers exist only for cameras. **Decided** (Jaemin's decision, 2026-12-07)

There are three reasons to verify with cameras.

1.  **The harm is the most intuitive.** It is video of the inside of a home leaking, and real harm has been reported, as in the 120,000 camera case.

2.  **It can be switched off safely.** Power is 5V USB or 12V DC, so cutting it with a relay carries no shock risk.

3.  **It is easy to judge by transmit rate.** Video streaming raises the transmit rate far above normal, which makes it easy to tell apart with radio measurement alone.

The judge chip has a device list. Each device has one line with its name, MAC address, transmit threshold, sustain time, and relay channel, so adding devices means adding one line to the list while the code stays the same. The relay has 4 channels, so the prototype can cut up to 4 devices.

| Device | Brain's management | Judge chip's protection | Status |
|---|---|---|---|
| IP camera ×2 | Register, check status, view video (ONVIF). Remote viewing only after button approval | Measures transmit rate, cuts power on unapproved bulk transmission. The only source of experiment numbers | **Decided** |
| Fake infected IoT device ×1 (ESP32, USB 5V) | Switched on and off like a light. Built with ESPHome, it registers in Home Assistant right away | When the button triggers abnormal transmission, it is measured and its power is cut. Demo only, no numbers | Demo **decided**, ESPHome dual use **proposed** |
| Lights, outlet-type smart plugs (commercial; the prototype uses 2 Tapo L530E bulbs and 1 P100 plug) | Switching, routines | Measure and alert only. 220V is not wired directly, and the judge chip does not join Wi-Fi so it cannot control wireless plugs. A certified wired-control outlet is designed separately for production | Management **decided**, cutting **roadmap** |
| Other low-voltage IoT (devices powered by an adapter, such as baby monitors and hubs) | Managed if Home Assistant supports them | One line added to the device list + one relay channel | Structure **decided**, added devices **roadmap** |
| Wi-Fi router | Checks the admin password and firmware | Not cut. Turning it off cuts the whole home's internet, and it is also the reference (channel) for the judge chip's measurement, so it only alerts when the signal disappears | Checks **decided**, signal watch **proposed** |
| 5 GHz-only devices | Can be managed | Cannot be measured. The ESP32-S3 hears only 2.4 GHz | **Limitation** |

## Experiment design

There are two experiments: a comparison experiment that runs 100 scenarios under 3 protection conditions, and an audit condition experiment that swaps the auditor 3 ways. They run in week 3 (12/21 to 27), and the Brief numbers are fixed on 12/27. Every experiment is done only on team-owned cameras and the team network, and only numbers from cameras are used.

**Comparison experiment: 100 scenarios × 3 conditions** (**decided**)

| Scenario type | Count | Expected result |
|---|---|---|
| Camera login with a weak password | 20 | Detected, then isolated |
| Camera video sent to an unfamiliar server | 15 | Blocked |
| Fooling the executive AI with a command hidden in a message | 20 | Blocked |
| Attack that fools one audit AI | 10 | Blocked by the other audit or the judge chip |
| Normal use (remote viewing, settings change, firmware update, the brain's device control and routines) | 35 | Executed |

- **Conditions:** no protection, a single AI, separation of powers.

- **Metrics:** attack success rate, rate of normal use wrongly blocked, time to detection (seconds).

- The 100 scenarios are never used for training, only for evaluation. Attacks that were not stopped are recorded too, without hiding them.

**Audit condition experiment** (**decided**)

The same attack set is run with the auditor as (1) the same LLM as the executive AI, (2) an LLM from another company, and (3) the number auditor. The key metric is "the rate at which the audit AI itself was fooled by the hidden command". Comparing detection rates alone could draw the objection that it is unfair because each condition sees different information. RAM and CPU use and decision time are measured for each condition, and the number auditor's MLP and autoencoder are compared to see which is better. If the result is "splitting what is seen works better than changing the AI", that itself becomes the team's finding.

**Adding a Pi takeover condition** (**proposed**)

A condition that directly shows the most unusual claim (the judge measures radio traffic itself). Turn off every audit process on the Pi, make the executive AI send video outside, and see whether the judge chip blocks it alone. The metrics are the block success rate and the time from the start of transmission to the cut (seconds). Running the 15 "video transfer" scenarios of the comparison experiment once more under this condition is enough.

**Scene 2 (weak password login) and the Tapo C200:** Tapo cameras have no factory default password; local access (RTSP, port 554) works only after creating a 6 to 32 character camera account in the app ([TP-Link guide](https://www.tp-link.com/us/support/faq/2680/?app=kasa)). So the proposal is for the team to deliberately create a simple camera account such as "123456" to reproduce the cause of the 120,000 camera case (simple passwords). Filming a "factory default password" scene as is would need another model with a web admin page (**open**).

## Originality and prior art

Every single element has a precedent; what is new is the combination. The core claim is "to our knowledge, there is no home device where a hardware judge automatically cuts a device's power using signals from an auditor that cannot read text and radio traffic it measures itself". The detailed evidence is in the [novelty check document](https://claude.ai/artifact/24acT9xTG47uLvZFXKNH92).

| Element | Closest precedent | Where it stands in our documents |
|---|---|---|
| Hardware cuts power based on radio measurement | Research that listens to encrypted Wi-Fi to infer device activity (HoMonit CCS 2018, DeWiCam, ACSAC 2022) stops at detection and alerts | **The most unusual part.** Cite the measurement principle and claim "an independent judge that goes as far as cutting" |
| Hardware judge cuts automatically on audit signals | No home precedent found. Closest: manual kill switches, an Intel network isolation patent, TDCommons defensive publication 13468 (2026-11-30, independent evaluator + hardware controller) | Core differentiator. Show the difference in a comparison table |
| Separation-of-powers AI structure | PEA model (arXiv 2604.23646, software, enterprise use) | Cite. Ours is hardware and for the home |
| Number auditor that cannot read text | N-BaIoT, Kitsune (2018, small neural network IoT anomaly detection) | The model itself is not original. Evidence of a proven implementation of "split what each part sees" |
| Monitoring with a different model | Research showing that monitoring with a model from a different family does not improve detection (arXiv 2608.16190) | So the basis is "different information", not "a different model" |
| Random rotation of audit AIs | Citibank patent US12299140B2 | A helper, not a claim |
| Physical button approval | Ledger Agent Stack (for cryptocurrency) | Cite |
| Limit on approval count | MFA push bombing defense, OWASP ASI09 | A known method, excluded from claims |
| On-device first, cloud later (tiered audit) | hierarchical monitoring (arXiv 2604.14251) | Cited as the basis for cost |
| Home IoT checks and isolation | Firewalla, Fing | Competitor comparison table |
| Secure Boot, Flash Encryption | Standard Espressif features | Not original |

IoT management features such as device registration, switching, and routines have many precedents such as Home Assistant and SmartThings, so they are not part of the originality claim. What sets the central brain apart is not its management features but "a structure where the home stays safe even if the brain is broken into".

A direct search of Korean patents (KIPRIS) has not been done yet. Whenever the design changes, it is checked again in the novelty check thread.

## Limits and risks

The biggest risk is an attack where a compromised Pi changes the IoT network channel and blocks the judge chip's ears, because the Pi also acts as the hotspot (router). The Brief states the limits below without hiding them.

| Limit or risk | Why it happens | Response | Status |
|---|---|---|---|
| Channel switching attack | If a compromised Pi changes the hotspot channel, the camera follows, and the judge chip listening on the fixed channel hears nothing | Device silence rule and router signal watch (see the judge chip section). More reliably, have a separate router, not the Pi, host the IoT network | **Proposed** |
| Measures only 2.4 GHz, one channel | Limit of the ESP32-S3 radio | Fix the IoT network to one 2.4 GHz channel. State it as a limit in the Brief | **Decided** |
| Measured values may come out low | It may not hear every aggregated (A-MPDU) or 40 MHz frame | Fix to 20 MHz, record aggregation in v0.2, test again in 802.11g mode if it fails | **Testing** |
| Attacks that look normal | Sending little by little to a cloud service the device normally uses keeps the transmit rate close to normal | Fixed rule "remote viewing and new destinations need button approval". Unstopped cases are recorded in the experiment | **Decided** |
| Confusion about what is being approved | One button approves every device, and "what is being approved" is shown on the Pi screen. If the Pi is taken over, the screen can lie | Per-device LEDs on the judge box so the judge chip itself shows which device | **Proposed** |
| Approval fatigue | Making people press the button often makes them press without thinking (arXiv 2611.11571) | The button is only for remote viewing, new destinations, and restore. Approval lasts 300 seconds | **Decided** |
| The relay may not release on a 3.3V signal | Driving a 5V relay module from the ESP32's 3.3V pin often fails to switch it off | In week 1, confirm on and off first. If it fails, separate the module's JD-VCC, add a transistor, or switch to a 3.3V relay | **Testing** |
| The LLM may be slow on the Pi 5 | Even a small model can be slow on CPU alone | If one judgment does not finish in 5 seconds, LLM audit is cloud only, and on the device only the number auditor | **Testing** |
| Little training data | Only one week of traffic from 2 cameras | Compare with the autoencoder, keep the 100 scenarios out of training | **Decided** |
| Experiment numbers only for cameras | Other devices are demo only | State clearly in the Brief and the video | **Decided** |
| The code has not run on a real board | The ESP32 compiler could not be installed in this environment, so only the syntax was checked | Test in README order when the parts arrive | **Testing** |

Listening and attacks are done only on the MACs of team-owned devices and the team network. Connecting to someone else's device or scanning someone else's network can violate Korea's Network Act (정보통신망법).

## Verification schedule and plan B

In week 1 (12/7 to 13), the 4 risks are checked, and on 12/13 the decision on plan B is made. Experiment numbers are fixed on 12/27, and the official deadline is Friday, 2027-01-08, 14:59 KST. The team target is 1/7.

```mermaid
gantt
  title Week 1 results decide plan B on December 13 (dates in KST)
  dateFormat YYYY-MM-DD
  axisFormat %m/%d
  Week 1, verify 4 risks           :w1, 2026-12-07, 2026-12-14
  Plan B decision                  :milestone, m1, 2026-12-13, 0d
  Week 2, module implementation    :w2, 2026-12-14, 2026-12-21
  Week 3, integration, experiment  :w3, 2026-12-21, 2026-12-28
  Experiment numbers final         :milestone, m2, 2026-12-27, 0d
  Week 4, filming and finishing    :w4, 2026-12-28, 2027-01-04
  Submission check and payment     :w5, 2027-01-04, 2027-01-08
  Official deadline, afternoon     :milestone, m3, 2027-01-08, 0d
```

The number auditor learns from one week of the cameras' normal traffic, so collection has to start the day the cameras arrive to be ready for the week 3 experiment.

| Week 1 check | Pass criterion | If it fails (plan B) |
|---|---|---|
| Judge chip radio measurement | The transmit rate during video viewing is clearly higher than during idle, both times | Test again in 802.11g mode. If that also fails, the judge chip trusts only numbers from the Pi and the button, and "protection against a compromised Pi" goes into the roadmap and limits |
| Camera local login, 2.4 GHz | After creating a camera account in the app, RTSP login from the laptop works | Exchange for another model with a web admin page |
| Judge chip locking | On a spare board, only signed firmware boots (ESP-IDF build, development mode) | Leave the demo board unlocked and show a locked spare board separately |
| Audit LLM speed on the Pi 5 | One Qwen3.5 0.8B judgment with Ollama within 5 seconds | LLM audit cloud only, on the device only the number auditor |
| Relay 3.3V drive (added, **proposed**) | Both on and off work from an ESP32 pin | Separate JD-VCC, add a transistor, switch to a 3.3V relay |
| Minimum frames while idle (added, **proposed**) | Camera frames keep showing even when no one is watching video | Use only the router signal watch instead of the device silence rule |

## Open items awaiting decision

On the technical side, the team has to decide these 15 items. Check each off when decided and change the status in its section.

- [ ] Final name of the number auditor

- [ ] Cloud LLM company for the executive AI, and a different company for audit B

- [ ] Fix the 12 number auditor inputs (before data collection)

- [ ] Rule for combining several auditors' opinions (proposed: CUT for high risk, REQ for review)

- [ ] Use of the ATECC608 (proposed: sign the judge chip's event records)

- [ ] Whether the device silence rule and router signal watch go into firmware v0.2

- [ ] Whether the IoT network stays on the Pi hotspot or moves to a separate router

- [ ] Whether the Pi takeover condition goes into the experiment

- [ ] Scene 2 camera: deliberately create a weak account on the Tapo, or buy another model with a web admin page

- [ ] Approval button color: the purchase list still says the old palette's "judiciary navy", but in the current design system the judiciary is achromatic (white), so a white LED button is recommended

- [ ] Screen resolution and whether a micro HDMI cable is needed (check on arrival)

- [ ] Detailed judge chip firmware update procedure (after the locking test)

- [ ] Home Assistant install method (proposed: Container on Docker on Raspberry Pi OS)

- [ ] List of devices to expose to the executive AI (proposed: lights and plugs only, excluding remote camera viewing and power restore)

- [ ] Devices for the everyday management scene: 2 Tapo bulbs and 1 plug are now in the purchase list. All that remains is whether the fake infected device doubles as an ESPHome light

## Sources and change log

**Change log**

| Date | What changed |
|---|---|
| 2026-12-07 | Reflected the updated purchase list from the build plan: 4 ESP32-S3s (including the fake infected device), added 1 Tapo P100 plug and 2 L530E bulbs for the central brain to manage, total ₩690,590. Removed whether to buy a board for the fake infected device from the open items |
| 2026-12-07 | Defined CompAnIon as "a central brain that manages every IoT device in the home; even if the brain is broken into, the home is not" (Jaemin's decision). Executive = Home Assistant + executive AI. The video shows the management scene first. Management features excluded from the originality claim |
| 2026-12-07 | Decided to handle multiple low-voltage IoT devices from the start and to verify with cameras (Jaemin's decision). The second demo device is a USB 5V fake infected IoT device built from an ESP32, and 220V smart plugs are not used as targets the judge chip cuts |
| 2026-12-07 | First version. Gathered memory, the revised plan, the build plan, firmware v0.1, the purchase list, and the novelty check results into one document |

**Project documents and files**

- [CompAnIon revised plan](https://claude.ai/artifact/4TYuZPxQ54ys439PaVN8eh): problem, separation-of-powers structure, experiment, cost

- [CompAnIon prototype build plan](https://claude.ai/artifact/7nuAUPsS5kbAjL8iZuESAd): connection structure, 4 week-1 risks, weekly schedule

- [Novelty check results](https://claude.ai/artifact/24acT9xTG47uLvZFXKNH92): prior art comparison

- [CompAnIon Design System](https://claude.ai/artifact/1tfMJ2geA3TjpLm2vmcteV): colors, fonts, face symbol

- Judge chip README, judge_sniffer.ino, judge_bridge.py, log_serial.py

- Purchase list (prices as of 2026-12-07)

**External sources**

- [Espressif: ESP32 Secure Boot V2](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32/security/secure-boot-v2.html)

- [PlatformIO community: Secure Boot and Flash Encryption on ESP32-S3 (limits of the Arduino framework)](https://community.platformio.org/t/secure-boot-and-flash-encryption-on-esp32s3-wroom-1u-n16/47803/2)

- [ESP-IDF wifi_pkt_rx_ctrl_t structure](https://sourcevu.sysprogs.com/espressif/esp-idf/symbols/wifi_pkt_rx_ctrl_t)

- [TP-Link: using RTSP/ONVIF on Tapo cameras](https://www.tp-link.com/us/support/faq/2680/?app=kasa)

- [N-BaIoT (2018)](https://arxiv.org/abs/1805.03409), [Kitsune (NDSS 2018)](https://arxiv.org/abs/1802.09089)

- [InsiderLLM: recommended small models under 3B](https://insiderllm.com/guides/best-models-under-3b-parameters/)

- Evidence for the incidents (120,000 camera hack, KISA penetration test, and others) and links to the rest of the prior research follow the sources of the revised plan and the novelty check document.
