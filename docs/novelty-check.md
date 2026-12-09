# CompAnIon prior art and novelty check

Dec 6, 2026, Jaemin Shim

> English translation of the planning document snapshot (2026-12-09 KST). The live original is in Korean. "Sentinel" in the 4th check is the old name of what is now called the number auditor.

## One-line conclusion

Every element already exists. Firewalla and Fing did home IoT checks and isolation first, the April 2026 PEA paper did "separation-of-powers AI", a Citibank patent did rotation of monitoring models, and Ledger did physical button approval. However, the exact combination **"a structure where, to protect cameras inside the home, a communication-auditing AI and a hardware judge check an LLM manager on one low-cost home device"** was not found within this search. So the Brief should not say "first". It is safer to include a prior art comparison table and claim "we are the first to bring together, in one device in the home, pieces that others solved separately".

## Overlap by element

| Plan element | Overlap | Closest prior art | Difference from CompAnIon |
|---|---|---|---|
| Home IoT checks (weak passwords, open ports), monitoring, isolation | High | Firewalla (automatic isolation of new devices, AI alarm explanations from 2026-07), Fing (network and router security checks), Bitdefender BOX (vulnerability scans), eero Plus, ASUS AiProtection, KISA's free IoT vulnerability check | Existing products do not deal with the case where the AI manager itself is hacked |
| Separation of powers (separating proposal, decision, execution) | Medium to high | PEA model (arXiv 2604.23646, 2026-04): explicitly calls Policy, Authorization, Execution "separation of powers", human approval, multiple LLMs | PEA is software only, for enterprise work (email, finance). No hardware judge, no home IoT |
| 〃 | Medium | AgentCity (arXiv 2604.07007): legislative, executive, and adjudicative powers in a blockchain agent economy / AuthorityLens (2609.32378) / CaMeL (2025) | Completely different domain |
| 〃 (patent side) | High | TDCommons defensive publication 13468 (2026-11-30): independent evaluator, where the evaluator can be an AI, a person, or a hardware controller, multi-model evaluation, check right before execution | Makes a broad structural patent difficult |
| Audit AI: different models, random rotation | High | Citibank US12299140B2 (granted 2025): shuffle, rotate, and randomly switch monitoring models / Citibank US12450494B1: verifying agent actions with generative AI / Gartner "Guardian agents" | Random rotation itself is already patented |
| Audit AI: sees actions, not messages | Medium | Meta LlamaFirewall AlignmentCheck (monitors action trajectories), trusted monitoring research in AI control | These look only at LLM actions. Looking at IoT network traffic too is CompAnIon's side |
| Judiciary: fixed-rule chip + physical button | Medium | Ledger Agent Stack (2026-07): "AI proposes, hardware enforces", risky actions require a button on the device / arXiv 2611.11571: deterministic policy enforcement + human approval | Ledger is only for cryptocurrency signing. No case of using it for physical isolation of home IoT was found |
| Security research on home LLM agents | Medium | PromptShield Home (2608.05495), research evaluating prompt injection in home IoT assistants, edge agent IoT attack surface (2602.22525) | Mostly detection and defense software, not physical devices |
| Desktop character device form | High (form only) | Razer AVA, OpenAI Dots | No case of giving one a security management role was found |

## Two weaknesses to watch

1.  **The argument "it is safe because the model is from another company" is weak.** An August 2026 study (arXiv 2608.16190) reported that building a monitoring team from models of different families did not improve detection when their skill was the same. If the judges press on this logic, it is hard to defend. Move the core argument to "it sees different information (only traffic)".

2.  **Human approval can be broken through "approval fatigue".** arXiv 2611.11571 points out that an attacker can repeat approval requests until a person presses out of habit, and that fixed rules such as a limit on approvals are needed.

## Ideas for differentiation

- **Add one condition to the experiment:** compare same-model audit / other-company model audit / traffic-only audit. A finding of the team's own, such as "changing what is seen worked better than changing the model", is itself evidence of originality.

- **Have the judge chip cut "physically":** Ledger only blocks signatures, and Firewalla blocks in software. If the ESP32 cuts the power of the dedicated IoT router or the camera with a relay, it becomes a scene no other product has: "even if every AI is hacked, the camera is physically switched off".

- **Build the approval fatigue defense into the design:** a daily limit on button approvals, automatic rejection of repeated identical requests, a long press for higher risk levels, and so on. This is a gap left by existing research, so it works well as a differentiator.

- **Keep random rotation as a supporting feature:** it is already in the Citibank patent, so take it out of the center of the innovation and out of the core of any patent claim.

- **Use lessons from a market where products were discontinued:** Norton Core (discontinued 2019), Bitdefender BOX (v1 support ended 2021, BOX 2 also discontinued), CUJO's exit from its consumer business. A structure that required replacing the router and a weak reason to subscribe are named as the causes. Writing in the Brief's market analysis that CompAnIon is a device that sits beside the existing router, and that its subscription is for "updates of new attack patterns", makes it more convincing.

- **Keep a patent narrow:** if filing, narrow it to a specific combination such as "home IoT + audit AI that sees only traffic + hardware physical isolation + approval limit", and check with a patent attorney or the coach.

## Example sentence for the Brief

> Existing home security appliances (Firewalla, Fing) protect devices but trust their own software. Research architectures (PEA, CaMeL) separate AI powers but stay in software for enterprises. Ledger uses hardware approval but only for crypto. CompAnIon is, to our knowledge, the first to combine these into one low-cost home device that protects indoor cameras even if its own AI is compromised.

Be sure to keep "to our knowledge".

## Limits of this search

- It relies mainly on keyword searches of the web, arXiv, and Google Patents. KIPRIS (Korean patents) could not be searched directly. It would help for the team to search KIPRIS once with "인공지능 감시 IoT 하드웨어 승인" (AI monitoring IoT hardware approval) and "다중 인공지능 상호 검증" (multi-AI mutual verification).

- Patents were read mainly through their abstracts and descriptions; the full claims were not checked.

## 2nd check: revised plan (12/6)

The five changes in the plan and the narrowed claim were checked again. No new major overlap appeared. However, the approval limit and tiered local + cloud auditing are known methods, so they should be used as evidence of "borrowing proven methods", not as originality.

| What changed | Overlap | Prior art | Assessment |
|---|---|---|---|
| The audit AI sees only traffic and action logs (information separation) | Medium | LlamaFirewall AlignmentCheck (action trajectory monitoring), PEA's independent output gate, network anomaly detection such as Firewalla | No case of combining LLM action auditing and IoT traffic auditing in one auditor was found. The claim needs to be backed by the team's experiment results |
| Comparison experiment: same model / different model / traffic-only audit | Low | arXiv 2608.16190 compared only model families, with no information separation condition | The experiment design itself is a contribution. Either result can be used |
| Cutting a suspicious camera's power with an ESP32 relay | Low to medium | Blaze article (2026-11-27): manual kill switch using breakers and remote-control outlets / Intel patent US20070005987A1: network isolation and forced low power for infected devices (not a power cut) / software isolation in security routers | No home case found where a hardware judge automatically cuts power when an attack is detected. Worth using as a differentiator. But the relay itself is a common part, so the differentiator is the configuration: "who cuts, and when" |
| Limit on approval button presses | Medium to high | MFA push bombing defenses (Microsoft number matching, Okta suspicious push handling), OWASP ASI09 and "approval-budget rate-limiting" (2026, AI agents), the approval budget in arXiv 2611.11571 | The concept is already known. The only difference is that "it is built into an ESP32 the AI cannot change". Leave it out of the originality claim and present it, with sources, as a defense against a known attack |
| Audit A is a small local model + rules on the Pi, audit B calls the cloud only when something looks wrong | Medium to high | Hierarchical monitoring (FAR.AI, 2025-03: a cheap monitor calls an expensive one when unsure), Calibrate-Then-Delegate (arXiv 2604.14251), research on mapping multi-agent systems across cloud, edge, and IoT (arXiv 2610.28702) | Tiered monitoring is a known method. Citing these studies as the basis for cost and speed actually makes the case more convincing |
| Narrowed claim: one low-cost home IoT device + a hardware judge | — | Same as the 1st search | The exact combination is still not found. Keeping the phrase "to our knowledge" is enough |

**Further suggestions**

- Make the core of the originality sentence "a hardware judge automatically cuts the camera's power on signals from an information-separated audit". The approval limit and tiered auditing can sit beneath it as supporting evidence.

- Write into the design the risk that a false positive switches off a camera watching a child or a pet. For example, a flow where the character alerts right after a cut and the button restores it immediately answers that judges' question.

- Showing in the demo video the moment the relay "clicks" off and the camera light goes out makes the difference from software isolation obvious at a glance.

**2nd check sources:** [Blaze smart home kill switch](https://www.theblaze.com/tech/smart-home-cyberattack-killswitch), [Intel US20070005987A1](https://patents.google.com/patent/US20070005987A1/en), [Microsoft number matching (BleepingComputer)](https://www.bleepingcomputer.com/news/microsoft/microsoft-enforces-number-matching-to-fight-mfa-fatigue-attacks/?web_view=true), [Okta suspicious push handling](https://sec.okta.com/pushfatigueworkflows), [Approval-budget rate-limiting (Zealynx)](https://www.zealynx.io/glossary/approval-budget-rate-limiting), [Hierarchical monitoring (FAR.AI)](https://far.ai/events/sessions/tim-hua-hierarchical-monitoring), [Calibrate-Then-Delegate, arXiv 2604.14251](https://arxiv.org/abs/2604.14251), [Cloud-Edge-IoT mapping study, arXiv 2610.28702](https://arxiv.org/pdf/2610.28702)

## 4th check: dedicated audit model Sentinel (12/6)

Change: the audit AI was switched from a general-purpose LLM to a small neural network that takes only numeric traffic features (12-32-16-3, about 995 parameters) and an autoencoder trained only on normal traffic, and the comparison experiment became same LLM / other-company LLM / Sentinel.

| Element | Overlap | Prior art | Assessment |
|---|---|---|---|
| Detecting abnormal IoT traffic with a small neural network or autoencoder | High | Kitsune (NDSS 2018, autoencoder ensemble trained only on normal traffic on a Raspberry Pi), N-BaIoT (2018, per-device autoencoders for botnet detection), "Network IDS in a Light Bulb" (arXiv 2210.03254, decision trees on ESP32 and ESP8266 with about 99% accuracy) | The model itself is not original. Cite it instead as evidence that "it is a proven method, so it can be trusted" |
| Checking an LLM agent with a monitor that cannot read text | Medium | Plixer (2026-06): monitoring AI agents on enterprise networks using only traffic flow data / Sentinel Agents (arXiv 2509.14956): monitoring agents that read message content | Enterprise traffic monitoring exists. The combination of a home device where a hardware judge cuts power on this signal was not found |
| Narrowed claim: "a hardware judge cuts the camera's power on signals from an audit AI that cannot read text" | Low | No identical combination within the 1st to 3rd searches | Can be kept with "to our knowledge". A more specific and easier-to-defend claim than the 1st |

**Cautions and suggestions**

- **Renaming recommended:** "Sentinel" is already used by the Sentinel Agents paper, SentinelAgent, and Microsoft Sentinel (a security product), so search results get mixed up. A unique name also helps the impression of originality.

- **Fairness of the experiment:** comparing only with traffic-based attacks invites the objection "of course a model that looks at traffic catches traffic attacks". Have every auditor see the same attack records and make the key metric "the rate at which the auditor itself was fooled by a command hidden in a message", which reveals Sentinel's real strength (it has no text to be fooled by).

- **Write down the weaknesses too:** attacks that resemble normal patterns (such as sending video to a cloud server the device normally uses) can slip past a number model. Writing that this is why fixed rules and a human button are needed makes the logic of the whole structure fit together.

**4th check sources:** [Kitsune (arXiv 1802.09089)](https://arxiv.org/abs/1802.09089), [N-BaIoT (arXiv 1805.03409)](https://arxiv.org/abs/1805.03409), [Network IDS in a Light Bulb](https://arxiv.org/pdf/2210.03254), [Plixer AI agent traffic monitoring](https://www.plixer.com/blog/how-to-monitor-and-investigate-ai-agent-network-traffic/), [Sentinel Agents](https://arxiv.org/html/2509.14956v1)

## 5th check: judge chip locking and direct radio measurement (12/6)

| Element | Overlap | Prior art | Assessment |
|---|---|---|---|
| ESP32 Secure Boot and Flash Encryption, updates only over USB + button | High | Standard Espressif features, button-confirmed firmware updates on hardware wallets | A standard security design. Do not use it for the originality claim; use it as the answer to "how is the judge chip protected?" |
| Estimating a camera's transmit rate by listening to encrypted Wi-Fi radio traffic | High | HoMonit (CCS 2018, inferring smart home device activity from encrypted wireless traffic), DeWiCam (detecting hidden cameras by Wi-Fi sniffing, 99%), Wu and Lagesse (PerCom 2019, identifying video streaming by bytes per second), KAIST and others at ACSAC 2022 (recovering frame sizes from encrypted traffic, accuracy 0.98), open-source ESP32 packet monitors | The measurement technique itself is well known. Citing it is evidence that "it really works" |
| Using those measurements, the judge chip cuts the camera's power regardless of the Pi | Low | All the studies above stop at detection and alerts. No structure found that cuts automatically or bypasses a compromised management computer | Usable as a claim. The sentence "the judge does not trust information from the AI and measures the radio waves in the air directly" is the most unusual part found so far |

**Implementation cautions (separate from originality)**

- **eFuses cannot be undone:** Secure Boot and Flash Encryption (release mode) are written permanently into the chip. A mistake can make the ESP32 unusable, so during development test first in development mode or on a spare board.

- **The ESP32 hears only 2.4 GHz:** it cannot see cameras connected on 5 GHz. Keep the demo camera on 2.4 GHz and write this down as a limitation.

- **The channel must be fixed:** listening works on one channel at a time. Fixing the channel of the dedicated IoT network solves this.

**5th check sources:** [Wu and Lagesse, arXiv 1901.02818](https://arxiv.org/pdf/1901.02818), [ACSAC 2022 hidden camera detection (KAIST)](https://syssec.kaist.ac.kr/pub/2022_2/acsac22_heo.pdf), [DeWiCam and others (CACM)](https://cacm.acm.org/news/protecting-privacy-from-wireless-spycams), [ESP32 PacketMonitor32](https://gitee.com/mirrors_spacehuhn/packetmonitor32)

## Change log

- 2026-12-06: first search (based on the separation-of-powers AI version of the plan)

- 2026-12-06 (2nd): rechecked information-separated audit, the audit condition comparison experiment, relay power cutting, the approval limit, local + cloud audit, and the narrowed claim. No new major overlap. The approval limit and tiered audit are known methods

- 2026-12-06 (3rd): checked the price and subscription structure (device ₩359,000 + optional ₩4,900/month subscription). Device + optional subscription is industry standard, so no effect on originality. Adding [eero Plus](https://support.eero.com/hc/articles/115002904283-How-much-does-eero-Plus-cost) ($9.99/month, $99.99/year) to the comparison table makes the "security subscription" comparison more accurate. That Bitdefender BOX and Norton Core, which required subscriptions, were discontinued can support the "basic protection without a subscription" design

- 2026-12-06 (4th): checked the dedicated audit model (small neural network + autoencoder). The model itself has many precedents such as Kitsune and N-BaIoT. The combination "a hardware judge cuts power on signals from an auditor that cannot read text" is still not found. The name Sentinel overlaps, so a change is recommended

- 2026-12-06 (5th): judge chip locking is a standard design. Estimating camera transmission by listening to encrypted Wi-Fi has many precedents (HoMonit, DeWiCam, ACSAC 2022). A structure that uses those measurements to cut power without going through the Pi was not found → a good candidate for the core claim

## Sources

- [PEA model, arXiv 2604.23646](https://arxiv.org/html/2604.23646v1)

- [AgentCity, arXiv 2604.07007](https://arxiv.org/pdf/2604.07007)

- [AuthorityLens, arXiv 2609.32378](https://arxiv.org/pdf/2609.32378)

- [TDCommons defensive publication 13468](https://www.tdcommons.org/dpubs_series/13468/)

- [Citibank US12299140B2](https://patents.google.com/patent/US12299140B2/en)

- [Citibank US12450494B1](https://patents.google.com/patent/US12450494B1/en)

- [Decorrelation Is Not Complementarity, arXiv 2608.16190](https://arxiv.org/pdf/2608.16190)

- [Treating the Model as an Untrusted Component, arXiv 2611.11571](https://arxiv.org/pdf/2611.11571)

- [LlamaFirewall, arXiv 2505.03574](https://arxiv.org/pdf/2505.03574)

- [Gartner Guardian agents](https://www.gartner.com/en/articles/guardian-agents)

- [Ledger Agent Stack explained (byteiota)](https://byteiota.com/ledger-agent-stack-ai-proposes-hardware-enforces/)

- [Firewalla new device quarantine](https://help.firewalla.com/hc/en-us/articles/21303115295891-New-Device-Quarantine-Newsletter-Sept-20-2023)

- [Firewalla app 1.69 AI features (IT Brief)](https://itbrief.news/story/firewalla-app-1-69-adds-ai-threat-analysis-phishing)

- [Fing network security](https://www.fing.com/secure/)

- [Bitdefender BOX v1 end of support](https://www.bitdefender.com/consumer/support/answer/2469/)

- [The market after Bitdefender BOX (SaveDelete)](https://savedelete.com/article/bitdefender-box-an-expert-in-iot-security-solutions/)

- [Norton Core (Wikipedia)](https://www.wikipedia.org/wiki/Norton_Core)

- [KISA IoT vulnerability check service (Boannews, Korean)](https://m.boannews.com/html/detail.html?idx=75752)

- [PromptShield Home, arXiv 2608.05495](https://arxiv.org/abs/2608.05495)

- [Edge agent IoT attack surface, arXiv 2602.22525](https://arxiv.org/html/2602.22525)
