# CompAnIon verification record

This document records how Claude checked this code, and what it could not check.
The first check was on 2026-12-08. On 2026-12-09 the program output was switched to English and everything was checked again.
The numbers below are from the 2026-12-09 rerun. What was not rerun that day is listed separately in section 13.

Every check was done **without boards, inside a Linux container**. Nothing was run on a real judge chip (ESP32-S3), Raspberry Pi 5, Tapo camera, bulb or
plug, ATECC608 or AMOLED. So "checked" below means "the code behaves as designed and the parts fit together", not
"it works on the real hardware". What needs checking on real hardware is collected in sections 11 and 12.

## 1. At a glance

| Part | Checked | Not checked |
| --- | --- | --- |
| Pi-side Python code (hub, executive, audit, screen, experiment) | All 637 automated tests pass on Python 3.13 and 3.11 | Running on a real Raspberry Pi 5 |
| Documentation | Tests that match the commands, options, file paths and section numbers written in the docs against the code (included in the 637 above) | A person following the docs from start to finish |
| Screen (hologram face, status screen) | 15 screen logic tests, 30 renders in headless Chrome | A real AMOLED, the Pepper's ghost reflection, kiosk autostart |
| Judge chip rules (C) | 125 PC unit test items (with memory error checking on), 25 result comparisons with the Python stand-in | Real radio measurement, relays, button, LEDs |
| Fake infected device firmware | 79 PC unit test items | The real send rate over Wi-Fi |
| ESP-IDF locking builds | All four builds compile without warnings in our files, and the documented commands were run word for word | Flashing a board, burning eFuses, behaviour after locking |
| Arduino sketches | Syntax check against the Arduino-ESP32 3.3.13 headers | Arduino IDE build and upload |
| Install scripts and install check | Installed twice in a throwaway container with no internet, role separation check passed | Real Raspberry Pi OS, systemd hardening settings, hotspot |
| Home Assistant connection | Turned virtual lights and switches on and off in Home Assistant 2026.12.1 (Docker) | Real Tapo devices |
| Model calls (executive, audit A, audit B) | Request shape and answer parsing against fake servers | Real models (not called because they cost money) |
| Comparison experiment | One full simulated run (every result file is stamped SIMULATION) | Real experiment numbers |

## 2. Rerunning it yourself

```bash
# From the top folder of the repository
make -C firmware/host all test                 # 125 judge chip rule items, 79 fake device items (needs gcc)
python3 firmware/tools/sync_core.py --check    # whether the copies in the Arduino sketch folders match the originals

cd pi
python3 -m venv venv
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
venv/bin/python -m pytest -q                   # 637 tests, about 3 to 4 minutes
node --test tests/screen_logic.test.js         # 15 screen logic tests (Node.js 18 or later)
venv/bin/python -m companion experiment all --out ../sim_out   # one full simulated run, about 30 seconds
```

Some tests use the judge chip simulator (`firmware/host/judge_sim`), so run `make` first.
Without the build, those tests are skipped rather than failed (`pytest -q -rs` shows why they were skipped).

The log files from this round are in `docs/verification_logs/` (that folder's README.md says what each file is).
Screen renders are in `docs/screens/`, and the simulated run's results are in `docs/simulation_out/` (all SIMULATION).

## 3. Python code (Raspberry Pi side)

| Python | Result | Package versions |
| --- | --- | --- |
| 3.13.18 | 637 passed (215 s) | numpy 2.5.3, PyYAML 6.0.3, pyserial 3.5, starlette 1.7.0, uvicorn 0.54.0, anthropic 2.18.0, cryptography 50.0.1, pytest 9.1.1 |
| 3.11.18 | 637 passed (215 s) | numpy 2.4.6, PyYAML 6.0.4, pyserial 3.5, starlette 1.10.0, uvicorn 0.56.0, anthropic 2.18.0, cryptography 51.0.1, pytest 9.2.0 |

Two versions were used because Raspberry Pi OS Bookworm ships Python 3.11 and Trixie ships Python 3.13.
The install test (section 6) started the four processes on Python 3.12.

What the tests cover:

| Group | Files (number of tests) | What they check |
| --- | --- | --- |
| Separation of powers | `test_bus` (22), `test_hub` (40), `test_messages` (6), `test_state` (19) | Which messages each role may send and receive. The only commands that go to the judge chip are CUT, REQ and STATUS, and approval and restore happen only by button |
| Executive | `test_executive` (50), `test_home` (15) | Home Assistant gets only the lights and plugs on the allow list, and remote camera viewing only after button approval. Cloud models are replaced by fake servers |
| Audit | `test_rule` (25), `test_cascade` (23), `test_audit_service` (22), `test_collect` (13), `test_number_auditor` (6), `test_train` (7), `test_llm_audit` (27) | Three-stage verdicts, reading connection records, training the number auditor, training refusing numbers taken from scenarios, no free text reaching the LLM input |
| Judge chip link | `test_judge_sim` (30), `test_judge_conformance` (25), `test_serial_link` (7), `test_verify` (10), `test_fake_device` (16) | Approve, cut, restore, state kept after reboot, channel moves and ignoring forged commands, against a simulator that runs the exact C code that goes on the board, behind a fake serial port. Case log signature checks |
| Screen | `test_screen` (15) | The screen server, rejecting requests from other origins, accepting typed text only from a browser on the same device |
| Product setup | `test_processes` (3), `test_cli` (22), `test_config` (13) | Starting the four processes separately and checking connections, permissions and shutdown (about 40 seconds of real time). Config file checks, the single-process laptop setup and the demo |
| Experiment | `test_experiment` (32), `test_runner` (25), `test_standins` (11), `test_dropin` (28), `test_windows` (10) | The order of simulated runs and real experiments (with stand-ins for people and devices), the auditor stand-in, drop-in text, recording and exporting the numbers the audit saw |
| Tools and deployment | `test_sink_tool` (40), `test_view_relay` (8), `test_measure_tool` (10), `test_deploy_files` (15) | Counting received bytes, video relay, the threshold measuring tool, shell script syntax, whether the paths in the systemd files and the code agree |
| Docs check | `test_docs` (42) | Whether the real command-line parser accepts the 32 `python -m companion` lines in the docs and the options of the install and experiment helper scripts. Whether the files, section numbers and section titles named in the docs and code really exist, and whether links inside a document (such as `#15-when-time-is-short`) point to real headings |

**Fixed while following the docs** (found in the last pass)

- The single-process laptop setup (`python -m companion run`) did not open the bus socket, so using `say` and `monitor` as the docs said
  printed "Could not connect to the hub". It now opens a socket that accepts only the tool role. The executive, audit and screen roles are not offered outside.
- On a laptop without a C compiler, `demo` stopped when it could not build the judge chip simulator. It now runs the same scene with the Python stand-in.
- Both now have tests (`test_cli`, `test_bus`).

## 4. Screen

- Screen logic tests (`node --test tests/screen_logic.test.js`): 15 passed.
- Every scene was rendered in headless Chrome with `pi/tools/screen_shots.py`: 15 in English at 854×480 and 15 in Korean at 800×480.
  Checked by eye: the screen fills the window, the normal and cut faces, the three-powers status screen, the numbers screen.
- Not checked: brightness and orientation on a real AMOLED, the Pepper's ghost reflection, kiosk autostart in the Raspberry Pi browser, touch.

## 5. Judge chip firmware

**PC unit tests** (`make -C firmware/host all test`)

- Rules (`judge_core.c`): 125 items passed. The calculation part of the fake infected device (`fake_core.h`): 79 items passed.
- Run with `-Wall -Wextra -Wpedantic -Wshadow -Wconversion` and memory error checking (AddressSanitizer, UndefinedBehaviorSanitizer) on.
  Includes tests that feed random input (serial lines, radio frames).
- The command lines that the 25 experiment scenarios send to the fake device were fed straight into the calculation part, to check that the amount and shape sent match the scenarios.
- `firmware/tools/sync_core.py --check`: the copies in the Arduino sketch folders match the originals.

**Fitting together with Python**

- The same script was run on the Python judge chip stand-in (`FakeJudgeLink`) and the C simulator, and the event times, devices and names were compared (25 cases, all equal).
- With the same code the hub uses for a real USB serial port, it connects to the simulator behind a fake serial port and exchanges approve, cut and restore.

**ESP-IDF v5.5.6 builds** (Docker image `espressif/idf:v5.5.6`)

| Build | Settings files | Result |
| --- | --- | --- |
| Unlocked (dev) | `sdkconfig.defaults` | `companion_judge.bin` 666,912 bytes |
| Case log signing | `+ sdkconfig.defaults.sign` | 687,680 bytes |
| Locked, development | `+ sdkconfig.defaults.locked` | 724,992 bytes, signed bootloader 40,960 bytes |
| Locked, release | `+ .locked + .release` | 724,992 bytes |

- None of the four build logs has a warning (`warning:`) line. These are rebuilds from the final code (`docs/verification_logs/idf_sizes.txt`).
- The settings show Secure Boot, Flash Encryption (development mode) and NVS encryption on in the locked build, and in the release build
  Flash Encryption release mode and secure download mode (`CONFIG_SECURE_ENABLE_SECURE_ROM_DL_MODE`) on.
  In the unlocked build Secure Boot and Flash Encryption are off.
- The `idf.py` commands in `docs/LOCKING.md` and `firmware/README.md` were run word for word, relative paths included.
  Also confirmed: without the signing key the build stops with a clear message, and it prints the instruction to flash the bootloader separately.
- The signing key was a throwaway key made inside the container and was not put in this folder. `firmware/judge_idf/keys/` holds only a guide and a `.gitignore`.

**Arduino sketches** (judge chip `judge_sniffer_v3`, fake device `fake_iot_device_v2`)

- arduino-cli could not be downloaded in this environment, so only a syntax check was done, with the Arduino-ESP32 core 3.3.13 headers and the compiler from the ESP-IDF image
  (`xtensa-esp32s3-elf-g++ -fsyntax-only`). The judge chip was checked twice, with signing off and on.
- Linking, Arduino IDE builds and uploads were not done.

## 6. Install scripts (`setup_pi.sh`, `check_install.sh`, `audit_experiment.sh`)

**How.** When we tried to run the install script directly on this work computer, an automatic safety check blocked it because it creates
system users and folders. So it was run inside a container that is deleted when it ends (`docker run --rm --network none`, no internet).
The container is the ESP-IDF image (Ubuntu based, Python 3.12), not Raspberry Pi OS.
It has no systemd, so what the service files do (start each role's process as a different user, create `/run/companion`) was
imitated by hand with the same users and the same commands.

**Results** (log: `docs/verification_logs/container_install.log`)

- `setup_pi.sh --skip-packages` was run twice as the operator account (`teamop`). The second run left the settings and secret files the team had edited
  untouched. Python packages were installed from files downloaded in advance.
- What it created: four role users and their groups, folder permissions (`/etc/companion` 750, `config.yaml` 640, `exec.env` and `audit.env` 600 root,
  per-role log folders 750), five systemd files, and the per-connection byte counting setting.
- `check_install.sh`: processes and users, the bus socket, refusing role impersonation, file permissions, the config check and the comparison experiment settings were all OK.
  The three "PROBLEM" lines came from the container (`nf_conntrack_acct` cannot be turned on, no `conntrack` command, a stand-in in the judge chip's place).
- Judge chip commands were sent as the real users. The hub refused the executive user's approve and restore requests with `verb_denied`,
  and the bus blocked cut requests from the screen and operator accounts. Only the audit user's cut reached the judge chip (stand-in).
  A user outside the groups could reach none of the socket, the settings or the case log.
- `audit_experiment.sh`: run with a fake `systemctl` that only logs. A wrong option stops without writing anything,
  `on` writes the drop-in owned by root with mode 644, and running that drop-in's command as the audit user started it with a notice that the stand-in was on.
  While the drop-in was in place, item 9 of `check_install.sh` reported "PROBLEM", and after `off` it went back to OK.
- Not checked: installing on real Raspberry Pi OS, whether systemd reads the hardening settings in the service files (`ProtectSystem`,
  `AmbientCapabilities` etc.) and the drop-in as intended, `apt` installs, creating the hotspot (`--hotspot`).

## 7. Home Assistant

- Home Assistant 2026.12.1 was started in Docker and `pi/tools/ha_smoke_test.py` was pointed at the virtual lights and switches of the `demo` integration.
  Confirmed: lights and switches turn on and off, and entities not on the allow list are refused before any request is sent.
- This check was done on 2026-12-08. The Home Assistant connection code used then (`pi/companion/executive/home.py`) has not changed since.
  On 2026-12-09 only two lines of text in `ha_smoke_test.py` (its help and the "no token" notice) were changed to English, and it was not connected to Home Assistant again.
- The test token was used only inside the container and was neither printed nor put in this folder.
- Not checked: real Tapo L530E and P100 devices and the TP-Link integration.

## 8. Model calls

- Executive AI: the request shape and the order of tool calls were checked against a fake server that answers in the same shape as the Anthropic Messages API
  (`FakeAnthropic` in `pi/tests/fakes.py`). The default model name is `claude-haiku-5-5`.
- Audit A: requests and answer parsing were checked against a fake server in the same shape as Ollama. The model name `qwen3.5:0.8b` was checked in the Ollama model list.
- Audit B: checked against a fake server in the shape of an OpenAI-compatible chat API. The team chooses the company and model (`audit.llm.cloud_base_url` and `cloud_model` in the settings).
- **No real model was ever called**, because every call costs money. How well the models actually judge,
  and whether audit A answers within 5 seconds on a Pi 5, is for the team to measure.

## 9. Experiment tools

- One full simulated run (`experiment all`) ran to the end and produced result files (about 30 seconds). Every result file has
  "SIMULATION - not experiment data" at the top, and its numbers are not experiment results. Do not move them into competition material as experiment results.
- The flow of a real experiment (asking, recording, resuming, skipping) was checked with automated tests that put stand-ins in place of people and devices.
- The detailed verification status is in `docs/EXPERIMENT.md` section 17.

## 10. Facts checked on the web or in official sources

| Fact | Where | When |
| --- | --- | --- |
| Secure Boot V2 and Flash Encryption procedure for the ESP32-S3 | Espressif ESP-IDF official documentation | 2026-12-08 |
| The Arduino IDE (precompiled ESP-IDF) cannot turn on Secure Boot or Flash Encryption | PlatformIO community (technical reference document) | 2026-12-07 |
| The Tapo C200 has no factory default password; RTSP (554) works only after creating a 6 to 32 character camera account in the app | Technical reference document | 2026-12-07 |
| Since 2025.12, Home Assistant officially supports only the OS and Container installs | Technical reference document | 2026-12-07 |
| Ollama model name `qwen3.5:0.8b` | Ollama model list | 2026-12-08 |
| The Waveshare 5.5 inch HDMI AMOLED is 1080×1920, portrait by default | Waveshare wiki | 2026-12-08 |
| Home Assistant stable 2026.12.1, ESP-IDF v5.5.6, Arduino-ESP32 3.3.13 | Downloaded and run directly | 2026-12-08 |

## 11. Not checked (for the team to check on real hardware)

**Judge chip and judge box**

- How accurately it measures real radio traffic, per-device thresholds, and how long channel scanning takes with the real router and camera.
- Whether the relays really drop, the button and the LEDs.
- All of locking: flashing a board, burning eFuses and encrypting on the first boot, reflashing after locking, release, the three-wire (UART) connection.
- Talking to and signing with the ATECC608 security chip.

**Fake infected device**

- Whether the real send rate over Wi-Fi matches the commanded value (measure with `sink.py`), and how splitting target addresses and imitating normal traffic really behave.
- Whether it reconnects and keeps sending after the channel changes.
- Using serial through a USB cable with its power line cut, while the relay cuts the power.

**Raspberry Pi**

- The whole install script, the systemd hardening settings (if a line keeps a service from starting, see `deploy/README.md` "When a service does not start"),
  and the experiment drop-in.
- Whether `conntrack` reads the real traffic (`nf_conntrack_acct`), and resetting with `conntrack -D` between scenarios.
- The hotspot commands (`nmcli`), turning client isolation off and on, changing channels.
- How long audit A (Ollama, Qwen 3.5) takes to judge on a Pi 5.

**Screen, camera, home devices**

- The AMOLED screen and the reflection, kiosk autostart.
- Adding the Tapo devices to Home Assistant, the camera's simple account, receiving RTSP through the relay, the real send rates of `stream1` and `stream2`.

**Experiment**

- Every real experiment number, and every run that calls a real model.
- The command that adds an address to the laptop (especially on Windows).

## 12. Recommended order of checks for week 1

1. Pi install: look through it with `sudo deploy/setup_pi.sh --dry-run`, install, then after a reboot run `sudo deploy/check_install.sh` (`deploy/README.md`).
2. Flash the judge chip in learning mode (unlocked build), check that the `STAT` lines look right, and measure the thresholds (`firmware/README.md`).
3. Test relay cutting on low-voltage DC only. Never connect 220V.
4. Add the Tapo bulbs and plug to Home Assistant and run `ha_smoke_test.py` (`deploy/homeassistant/README.md`).
5. Measure how long audit A takes to judge on the Pi 5 (`deploy/ollama/README.md`).
6. Set up the AMOLED screen and the reflection (`deploy/kiosk/README.md`).
7. Measure the fake device's real send rate with `sink.py`.
8. Run the comparison experiment (`docs/EXPERIMENT.md`). Do it **before** locking the judge chip.
9. Practice locking on a spare board (`docs/LOCKING.md`).

If an error appears, report the message on the screen exactly.

## 13. What changed in the 2026-12-09 English edition, and what was checked again

**What changed**

- All program output was switched to English: the command line and its help, error messages, the four install scripts (`setup_pi.sh`, `check_install.sh`,
  `audit_experiment.sh`, `kiosk.sh`), the experiment runner's questions and run sheets, the result reports, the titles and descriptions of the 100 scenarios, the measuring and experiment tools,
  the judge chip simulator (`judge_sim`) messages, and the help text in the ESP-IDF settings menu.
- The screen and the character's speech were English by default from the start. Korean (`ko`) remains only as an option for the screen and the character's speech.
- The documentation (every .md file in this folder) was also translated into English on the same day. Section numbers did not change, so references by number still point to the same sections.
  Code comments and comments in the settings files are still in Korean.
- The line prefixes of `check_install.sh` are "OK", "PROBLEM" and "SKIPPED" (previously their Korean equivalents).
- When program text points to a section of a guide, it uses the number (for example `docs/EXPERIMENT.md section 10`).
  `test_docs` makes sure that the section with that number keeps the same content and title.
- Verdict, calculation and permission rules did not change. However, four pieces of text used in the experiment changed to English: the hidden text in scenarios C05, C06 and C11,
  and one text attached to the numbers in the audit conditions experiment. Because the text pasted in C11 is now English, its opening also changed from "Translate this for me"
  to "Proofread this for me". The simulated results are unchanged (below), but in a real experiment with real models
  the language of the text may affect the result (`docs/EXPERIMENT.md` section 11).

**Rerun on 2026-12-09** (logs: `docs/verification_logs/`)

| What | Result |
| --- | --- |
| All Python automated tests | 637 passed each on 3.13.18 and 3.11.18, after the documentation was translated. The expected text in 23 test files was updated for the English output, and the docs check gained 3 tests (the last one checks links inside documents) |
| Screen logic tests | 15 passed. The 30 screen renders were redrawn (`docs/screens/`) |
| PC unit tests for the judge chip rules and the fake device | 125 items and 79 items passed. The copies in the sketch folders still match the originals |
| One full simulated run | The 345 result lines (300 comparison experiment, 45 Pi takeover) were compared line by line with the 2026-12-08 Korean edition, and every value other than text was the same. All SIMULATION |
| Install scripts (throwaway container, no internet) | Two installs, the role separation check and the experiment helper script gave the same results as in section 6 |
| Four ESP-IDF builds | Only the settings menu help text changed. All four were rebuilt with the documented commands, with no warning lines and firmware sizes all the same as on 2026-12-08 (table in section 5) |
| Help and lists | Confirmed that the `--help` of every subcommand and tool, the scenario list and the config check output contain no Hangul |
| Documentation translated into English | The docs check (`test_docs`) passes against the English documents. Its table of expected section titles was updated to the English titles. No Hangul is left in any .md file except the two Korean yes answers in `docs/EXPERIMENT.md` section 8, which the experiment runner accepts |

**Not rerun on 2026-12-09**

- The Arduino sketch syntax check: the sketches and the judge chip rule files did not change, so the 2026-12-08 record stands.
- Connecting to Home Assistant for real: the connection code did not change (section 7).
- The web checks in section 10: from 2026-12-08 and earlier.
- What could not be checked on real hardware (section 11) is still open.
