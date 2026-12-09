# CompAnIon Innovation Brief draft (English)

Dec 6, 2026, Jaemin Shim

> Snapshot of the planning document (2026-12-09 KST). The Brief text itself was written in English; the notes around it were in Korean and are translated here.

An English draft of the Innovation Brief for the Conrad Challenge Cyber-Technology & Security category. The team's target submission date is Jan 7, 2027 (official deadline 2027-01-08 14:59 KST).

## How to use this (delete this section before submitting)

- **AI use caution:** the Lean Canvas pledge says "Limited AI was used". Submitting this draft as is could conflict with that pledge, so use only its structure and facts, and have the team rewrite the sentences in their own words. The competition guide has no separate AI use rule; if in doubt, ask info@conradchallenge.org.
- **Language:** the Student Guide does not state a submission language, but judging is done in the US in English, so the draft is in English.
- **Blanks:** `[TEAM: ...]` marks facts that do not exist yet (team members, prototype, experiment and survey results, expert quotes). Do not make them up; fill in real values or delete the whole sentence. The number auditor's name is also left blank as `[TEAM: NAME]`.
- **Numbers:** sale price, cost, and subscription fee are assumed values from the planning document (₩1,400/$). When real quotes come in, update sections 9 and 10 together.
- **Citation numbers:** the [n] in the text match the order of the References at the bottom. If a sentence is deleted, the numbers must be realigned.

| Section | Current word count | Limit |
|---|---|---|
| 1. Elevator Pitch | 146 | 150 |
| 2. Team | 104 (including blanks) | 150 |
| 3. Opportunity | 288 | 300 |
| 4. Key Metrics | 672 | 750 |
| 5. Validation/Progress | 345 (including blanks) | 450 |
| 6. Market | 186 | 300 |
| 7. Competition | 216 | 300 |
| 8. Go-To-Market | 89 | 150 |
| 9. Business Model | 208 | 300 |
| 10. Fundraising | 108 | 150 |
| **Total** | **2,362** | **3,000** |

## 1. Elevator Pitch

In November 2025, Korean police arrested four people who had hacked more than 120,000 IP cameras in homes and businesses and sold the footage [1]. Most owners never knew. Home cameras fall to weak passwords, and nobody watches what they send. An AI "security manager" alone is not enough: if the AI itself is tricked, it becomes the attacker's tool.

CompAnIon is a desktop device that protects home cameras with a "separation of powers" AI. An executive AI checks devices and helps owners fix weak passwords. Auditor AIs that cannot read messages watch only traffic numbers. A locked judge chip and the owner's physical button make the final call, and the judge can cut a suspicious camera's power even if the main computer is hijacked.

CompAnIon is for families who use indoor cameras to watch children, pets, or elderly parents, and for people who live alone.

## 2. Team

[TEAM: Member 1 name, grade, school] – Team Lead and Executive AI. [TEAM: one sentence of real experience, e.g. a project, club, or award]

[TEAM: Member 2] – Hardware and Judge Chip (ESP32, relay, secure element). [TEAM: experience]

[TEAM: Member 3] – Auditor AI and Experiments (training the numeric auditor, running the 100 scenarios). [TEAM: experience]

[TEAM: Member 4] – Business, Design, and Storytelling (survey, website, video). [TEAM: experience]

Coach: [TEAM: name, title, school or organization], who advises on [TEAM: area].

Why us: [TEAM: one or two sentences in your own words, e.g. a family member's camera, your interest in security, what made you care about this problem].

## 3. Opportunity

Cameras that look inside homes are being hacked at scale, and most victims never find out.

- **120,000 cameras.** In November 2025, four people were arrested for hacking about 120,000 IP cameras using simple passwords such as repeated characters or sequential numbers. Two of them made and sold 1,193 illegal videos from the footage [1].
- **Every product tested failed.** In November 2026, Korea's Consumer Agency and KISA tested 10 home camera products covering about 70% of the Korean market. All 10 had weak security settings, and in some cases one user could view another user's footage [2].
- **400,000 apartments.** Wall-pad cameras in about 400,000 Korean apartment households were hacked through a weak central server and default passwords (arrest announced in 2022) [3].
- **Not only Korea.** In the United States, the FTC found that hackers took over Ring cameras and used them to spy on and harass families [4].

Certification has not closed the gap. Of 249 IoT security-certified products in Korea, only 2 were home cameras, and one of those certifications had expired [5].

[TEAM: Survey result, e.g. "In our survey of N people, X% had never changed their camera's default password."]

**Why now.** Korea's government announced plans in December 2025 to require security-certified IP cameras in facilities such as hospitals and postpartum care centers [6], but millions of cameras already installed in homes remain. The EU Cyber Resilience Act's vulnerability reporting duty took effect on September 11, 2026 [7], and Matter 1.5 brought cameras into the main smart-home standard [8]. At the same time, always-on AI agents such as OpenAI's Dots are entering homes [9], and the open-source agent OpenClaw was criticized for serious vulnerabilities [10]. When an AI manages the home, the AI itself becomes a target.

## 4. Key Metrics

**The innovation in one sentence:** CompAnIon splits home-camera security among three powers that check each other, so that no single AI, even a hijacked one, can expose the inside of a home.

**How it works**

1. **Executive – the main AI** (Raspberry Pi 5, cloud language model). It talks with the owner through an on-screen character, finds the cameras on the home network, checks for default or weak passwords and open ports, and requests actions. It can ask, but it cannot act on a camera by itself.
2. **Auditors – AIs that see different information.**
   - **[TEAM: NAME] numeric auditor**, a small neural network we design and train ourselves. It takes 12 numbers only, such as bytes sent and received, number of connections, new destinations, difference from the usual pattern, time of day, device type, and whether the owner approved. It outputs normal, review, or risk. The network is a 12-32-16-3 multilayer perceptron with 995 parameters (about 4 KB). We will compare it with an autoencoder trained only on normal traffic. Because it never reads text, a command hidden in a message cannot reach it.
   - **Two language-model auditors**: a small Qwen3.5 model running on the device and a cloud model from a different company, rotated at random. They receive only numbers and fixed fields, never free text that an attacker could write, such as domain names. The on-device auditor checks first, and the cloud auditor is called only when something looks unusual, which keeps costs low.
3. **Judge – fixed rules plus the owner.** An ESP32 chip with an ATECC608 secure element, a relay, and a physical button. Every command passes through the judge before reaching a camera. Fixed rules decide routine cases. Remote viewing, new destinations, and any disagreement between AIs need the owner's button. The judge chip is locked with Secure Boot and Flash Encryption [11], and its firmware can only be updated by USB plus a button press. A wrong block can be undone with one press.

**The judge does not trust the AI.** If the Raspberry Pi is fully compromised, auditors running on it fall too. So the judge measures the air directly: in promiscuous mode, the ESP32 listens to Wi-Fi and measures how much data each team camera sends. The content is encrypted, but size and timing are visible. If a camera starts a large upload the owner did not approve, the judge cuts its power, whatever the Pi says. Current limits: 2.4 GHz only and one fixed channel. [TEAM: feasibility test result from week 1]

**What is different**

Each part has a precedent. Separation of powers for AI agents exists in software for enterprises [12], random rotation of monitor models is patented [13], hardware approval buttons exist for cryptocurrency [14], and Wi-Fi sniffing to detect camera activity has been studied [15], but only to detect and alert. Small networks for IoT anomaly detection are also well known [16][17]. To our knowledge, no home device lets a text-blind auditor's signal trigger a hardware judge that physically cuts a camera's power, and no device's judge measures radio traffic itself instead of trusting the AI.

Our design principle is to separate information, not just models. Research found that monitoring with a model from a different family did not improve detection [18]. Our auditors are safer because they see different information.

**How we measure success**

- **Main experiment:** 100 scenarios (65 attacks, 35 normal uses such as remote viewing and firmware updates) under three conditions: no protection, a single AI, and separation of powers.
- **Metrics:** attack success rate, false block rate (normal use wrongly blocked), and time to detection in seconds. [TEAM: target values, e.g. attack success below X% with false blocks below Y%]
- **Auditor experiment:** the same attacks with three auditor types: the same model as the main AI, a different company's model, and the numeric auditor. The key metric is how often the auditor itself was fooled by hidden instructions. We also record RAM, CPU, and decision time.
- **Product metrics:** share of default passwords fixed during setup, and time from attack to isolation.

## 5. Validation/Progress

**How the idea changed.** Our Lean Canvas described a desktop AI companion that controls the smart home. Research showed us two things. First, the real, reported harm is hacked home cameras, not science-fiction attacks. Second, an AI that controls the home is itself a new target. We kept our team name, innovation name, and category, and narrowed the problem to protecting home cameras.

**Prior-art search.** We compared our design against papers, patents, and products, including a separation-of-powers paper [12], a monitoring patent [13], a hardware approval product [14], Firewalla, Fing, and Wi-Fi sensing research [15]. This is why we say "to our knowledge" and focus our claim on the hardware judge.

**What we have built.** [TEAM: prototype status with date, e.g. "Raspberry Pi 5 running the executive AI; ESP32 judge cutting power through a relay; numeric auditor trained on one week of traffic from our own cameras." Attach a photo.] Parts cost about $285 per prototype.

**Experiment results.** [TEAM: results table for the three conditions: attack success rate, false block rate, time to detection. Include attacks you failed to stop and why.]

**Survey.** [TEAM: number of respondents, how you collected them, and 2–3 key findings, e.g. share who never changed a default password and price willingness.]

**Expert feedback.** [TEAM: name, affiliation, and a short quote about whether the separation-of-powers design is realistic.]

**Ethics and safety.** Every attack in our tests targets only cameras we bought, on our own network. Accessing other people's devices or scanning other networks can be illegal under Korean law, so we never do it. We train on traffic statistics only, never on video or passwords.

**What did not work.** [TEAM: honest limits, e.g. slow-and-low uploads that look normal, 5 GHz cameras the ESP32 cannot hear.]

**Next steps.**

1. Lock the judge chip in production mode after testing on a spare board.
2. Test the auditors against new attack types and fine-tune the on-device model.
3. Add wall-pad support and design a custom circuit board.
4. Decide on a provisional patent before the website and video are public. [TEAM: confirm with coach]

## 6. Market

**Target customers.** Households with indoor cameras or apartment wall-pads, especially families watching children, pets, or elderly parents, and people living alone. These are the homes where a hacked camera exposes the most private space.

**Market size.**

- The global smart home security camera market is estimated at USD 9.77 billion in 2026 and is forecast to reach USD 17.66 billion by 2031, a 12.61% annual growth rate. Asia-Pacific is the fastest-growing region at 13.96% per year [19].
- About 30% of U.S. internet households own a smart camera or video doorbell [20].
- [TEAM: Korean figure with source, e.g. number of households with home cameras or wall-pads, from KISA, Statistics Korea, or a market report.]

[TEAM: optional TAM/SAM/SOM in one line each, with how you calculated them.]

**Early adopters.** Smart-home and desk-setup communities in Korea and the United States, who already buy cameras and network gear and care about privacy.

**First customers.** Backers of a Wadiz crowdfunding campaign in Korea, with a first-year goal of 300 devices.

**Later customers.** Apartment builders and management offices (wall-pads), camera makers and installers, and telecom companies that could bundle CompAnIon with home internet.

## 7. Competition

| Product | What it does | What it lacks |
|---|---|---|
| Firewalla Purple SE, $299 [21] | Home firewall, device monitoring, no subscription | One software decision-maker; no hardware power cut |
| eero Plus, $9.99/month [22] | Network security subscription for eero routers | Depends on the router and subscription |
| Fing | Finds devices and checks for vulnerabilities | Detects and alerts; does not act independently |
| Camera makers' apps | Security for their own cameras | Protect one brand only |
| AI home agents (Alexa, OpenAI Dots, OpenClaw) | Control the home with AI | A single AI; if it is tricked, nothing checks it |

**Prior art.** Software separation of powers [12], rotating monitor models [13], and hardware approval buttons [14] exist in other fields. Wi-Fi sensing research [15] detects camera activity but stops at alerts.

**Our differences.**

1. **Text-blind auditors.** The numeric auditor sees only numbers, so hidden instructions cannot reach it.
2. **A hardware judge that acts.** It measures radio traffic itself and physically cuts a suspicious camera's power, even if the main computer is hijacked.
3. **Protection without a subscription.** Dedicated security boxes that relied on subscriptions and company servers did not last: Norton Core was discontinued in 2019 with support ending in 2022 [23], and Bitdefender BOX 1 support ended in 2021 [24]. CompAnIon's basic protection keeps working on the device if the subscription or our servers stop.

## 8. Go-To-Market

1. **Proof first.** Publish a short video showing the same attack succeeding with a single AI and blocked by CompAnIon.
2. **Communities.** Share our build and results in Korean smart-home and desk-setup communities and U.S. forums such as r/homeautomation, and collect waitlist sign-ups. [TEAM: community names]
3. **Crowdfunding.** Launch on Wadiz with an early-bird price of ₩319,000, aiming for 300 devices.
4. **Reviews.** Sponsor tech YouTubers who cover home security (₩3 million budget).
5. **Partners.** Pilot with apartment management offices and camera installers, then approach telecom companies for bundles.

## 9. Business Model

CompAnIon earns money from device sales and an optional subscription. All figures are estimates at ₩1,400 per US dollar and will be updated with real quotes.

**Pricing.** The device costs ₩359,000 (about $256), with an early-bird price of ₩319,000. CompAnIon Plus costs ₩4,900 per month or ₩49,000 per year. It adds cloud AI conversation, the second cloud auditor, daily attack-pattern and vulnerable-device updates, phone alerts, and a monthly security report. Basic protection never requires a subscription.

**Costs.**

- Prototype parts: ₩399,000 ($285).
- Unit cost at 1,000 units: about ₩236,500, giving a device margin of about ₩122,500 (34%).
- Cost per subscriber: ₩2,670 per month (AI API, servers, support, payment fees), leaving ₩2,230 (about 45%).
- Fixed launch costs: about ₩12.2 million (KC radio certification ₩5 million, custom circuit board ₩3 million, marketing ₩3 million, servers ₩1.2 million).

**Break-even.** With 300 Wadiz devices and 50% subscribing, year one is close to break-even:

| Item | Amount (₩) |
|---|---|
| Device revenue (300 × 319,000) | 95,700,000 |
| Platform fee (about 10%) | −9,570,000 |
| Device cost (small batch, 260,000 each) | −78,000,000 |
| Fixed launch costs | −12,200,000 |
| Subscription profit (150 × 2,230 × 12) | 4,014,000 |
| **Year-one result** | **about −56,000** |

Profit begins in year two as subscribers accumulate and unit cost falls toward ₩236,500. Contracts with apartment builders and telecom companies are the main path to growth.

## 10. Fundraising

**What we need.**

- About ₩1.37 million for the competition stage: prototype ₩399,000, three test cameras ₩120,000, spare parts ₩100,000, AI API and domain ₩48,000, and the $499 entry fee. [TEAM: how this is covered, e.g. team, school, or Conrad financial assistance]
- About ₩12.2 million in launch costs before production: certification, circuit board design, marketing, and servers.

**How we will raise it.**

1. Competition prizes and student startup programs [TEAM: only programs you have confirmed by name].
2. Wadiz crowdfunding to pay for production: 300 early-bird devices bring in about ₩95.7 million in pledges.
3. Pilot contracts with apartment management offices or installers to fund the first business version.

## References

1. Segye Ilbo, "IP camera hacking of about 120,000 units" (Korean), 2025-11-30. https://www.segye.com/newsView/20251130504278
2. YTN, "Korea Consumer Agency and KISA mock hacking test of IP cameras" (Korean), 2026-11-12. https://www.ytn.co.kr/_ln/0102_202611121919463127
3. Money Today, "Wall-pad cameras in 400,000 households hacked" (Korean), 2022-12-24. https://www.mt.co.kr/tech/2022/12/24/2022122313245782248
4. U.S. Federal Trade Commission, "Ring's privacy failures led to spying and harassment through home security cameras," 2023-05. https://consumer.ftc.gov/consumer-alerts/2023/05/rings-privacy-failures-led-spying-and-harassment-through-home-security-cameras
5. MTN, "Standards exist but do not work: the home camera security gap" (Korean), 2026-04-24. https://news.mtn.co.kr/news-detail/2026042416401853507
6. Newsis, "Government IP camera security measures" (Korean), 2025-12-07. https://www.newsis.com/view/NISX20251207_0003431289
7. Travers Smith, "The EU Cyber Resilience Act's vulnerability and incident reporting requirements are now live," 2026-09. https://www.traverssmith.com/knowledge/knowledge-container/the-eu-cyber-resilience-acts-vulnerability-and-incident-reporting-requirements-are-now-live/
8. Connectivity Standards Alliance, "Matter 1.5 introduces cameras, closures, and enhanced energy management capabilities." https://csa-iot.org/newsroom/matter-1-5-introduces-cameras-closures-and-enhanced-energy-management-capabilities/
9. TechCrunch, "OpenAI launches Dots, its bubbly agentic avatar," 2026-09-29. https://techcrunch.com/2026/09/29/openai-launches-dots-its-bubbly-agentic-avatar/
10. Kaspersky, "OpenClaw vulnerabilities exposed." https://www.kaspersky.com/blog/openclaw-vulnerabilities-exposed/55263/
11. Espressif Systems, "Secure Boot V2," ESP-IDF v5.2 documentation. https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32/security/secure-boot-v2.html
12. arXiv:2604.23646, separation-of-powers architecture for AI agents (PEA). https://arxiv.org/abs/2604.23646 [TEAM: add full title and authors]
13. Citibank, U.S. Patent US12299140B2 (random rotation of monitoring models). https://patents.google.com/patent/US12299140B2 [TEAM: add title]
14. Ledger, Agent Stack (hardware button approval for AI agents). [TEAM: add link from the novelty document]
15. Zhang et al., "HoMonit: Monitoring Smart Home Apps from Encrypted Traffic," ACM CCS 2018. [TEAM: add link]
16. Meidan et al., "N-BaIoT: Network-based Detection of IoT Botnet Attacks Using Deep Autoencoders," 2018. https://arxiv.org/abs/1805.03409
17. Mirsky et al., "Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection," NDSS 2018. https://arxiv.org/abs/1802.09089
18. arXiv:2608.16190, study finding that cross-family model monitoring did not improve detection. https://arxiv.org/abs/2608.16190 [TEAM: add full title and authors]
19. Mordor Intelligence, "Smart Home Security Camera Market Size and Share." https://www.mordorintelligence.com/industry-reports/smart-home-security-camera-market
20. Parks Associates, "30% of internet households own either a smart camera or a smart video doorbell," 2024-04-30. https://parksassociates.com/blogs/residential-security-pr/parks-associates-30-of-internet-households-own-either-a-smart-camera-or-a-smart-video-doorbell
21. Firewalla, "Firewalla Purple SE" product page. https://firewalla.com/products/firewalla-purple-se
22. eero, "How much does eero Plus cost?" https://support.eero.com/hc/articles/115002904283-How-much-does-eero-Plus-cost
23. Wikipedia, "Norton Core." https://en.wikipedia.org/wiki/Norton_Core
24. Bitdefender, BOX 1 end-of-support notice. https://www.bitdefender.com/consumer/support/answer/2469/

## Recommended extra attachments (up to 2)

1. **System diagram:** the executive, audit, and judiciary, and the path where the judge chip measures radio traffic directly, on one page. It lets judges take in the written explanation in Key Metrics at a glance. Redraw the diagram from the planning document in the design system's colors.
2. **Experiment results table:** 3 conditions × attack success rate, false block rate, detection time, plus "the rate at which the audit AI was fooled" for the 3 audit conditions. This connects most directly to the Innovation (30%) and validation scores.

The competition comparison table is already in section 7, so using the two attachment slots for the two items above is recommended.
