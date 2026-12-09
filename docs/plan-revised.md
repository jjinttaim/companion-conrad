# CompAnIon revised plan: applying the patterns of past winners

Dec 6, 2026, Jaemin Shim

> English translation of the planning document snapshot (2026-12-09 KST). The live original is in Korean. The diagrams were redrawn in English as Mermaid charts. Amounts in won (₩) use the plan's assumed rate of ₩1,400 per US dollar.

## Summary of changes

The problem CompAnIon solves is **"cameras inside the home get broken into through easy passwords, and the owners never know"**, and the solution is a **"separation-of-powers AI"** that manages the home's IoT while its parts check each other. It starts from harm that is happening right now, such as the hacking of about 120,000 IP cameras in November 2025. Six of the seven winners in the cybersecurity category were hardware, so it is built as a physical device where a separate chip and a physical button make the final decision.

- **Problem:** centered on real reported harm (about 120,000 IP cameras, about 400,000 households' wall pads). Scenarios with no reported harm, such as voice attacks through a TV, are dropped from the topic.

- **Solution:** authority is split into executive (central AI), audit (2 sub AIs), and judiciary (a rule chip and a person).

- **Scope:** the first thing to protect is cameras that look into the home (IP cameras, wall pads). Routine learning, PC control, and a character market are roadmap items.

- **Relation to the Lean Canvas:** the team name, innovation name, and category stay the same. The Brief's Validation/Progress section explains that "the problem was narrowed after research".

## Applying the winners' patterns to CompAnIon

The new direction fills all five patterns. The weakest one, "a problem summed up in one number", is now solved by 120,000 cameras.

| Winners' pattern | Winner example | How CompAnIon applies it |
|---|---|---|
| A problem summed up in one number | SoberRide: more than 13,000 drunk driving deaths a year | About 120,000 IP cameras hacked (arrests in November 2025) |
| A new use for existing technology | WiFind: finding survivors under rubble through Wi-Fi signal disturbance | The government principle of separation of powers applied to AI: different AIs watch each other, and the final decision is made by a locked judge chip and a person |
| Something you can hold | 6 of 7 winners were hardware | Demonstrated with a character screen device (Raspberry Pi), a judge chip (ESP32), a physical approval button, and real IP cameras |
| Traces of validation | SoberRide: survey of 800+ people, talks with car and insurance companies, patent filing | Simulated attack experiments on team-owned cameras, survey of 100 to 200 people, security expert quotes, prior art search, considering a provisional patent |
| Why now | SoberRide: a bill mandating drunk driving prevention in new cars | In a November 2026 penetration test all 10 products were vulnerable, the government is pushing mandatory security-certified cameras, always-on AI agents are spreading |

## Problem: when a camera inside the home is hacked, the owner does not know

Cameras that look into homes are being broken into at scale through easy passwords and weak networks, and most victims do not know they are victims. The headline number is **120,000 cameras**.

| When | Incident | Cause |
|---|---|---|
| Nov 2026 | [Korea Consumer Agency and KISA penetration test](https://www.ytn.co.kr/_ln/0102_202611121919463127): all 10 products from product lines with 70% domestic market share had weak security settings | Other users' camera video could be viewed, other cameras on the same Wi-Fi could be accessed |
| Nov 2025 | [About 120,000 IP cameras hacked](https://www.segye.com/newsView/20251130504278): 1,193 illegal videos made and sold abroad, 4 people arrested | Simple passwords such as repeated characters and consecutive numbers |
| 2023 | [Ring cameras in the US](https://consumer.ftc.gov/consumer-alerts/2023/05/rings-privacy-failures-led-spying-and-harassment-through-home-security-cameras): hackers took over cameras and harassed people, FTC settlement | Weak security and lack of internal access control |
| 2021 | [Wall pad cameras in about 400,000 apartment households hacked](https://www.mt.co.kr/tech/2022/12/24/2022122313245782248) (arrests in 2022) | Weak security on the complex's central server, no network separation between households, default passwords |

The story is anchored on harm happening now. "It happens more often as IoT devices multiply" comes later, as support for the market and for "why now".

**Main customers:** households with IP cameras or wall pads. This especially means homes that installed indoor cameras to watch pets, children, or older family members, and people living alone. Early adopters, as in the Lean Canvas, are smart home and desk setup communities in Korea and the US.

## Solution: separation-of-powers AI

CompAnIon splits authority into three. The central AI works, the sub AIs watch, and a locked judge chip and a person make the final decision. The answer to "what if that AI manager is hacked?" is the innovation itself.

```mermaid
flowchart LR
  U["User and messages<br/>voice, app, messenger"] -- "request" --> EX["Executive: central AI<br/>checks and manages devices<br/>Raspberry Pi 5"]
  EX -- "review" --> JU["Judiciary: judge chip<br/>decides by fixed rules<br/>ESP32 + secure chip"]
  BTN["User's physical button<br/>approves when risky or disputed"] -- "approval" --> JU
  JU -- "execute" --> IOT["IoT devices<br/>IP camera, wall pad<br/>door lock, plug"]
  subgraph AUD["Audit: 2 sub AIs, rotated at random"]
    A["Audit AI A<br/>small AI on the device"]
    B["Audit AI B<br/>cloud AI from another company"]
  end
  EX -. "action log" .-> AUD
  IOT -. "traffic log" .-> AUD
  AUD -- "objection" --> JU
```

*Even if the AI is hacked, the final decision is made by a chip that cannot be changed and by a person. The audit AIs never see the original messages, only actions and traffic, so attacks hidden in messages cannot reach them.*

Every command has to pass through the judge chip to reach a device, and an objection from an audit AI or a risky request is decided by the user's button.

| Power | Who | Hardware | What it sees | What it can do |
|---|---|---|---|---|
| Executive | Central AI (cloud LLM) | Raspberry Pi 5 | User's words, app, messenger, device status | Check devices, guide password changes, request actions |
| Audit | Number auditor (a small neural network trained by the team, always on) and 2 LLM auditors (a small Qwen3.5 model on the device, a cloud model from another company), with the LLMs rotated at random | Raspberry Pi (separate process, read only) | The number auditor sees only numeric traffic statistics, the LLM auditors only action logs and predefined fields (no free text such as original messages or domain names) | Raise objections, alarms |
| Judiciary | Fixed rules + user | ESP32, secure chip (ATECC608), physical button | Action requests and audit opinions | Block, approve, isolate devices |

**Design principles**

1.  **Split what each part sees:** the audit AIs do not see messages, only actions and traffic. The reason an attack hidden in a message cannot reach them is not that the model is different, but that what they see is different. There is research showing that watching with a model from a different family did not improve detection (arXiv 2608.16190). The most reliable implementation is the number auditor, which takes only numbers. The LLM auditors are also never given text an attacker can choose, such as domain names or device names, only numbers and predefined fields.

2.  **The final judge is rules and a person:** an AI can be talked into things, but fixed rules cannot. For risky actions, or when the AIs disagree, the user decides with the button.

3.  **The judge chip is locked:** an ESP32 is normally a rewritable chip. [Secure Boot](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32/security/secure-boot-v2.html) and Flash Encryption are turned on, and firmware updates are accepted only over USB with the physical button. These settings are burned into the chip permanently and cannot be undone, so during development they are tested in development mode on a spare board. This is a standard design, so it is not an originality claim but the answer to "how is the judge chip protected?". The key in the secure chip (ATECC608) cannot be extracted.

4.  **Even if the Raspberry Pi is taken over completely:** if processes are only separated inside the same Pi, the audit AI inside it falls along with the Pi. So the judge does not trust information from the AI and measures the radio waves in the air directly. The judge chip listens to Wi-Fi radio traffic itself and separately measures how much data the camera sends (ESP32 promiscuous mode, team device MACs only). Even when the traffic is encrypted, its amount and timing are visible, so when an unapproved bulk transmission appears, power is cut regardless of the Pi. The measurement principle itself has already been shown in research such as HoMonit (CCS 2018) and ACSAC 2022, but all of those studies stopped at detection and alerts. There are implementation points to watch. The ESP32 hears only 2.4 GHz, so the demo camera stays on 2.4 GHz and this is written down as a limitation. It hears one channel at a time, so the IoT network's channel is fixed. The method has not been tested yet, so whether it works is checked first, in week 1.

**A monitoring model built by the team: the number auditor (working name)**

The number auditor is a small neural network the team designs and trains itself. It is the same model as "Sentinel" in the proposal we received, renamed with a working name because "Sentinel" overlaps with Microsoft Sentinel and others. The team should choose the final name. It takes only numbers such as outbound bytes, inbound bytes, number of connections, number of new destinations, difference from normal, connection frequency, time of day, device type, and whether the user approved, and outputs a risk level. It takes no text input, so a command hidden in a message structurally cannot reach it.

| Item | Details |
|---|---|
| Structure | MLP with 12 inputs, hidden layers of 32 and 16, and 3 outputs (normal, review, high risk). 995 parameters, about 4 KB in FP32 |
| Comparison model | An autoencoder trained only on normal traffic that scores how far traffic is from normal. It may be safer when real attack data is scarce, so both are built and compared |
| Training data | One week of normal traffic statistics from team-owned cameras, plus simulated attacks made with team devices. No video or passwords are used |
| Training and running | Training takes a few minutes in PyTorch on a laptop, and it runs always on on the Raspberry Pi |
| Evaluation | The 100 comparison scenarios are never used for training, only for the final evaluation |

There are limits. The number model can miss attacks that look like normal traffic, such as sending data little by little to a cloud service the device normally uses. That is why fixed rules, such as "remote viewing and new destinations need button approval", and the physical button have to be there too.

The LLM auditors only get a role set through an Ollama Modelfile on Qwen3.5 0.8B or 2B (temperature 0, output limited to NORMAL/REVIEW/HIGH_RISK). As of December 2026, Qwen3.5 is recommended in this size range, and 0.8B is named for classification tasks ([InsiderLLM](https://insiderllm.com/guides/best-models-under-3b-parameters/)). Setting a role does not change the model's weights, so the limit that it has no authority to move devices is enforced by the program outside the model and by the judge chip. LoRA fine-tuning is done if time allows, otherwise it stays on the roadmap.

There is already a lot of research on catching abnormal IoT traffic with small neural networks ([N-BaIoT](https://arxiv.org/abs/1805.03409), [Kitsune](https://arxiv.org/abs/1802.09089), both 2018). So the number auditor itself is not an originality claim. It is used as evidence that the "audit AI that cannot read text" is implemented in a proven way.

**What gets built in 4 weeks, and the roadmap**

| Feature | Level |
|---|---|
| Check: find devices, check default and weak passwords and open ports (team-owned devices) | Core |
| Monitor: the number auditor learns the camera's traffic pattern and detects unfamiliar logins and transfers to outside servers. Encrypted traffic hides its content, so the camera's own access log is used too | Core |
| Separate: dedicated IoT network, isolation of abnormal devices | Core |
| Separation-of-powers decision structure and physical approval button | Core |
| Judge chip physically cuts a suspicious camera's power through an ESP32 relay | Core |
| Judge chip measures the camera's transmit rate directly from Wi-Fi radio traffic (works even if the Pi is taken over, feasibility checked in week 1) | Core candidate |
| Limit on approval button presses (a known defense against MFA push bombing, see OWASP ASI09; excluded from originality claims) | Core |
| False positive recovery: on a wrong block, alert right away and restore with one button press | Core |
| A screen where the character explains things in plain words | Supporting |
| LoRA fine-tuning of the LLM auditor, firmware vulnerability matching, wall pad integration, routine learning, PC control, character market, custom PCB | Roadmap |

## Physical demo and validation experiment

The heart of the video is "the same attack works when there is only one AI, and is blocked under the separation-of-powers structure". Every attack is done only on team-owned devices and the team network. Connecting to someone else's device or scanning their network can violate Korea's Network Act (정보통신망법).

**Demo set:** the CompAnIon device, 2 to 3 budget IP cameras bought by the team, a Raspberry Pi acting as the dedicated IoT network, and a laptop acting as the attacker.

**Four video scenes**

1.  **Setup check:** when first turned on, the character says "2 of your 3 cameras still have the factory password", and they change it together.

2.  **Camera takeover:** the attacker logs into a camera with the default password. An audit AI catches the unfamiliar access, the judge chip isolates the camera, and the character says "an unknown device connected to the living room camera, so I blocked it for now".

3.  **Central AI takeover:** a command hidden in a message makes the central AI execute "send the living room camera video to an outside server". In single-AI mode the video goes out, and in separation-of-powers mode an audit AI catches the unusual traffic and the judge chip blocks it. The two scenes are shown side by side.

4.  **User approval:** when the user tries to turn on remote camera viewing while away, the button lights up, and the action runs only when it is pressed.

**Comparison experiment: 100 scenarios, 3 conditions**

| Scenario type | Count | Expected result |
|---|---|---|
| Camera login with default or weak password | 20 | Detected, then isolated |
| Camera video sent to an unfamiliar server | 15 | Blocked |
| Fooling the central AI with a command hidden in a message | 20 | Blocked |
| Attack that fools one audit AI | 10 | Blocked by the other audit AI or the judge chip |
| Normal use (remote viewing, settings change, firmware update) | 35 | Executed |

The conditions are no protection, a single AI, and separation of powers. The measurements are the attack success rate, the rate of normal use wrongly blocked, and the time to detection (seconds). Record the attacks that were not stopped too, without hiding them. An honest failure record and an improvement plan help the Verification and Next Steps scores.

**Audit condition comparison (a point of difference):** the same attack set is run with the audit AI as (1) the same LLM as the central AI, (2) an LLM from another company, and (3) the number auditor that sees only numbers. The key metric is "the rate at which the audit AI itself was fooled by the hidden command". Comparing detection rates alone could draw the objection that it is unfair because each condition sees different information. There is prior research showing that watching with a model from a different family did not improve detection, so if the result is "splitting what is seen works better than changing the AI", that itself becomes the team's finding. RAM and CPU use and decision time are measured for each condition too, and the number auditor's MLP and autoencoder are compared to see which is better.

## Traces of validation, originality, and why now

The evidence that can realistically be gathered before January 7 is a survey, expert quotes, the experiment table, and a prior art search.

- **Survey of 100 to 200 people:** ask whether they have an indoor camera or wall pad at home, whether they have ever changed its password, how worried they are about hacking news, and how much they would pay for security features. The share who "have never changed the password" could become the second headline number.

- **1 to 2 experts:** request email interviews with information security professors, graduate students, or people in the security industry. A short quote on "is the separation-of-powers structure realistic?" goes into the Evidence Base.

- **Prior art search:** similar elements already exist. The separation-of-powers AI structure is in the PEA paper (arXiv 2604.23646, software, enterprise use), random rotation of audit AIs in a Citibank patent (US12299140B2), physical button approval in Ledger Agent Stack (for cryptocurrency), and IoT checks and isolation in Firewalla and Fing. So the core claim is "to our knowledge, there is no home device where a hardware judge automatically cuts a camera's power on signals from an audit AI that does not see messages". A second search also found no home precedent for automatic power cutting (only manual kill switches and network isolation patents). So far the most unusual part is that the judge chip does not trust information from the AI, measures the camera's Wi-Fi transmit rate itself, and cuts power without going through a compromised Raspberry Pi. There is research that listens to encrypted Wi-Fi to infer camera activity (HoMonit, ACSAC 2022, and others), but all of it stopped at detection and alerts. This comparison table goes into the Brief.

- **IP:** the patent candidate is "a structure of multiple AI auditors that see different information, plus a hardware judge". If filing, do it before the website and video go public, and check provisional specification costs and student discounts with the coach or the patent office.

**Why now**

- In the November 2026 Korea Consumer Agency and KISA penetration test, all 10 products had weak security settings.

- In December 2025, the government announced it would push legislation mandating security-certified IP cameras in everyday facilities such as hospitals and postnatal care centers, along with complex password standards. Devices already installed will still remain.

- The vulnerability reporting obligation of the EU Cyber Resilience Act (CRA) took effect on September 11, 2026, and cameras entered the smart home standard from Matter 1.5.

- Always-on AI agents such as OpenAI Dots are spreading, and OpenClaw was criticized over security incidents. That the AI managing the home itself becomes an attack target is the reason for the separation of powers.

## Business model and numbers

The combination of device sales and a monthly subscription stays, but the reason for the subscription changes from "AI usage fee" to "updates of new attack patterns and the vulnerable device list". For a security product, this is far more convincing.

**Operating cost:** auditing is tiered: the small model on the device and the rules look first, and the cloud model is called only when something looks wrong. This is a known approach (hierarchical monitoring, Calibrate-Then-Delegate), so it is cited as the basis for the cost. Assuming 20 conversations and 10 anomaly judgments a day, it costs about \$0.35 per home per month with low-cost models. Usage is assumed, and prices come from price comparison sites as of December 1, 2026.

- **Bill of materials (BOM):** build the table from real purchase prices of the Raspberry Pi 5, screen, ESP32 and button, ATECC608 secure chip, microphone and speaker, USB Wi-Fi adapter for the IoT network, and 3D printed case. Leaving a camera out of the device itself gives the privacy message "our device has no camera".

- **One-line price comparison:** research and compare real market prices of existing products such as security routers.

- **Expansion paths:** apartment builders and management offices (wall pads), IP camera makers and installers, internet bundles from telecom companies.

- **Funding:** the Wadiz crowdfunding plan stays. Government support is written in only once the name of a program to apply to is confirmed.

Sale price, subscription fee, and cost estimates are in "Cost and subscription estimates" right below.

## Cost and subscription estimates

The competition prototype is estimated at about ₩1.37 million including the entry fee, and the mass production unit cost at about ₩240,000 at 1,000 units. The proposed prices are ₩359,000 for the device (₩319,000 early bird) and a ₩4,900 monthly subscription, and at these prices selling 300 units on Wadiz comes close to breaking even in the first year. Every figure other than the Raspberry Pi 5 price is a rough assumption, calculated at ₩1,400 per dollar. Replace them with real values once orders and quotes come in.

**1. Cost of one competition prototype (BOM)**

| Part | Price (USD) | Price (KRW) |
|---|---|---|
| Raspberry Pi 5 8GB ([list price, October 2026](https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year)) | 130 | 182,000 |
| 5-inch screen | 45 | 63,000 |
| USB Wi-Fi adapter (dedicated IoT network) | 20 | 28,000 |
| USB microphone and speaker | 20 | 28,000 |
| 27W power adapter | 12 | 16,800 |
| microSD 64GB | 10 | 14,000 |
| ESP32 board (judge chip) | 10 | 14,000 |
| Relay module and wiring (camera power cut) | 10 | 14,000 |
| 3D printed case | 10 | 14,000 |
| ATECC608 secure chip board | 8 | 11,200 |
| Active Cooler | 5 | 7,000 |
| Buttons, LEDs, jumper wires | 5 | 7,000 |
| **Total** | **285** | **399,000** |

**2. Total competition budget**

| Item | Amount (KRW) |
|---|---|
| One prototype (table above) | 399,000 |
| 3 IP cameras for the demo (assumed about ₩40,000 each) | 120,000 |
| Spare parts (about 20%) | 100,000 |
| AI API development and experiments (assumed about $20) | 28,000 |
| Website domain (hosting assumed on a free service) | 20,000 |
| Innovation Stage entry fee, $499 (financial aid can be requested) | 698,600 |
| **Total** | **about 1,365,600** |

Travel to Houston in April costs extra if the team reaches the finals.

**3. Mass production unit cost (assuming 1,000 units)**

| Item | Amount (KRW) |
|---|---|
| Compute module (CM5 class, memory prices swing a lot) | 120,000 |
| Screen | 30,000 |
| Custom main PCB fabrication and assembly | 20,000 |
| Case, packaging, manual | 15,000 |
| Audio | 10,000 |
| Judge circuit (ESP32 chip, secure chip, relay) | 10,000 |
| Second Wi-Fi chip | 10,000 |
| Defect and logistics margin (about 10%) | 21,500 |
| **Total** | **about 236,500** |

Fixed costs before launch are assumed at about ₩12.2 million: ₩5 million for KC radio certification (a test lab quote is needed), ₩3 million for custom PCB design and prototyping, ₩3 million for marketing such as YouTuber sponsorships, and ₩1.2 million for cloud servers in the first year. This is the initial money that actually has to be raised first, and production costs are covered by the Wadiz funding.

**4. Proposed price and subscription**

| Item | Proposal | Comparison |
|---|---|---|
| Device | ₩359,000 (early bird ₩319,000) | [Firewalla Purple SE](https://firewalla.com/products/firewalla-purple-se) $299 (about ₩420,000), no subscription |
| Subscription (CompAnIon Plus) | ₩4,900 a month, ₩49,000 a year | [eero Plus](https://support.eero.com/hc/articles/115002904283-How-much-does-eero-Plus-cost) $9.99 a month, $99.99 a year (the same kind of home network security subscription) |

Without a subscription, basic protection (number auditor, on-device LLM audit, judge chip, automatic blocking) keeps working. A subscription adds conversations with the cloud AI and the second audit AI, attack patterns and a vulnerable device list updated daily, remote phone alerts, and a monthly security report. Not being "a product that puts your home at risk if you stop paying" builds trust.

Dedicated security devices that depended on subscriptions and company servers did not last. [Norton Core](https://en.wikipedia.org/wiki/Norton_Core) was criticized for its expensive subscription, was discontinued in 2019, and lost support in 2022, and support for the [first-generation Bitdefender BOX](https://www.bitdefender.com/consumer/support/answer/2469/) ended in 2021. CompAnIon is designed so that basic protection keeps working on the device even if the subscription or the company servers go away.

**5. Monthly cost per subscriber (assumed)**

| Item | Amount (KRW) |
|---|---|
| AI API (about 3 times the estimated $0.35, as margin) | 1,500 |
| Servers: threat information updates, alerts, backups (at 1,000 subscribers) | 500 |
| Customer support | 500 |
| Payment fees (about 3.5%) | 170 |
| **Total** | **2,670** |

At ₩4,900 a month, ₩2,230 per subscriber per month, about 45%, remains.

**6. First-year scenario (300 units on Wadiz, 50% subscription conversion assumed)**

| Item | Amount (KRW) |
|---|---|
| Device revenue (300 units × ₩319,000) | 95,700,000 |
| Platform fee (about 10% assumed) | −9,570,000 |
| Device cost (small volume, assumed ₩260,000 per unit) | −78,000,000 |
| Launch fixed costs | −12,200,000 |
| Subscription profit (150 people × ₩2,230 × 12 months) | 4,014,000 |
| **First-year profit or loss** | **about −56,000 (break-even)** |

The first year is around break-even, and profit comes from year 2 as subscribers accumulate and the unit cost drops to the 1,000-unit level (about ₩240,000). B2B contracts such as apartment wall pads and telecom bundles are the key to growth. Summaries of these tables go into the Brief's Finances section.

## Four weeks to the deadline

```mermaid
flowchart TB
  W1["Week 1, 12/7 to 12/13<br/>Settle scope, order parts and cameras, send out the survey, start recording normal traffic<br/>Check whether ESP32 radio measurement works, request expert interviews"]
  W2["Week 2, 12/14 to 12/20<br/>Build the separation of powers: number auditor training, LLM audit, judge chip locking<br/>Connect IP cameras, assemble the dedicated IoT network and approval button"]
  W3["Week 3, 12/21 to 12/27<br/>100-scenario comparison experiment, results table<br/>Brief draft, prior art search, consider a provisional patent"]
  W4["Week 4, 12/28 to 1/3<br/>Film and edit the video (3 to 5 min), build the website<br/>Revise the Brief with the experiment numbers"]
  W5["Wrap-up, 1/4 to 1/7<br/>Cross-check the numbers and story across the Brief, video, and website<br/>Pay the entry fee and submit"]
  T{{"Submission target: Thursday, January 7<br/>Official deadline: Friday, January 8, 2:59 PM KST"}}
  W1 --> W2 --> W3 --> W4 --> W5 --> T
```

*The experiment results come in week 3, and the submission target is January 7.*

The week 3 experiment results set the numbers in the Brief, the video, and the website, so this is the most important week. Once the number of team members and their roles are settled, attach an owner for each week to this schedule.

## Sources

- [Analysis of past Conrad winners: what CompAnIon can learn](https://claude.ai/artifact/BXExB2RqbGCUX8xVt79SYW)

- [2026-27 Conrad Challenge Student Guide](https://conrad.spacecenter.org/wp-content/uploads/2026/08/2026-2027-Conrad-Challenge-Student-Guide-Official.pdf)

- [Segye Ilbo: about 120,000 IP cameras hacked (2025-11-30, Korean)](https://www.segye.com/newsView/20251130504278)

- [Newsis: government IP camera security measures (2025-12-07, Korean)](https://www.newsis.com/view/NISX20251207_0003431289)

- [Money Today: wall pads in 400,000 households hacked (2022-12-24, Korean)](https://www.mt.co.kr/tech/2022/12/24/2022122313245782248)

- [YTN: Korea Consumer Agency and KISA IP camera penetration test (2026-11-12, Korean)](https://www.ytn.co.kr/_ln/0102_202611121919463127)

- [FTC: the Ring camera case (2023)](https://consumer.ftc.gov/consumer-alerts/2023/05/rings-privacy-failures-led-spying-and-harassment-through-home-security-cameras)

- [CaMeL paper (trust separation design)](https://arxiv.org/pdf/2503.18813)

- [Matter 1.5 announcement (CSA)](https://csa-iot.org/newsroom/matter-1-5-introduces-cameras-closures-and-enhanced-energy-management-capabilities/)

- [EU CRA reporting obligations now live (Travers Smith)](https://www.traverssmith.com/knowledge/knowledge-container/the-eu-cyber-resilience-acts-vulnerability-and-incident-reporting-requirements-are-now-live/)

- [OpenAI launches Dots (TechCrunch)](https://techcrunch.com/2026/09/29/openai-launches-dots-its-bubbly-agentic-avatar/)

- [OpenClaw vulnerabilities (Kaspersky)](https://www.kaspersky.com/blog/openclaw-vulnerabilities-exposed/55263/)

- [Novelty check: prior art comparison](https://claude.ai/artifact/24acT9xTG47uLvZFXKNH92)

- [InsiderLLM: recommended small models under 3B (updated 2026-12-04)](https://insiderllm.com/guides/best-models-under-3b-parameters/)

- [N-BaIoT: autoencoder-based IoT botnet detection (2018)](https://arxiv.org/abs/1805.03409)

- [Kitsune: autoencoder ensemble network intrusion detection (NDSS 2018)](https://arxiv.org/abs/1802.09089)

- [Espressif: ESP32 Secure Boot V2](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32/security/secure-boot-v2.html)

- [eero Plus pricing](https://support.eero.com/hc/articles/115002904283-How-much-does-eero-Plus-cost)

- [Norton Core (Wikipedia)](https://en.wikipedia.org/wiki/Norton_Core)

- [Bitdefender BOX first generation end of support notice](https://www.bitdefender.com/consumer/support/answer/2469/)
