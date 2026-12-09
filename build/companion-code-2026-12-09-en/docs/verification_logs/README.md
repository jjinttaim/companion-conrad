# Verification log files (2026-12-09)

These are the raw outputs behind the results in `docs/VERIFICATION.md`. All of them come from inside a container, without boards.
They were recorded after the program output was switched to English (2026-12-09). Anything that was not rerun has its date in the table.

| File | What | Run on |
| --- | --- | --- |
| `pytest_py313.log`, `pytest_py311.log` | All Python automated tests (3.13.18, 3.11.18), after the documentation was translated into English | 2026-12-09 |
| `screen_logic.log` | Screen logic tests (`node --test tests/screen_logic.test.js`) | 2026-12-09 |
| `host_tests.log` | PC unit tests for the judge chip rules and the calculation part of the fake device (`make -C firmware/host all test`) | 2026-12-09 |
| `sync_core.log` | Whether the copies in the Arduino sketch folders match the originals (`firmware/tools/sync_core.py --check`) | 2026-12-09 |
| `arduino_judge_plain.log`, `arduino_judge_sign.log`, `arduino_fake.log` | Arduino sketch syntax checks (Arduino-ESP32 3.3.13 headers, `-fsyntax-only`). The judge chip with signing off and on | 2026-12-08 (the sketches have not changed since) |
| `idf_doc_check.log` | The `idf.py` commands from the docs run word for word (ESP-IDF v5.5.6: unlocked, locked without a key, locked after making a key, bootloader, release, signing) | 2026-12-09 |
| `idf_sizes.txt` | Firmware sizes and lock settings produced by the builds above (taken from the build logs) | 2026-12-09 |
| `container_install.log` | Full output of the install script, the install check and the experiment helper script run in a throwaway container | 2026-12-09 |
| `sim_all.log` | One full simulated run (`experiment all`). The results are in `docs/simulation_out/` and are not experiment numbers | 2026-12-09 |

`ANTHROPIC_API_KEY=placeholder-not-a-key` in `container_install.log` is a fake value put there to check that "rerunning the install does not overwrite the secret files".
No real key or token appears in any log.

In `container_install.log`, lines starting with `##########` and lines starting with `---` are not program output. They are step titles added by the side running the test.
The only Hangul left in that log is in the comments of the settings file (`config.yaml`).
