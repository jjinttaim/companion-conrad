# CompAnIon prototype build plan

Dec 7, 2026, Jaemin Shim

> English translation of the planning document snapshot (2026-12-09 KST). The live original is in Korean. The diagrams were redrawn in English as Mermaid charts.

## Summary

The goal is one demo set where the 4 video scenes actually work, plus results from the 100-scenario experiment, by Thursday, January 7. The official deadline is Friday, January 8, 2027, 14:59 KST, which leaves about 4 weeks.

- **What to build:** the CompAnIon main unit (Raspberry Pi 5 + screen + button), the locked judge chip (ESP32 + relay + ATECC608), 2 to 3 team-owned IP cameras, and a laptop playing the attacker.

- **Principle 1, the most unusual and most uncertain part first:** the judge chip measuring how much a camera transmits from Wi-Fi radio traffic and cutting its power is tested first, in week 1. If it does not work, plan B starts in week 2.

- **Principle 2, the judge does not trust the Pi:** the Pi and the ESP32 are connected only by a USB cable, and the decision to cut power is made by fixed rules inside the ESP32 and by the button.

- **Principle 3, experiment numbers come first:** the week 3 experiment results set the numbers in the Brief, the video, and the website, so the week 3 schedule is not shortened.

**Scope:** at its core, CompAnIon is a central brain (the executive AI) that manages every IoT device in the home, and the separation of powers is what protects the home even if that brain is taken over. The brain manages lights, plugs, and cameras through Home Assistant on the Pi 5, and the judge chip guards several Wi-Fi IoT devices (up to 8; low-voltage devices are cut through a 4-channel relay) with a threshold for each device. The first demo scene shows the brain managing smart bulbs and plugs from phrases like "turn off the lights" and "away mode". The numerical proof (100 scenarios) is done with the camera, where the harm is greatest. For devices other than cameras, one fake infected IoT device built from an ESP32 only shows the scene "it is blocked the same way". The Brief keeps the tested camera results separate from "supported by design".

## System overview

```mermaid
flowchart LR
  subgraph PI["CompAnIon main unit (Raspberry Pi 5)"]
    EX["Executive AI (central brain)<br/>Home Assistant + LLM<br/>manages lights, plugs, cameras"]
    NA["Number auditor<br/>takes only 12 numbers<br/>cannot read text, always on"]
    LA["2 audit LLMs<br/>small Qwen3.5 on the device<br/>cloud model from another company"]
    SC["Character screen<br/>5-inch screen, speaker<br/>alerts in plain words"]
  end
  JC["Locked judge chip<br/>ESP32-S3, Secure Boot<br/>fixed rules<br/>ATECC608 signing key<br/>user approval button"]
  RL["Relay<br/>cuts and reconnects<br/>low-voltage devices only"]
  IOT["IoT devices in the home<br/>2 cameras, bulb, plug<br/>fake infected device, all 2.4 GHz"]
  ATK["Attacker laptop<br/>attacks team devices only"]
  PI -- "USB cable<br/>requests and opinions" --> JC
  JC -- "cut signal" --> RL
  RL -- "power cut" --> IOT
  ATK -- "attack" --> IOT
  IOT <-- "IoT Wi-Fi<br/>traffic stats to the Pi" --> PI
  IOT -. "transmit rate measured from radio" .-> JC
```

*The brain manages the house, and the judge chip cuts device power without going through the brain.*

The Pi and the judge chip are joined only by one USB cable, and the judge chip measures each camera's Wi-Fi transmit rate itself, separately from the numbers the Pi sends. So even if the Pi is taken over completely, the judge chip can cut the camera's power with the relay when an unapproved bulk transmission appears. The judge chip does not talk to the Pi over Wi-Fi because its listening channel has to stay fixed, and to remove one attack path.

## 4 risks to verify first in week 1

Each of these four gets a "works / does not work" answer by Sunday, December 13. If one does not work, switch right away to its plan B on the right. The other features use known methods, so their risk of failure is low.

| Risk | Week 1 test | Pass criterion | If it fails (plan B) |
|---|---|---|---|
| Judge chip radio measurement | Put the ESP32 in promiscuous mode and sum the data frame lengths for the camera's MAC every second. Compare while turning the camera's live view on and off | A clear difference in transmit rate between streaming and idle shows on screen | The judge chip trusts only the numbers from the Pi and the button, and "protection against a compromised Pi" goes into the roadmap and limitations |
| Choosing the camera | Check that the purchased camera allows local login with its default password (web page or RTSP) and that it is 2.4 GHz | Local login from the laptop works, connected on 2.4 GHz | Exchange for another model. A cloud-only camera with no local login cannot film scene 2 |
| Locking the judge chip | Test Secure Boot and Flash Encryption in development mode on a spare ESP32 | Only signed firmware boots, unsigned firmware is rejected | Leave the demo board unlocked and show a locked spare board separately |
| Audit LLM speed on the Pi 5 | Run Qwen3.5 0.8B with Ollama and time one judgment | One judgment within 5 seconds | LLM audit uses cloud models only, and on the device only the number auditor stays always on |

Radio measurement has two built-in limits. The ESP32 hears only 2.4 GHz, and only one channel at a time, so the IoT network's channel is fixed. Measurement is limited to the MACs of team devices.

## Weekly schedule

```mermaid
gantt
  title The submission numbers are set only after the week 3 experiment (dates in KST)
  dateFormat YYYY-MM-DD
  axisFormat %b %d
  Week 1 ordering and risk checks      :w1, 2026-12-07, 2026-12-14
  Collect normal camera traffic        :cam, 2026-12-10, 2026-12-19
  Plan B decision                      :milestone, m1, 2026-12-13, 0d
  Week 2 module implementation         :w2, 2026-12-14, 2026-12-21
  Week 3 integration and experiment    :w3, 2026-12-21, 2026-12-28
  Experiment numbers final             :milestone, m2, 2026-12-27, 0d
  Week 4 filming and finishing         :w4, 2026-12-28, 2027-01-04
  Submission check, team target 1/7    :w5, 2027-01-04, 2027-01-08
  Official deadline, afternoon Jan 8   :milestone, m3, 2027-01-08, 0d
```

The number auditor learns from one week of the team cameras' normal traffic, so collection has to start the day the cameras arrive to be ready for the week 3 experiment.

- **Week 1 (12/7 to 12/13):** order parts, test the 4 risks, install the cameras and start collecting, install Home Assistant (Container method) on the Pi and connect the smart bulbs and plug. On the 13th, decide whether radio measurement stays at the core or plan B takes over.

- **Week 2 (12/14 to 12/20):** run the judge chip firmware, number auditor training, executive AI, and audit LLM, each on its own. The list of 100 simulated attack scenarios is also finished this week.

- **Week 3 (12/21 to 12/27):** join the modules into one and run the experiment under 3 conditions (no protection, a single AI, separation of powers) and 3 audit conditions. On the 27th, fix the numbers that go into the Brief.

- **Week 4 (12/28 to 1/3):** film the 4 video scenes, finish the character screen and case, take product photos for the website.

- **Final stretch (1/4 to 1/7):** check the submission and pay the entry fee. The official deadline is Friday, January 8, 14:59 KST.

## Parts to order today

Ordering the week 1 test parts today means they arrive within 2 to 3 days from Korean online stores (Devicemart, Eleparts, ICbanq, and others). Prices are assumptions taken from the cost table in the [revised plan](https://claude.ai/artifact/4TYuZPxQ54ys439PaVN8eh), so replace them with the real cart totals.

| Priority | Part | Qty | What to look for | Used for |
|---|---|---|---|---|
| 1 | ESP32-S3 development board | 4 | Secure Boot V2 support (the S3 has it). Judge chip, locking practice, fake infected IoT device, spare | Judge chip |
| 1 | Budget IP camera | 2 to 3 | 2.4 GHz Wi-Fi, local login with the default password (web page or RTSP), powered by 5V USB or a 12V DC adapter | Attack target, data collection |
| 1 | Raspberry Pi 5 8GB + 27W power supply + Active Cooler + 64GB microSD | 1 | Official power adapter | Executive, audit |
| 1 | Relay module, 2 to 4 channels | 1 | 5V drive, built-in optocoupler. Cuts only the camera's low-voltage DC side | Power cut |
| 2 | ATECC608 secure chip board | 1 | I2C, 3.3V | Judge chip signing key |
| 2 | Large button with built-in LED, LEDs, jumper wires, breadboard | 2 to 3 each | Button 30 mm or larger, easy to press | User approval |
| 2 | 5-inch screen | 1 | Pi 5 compatible, 800×480 or higher | Character screen |
| 2 | USB microphone and speaker | 1 | Recognized by the Pi without drivers | Character voice |
| 3 | USB Wi-Fi adapter | 1 | Chipset with AP mode support. Can be skipped if the Pi's built-in Wi-Fi hosts the IoT network | Dedicated IoT network |
| 3 | 3D printed case | 1 | First check whether the school 3D printer is available | Main unit exterior |

Priority 1 is needed right away for the week 1 tests, priority 2 before week 2 assembly, and priority 3 only before week 3.

## Roles and safety

Claude writes the code and the guides, and the team assembles, measures, and films the real thing. The team has to read, change, and understand the code itself to answer the judges' questions.

| Task | What Claude makes | What the team does |
|---|---|---|
| Judge chip | ESP32 firmware (radio measurement, fixed rules, button, relay, USB link with the Pi), a guide to the locking steps | Wiring, uploading, locking a spare board |
| Number auditor | Traffic statistics collection script, training code (MLP and autoencoder), Pi runtime code | Collect one week of normal camera traffic, run simulated attacks, train |
| Executive AI | Home Assistant install guide and API connection (light, plug, camera control), device checks (weak passwords, open ports), LLM tool connection, routing dangerous commands through judge chip approval | Get API keys, write conversation scenarios |
| Audit LLM | Ollama Modelfile, input format (numbers and predefined fields only) | Measure speed on the Pi |
| Screen | Character face and alert screens (design system Device theme) | Settle the character's final name and expressions |
| Experiment | Runner for the 100 scenarios with automatic result tables | Run the experiment, record failures, interpret |
| Case | Dimension notes | 3D modeling and printing |

**Safety and law:**

- The relay cuts only the low-voltage DC side of the camera adapter (5V USB, 12V DC). The 220V outlet side is never touched.

- Attacks, scans, and radio measurement are done only on team-owned devices and the team network. Connecting to someone else's device or scanning someone else's network can violate Korea's Network Act (정보통신망법).

- eFuse settings (Secure Boot, Flash Encryption) cannot be undone, so they are done on a spare board first, not the demo board.

**AI use disclosure:** the Lean Canvas pledge says "Limited AI was used". It is safest to state in one line, in the Brief's Validation/Progress or References, that Claude was used to write code.

## For the team to decide

- [ ] Whether parts have already been ordered, and what was bought

- [ ] Number of team members and what each can do (Python, Arduino/ESP32, soldering, 3D modeling, video)

- [ ] Prototype budget limit (about ₩1.37 million estimated in the plan, entry fee included)

- [ ] Whether the school's 3D printer and soldering equipment are available

- [ ] The cloud LLM company for the executive AI, and a different company for audit B
