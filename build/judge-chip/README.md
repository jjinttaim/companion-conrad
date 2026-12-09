# CompAnIon judge chip v0.2: week 1 radio measurement test

This folder is for week 1 risk check #1: "Can an ESP32 measure how much a camera transmits just by listening to Wi-Fi radio traffic?"
If it passes, this code becomes the base of the judge chip firmware as is.

- `judge_sniffer/judge_sniffer.ino`: judge chip ESP32 firmware (Arduino IDE). Guards up to 8 Wi-Fi IoT devices, cameras included, with a separate threshold for each device
- `fake_iot_device/fake_iot_device.ino`: the second demo device. Normally it reports small amounts like a smart plug, and when its button is pressed it sends a burst of data to the team laptop for 30 seconds
- `tools/log_serial.py`: saves the serial output to CSV on a laptop or the Pi and draws a graph

> Status: written by Claude and not yet run on a real ESP32 board. Installing the ESP32 compiler was blocked in the container it was written in, so only the syntax was checked against stub headers. If the first upload gives a compile error, send the error message as is.

## What you need

- 1 ESP32-S3 development board and a USB cable
- 1 IP camera owned by the team (connected on 2.4 GHz)
- The router or Pi hotspot the camera connects to (it must allow a fixed channel)
- The relay and button are not needed for the measurement step. The board's BOOT button works as the approval button.

## 1. Arduino IDE setup

1. Install Arduino IDE 2.
2. In the Boards Manager, install "esp32 by Espressif Systems".
3. Under Tools > Board, choose "ESP32S3 Dev Module". Set USB CDC On Boot to Enabled so output comes over USB serial.

## 2. Change the settings

Change three things in the team settings section near the top of `judge_sniffer.ino`.

| Setting | Value | How to find it |
| --- | --- | --- |
| `WIFI_CHANNEL` | The 2.4 GHz channel of the IoT network (for example 6) | In the router admin page, fix the channel to a number instead of "Auto" |
| `CAMERAS[]` | Device name, type, MAC, relay pin, threshold, sustain time | Device info in the camera app, the router's connected device list, or `ip neigh` on a Pi in the same network |
| `GUARD_ENABLED` | `false` at first | Measure only, do not cut |

It is also recommended to fix 2.4 GHz to 20 MHz width in the router settings. The ESP32 may miss some 40 MHz frames.

## 3. Measurement test (about 10 minutes)

1. Upload the firmware and run `python tools/log_serial.py --port <port> --out week1_idle_stream.csv`.
2. Follow the steps below and note the start time of each step.
   - 0 to 2 min: do nothing (idle)
   - 2 to 4 min: watch the camera's live video in the phone app
   - 4 to 6 min: turn the video off (idle)
   - 6 to 8 min: watch the video again
3. Stop with Ctrl+C and a graph, `week1_idle_stream.png`, is created.

**Pass criterion:** the transmit rate (kB/s) in both video periods is clearly higher than in the idle periods.
Share the graph and the CSV so the result can be judged together.

## 4. Setting thresholds and the cut test

1. From the graph, read the maximum during idle and the average during video.
2. Set that device's `threshBps` between the two (about 2 to 3 times the idle maximum, but below the video average). Measure each device separately.
3. Change to `GUARD_ENABLED = true`, upload again, and connect the relay.
4. Watch the video without pressing the button. After `sustainSec` seconds, the relay should cut the camera's power.
5. Press the button, and power comes back with approval held for `APPROVE_SEC` seconds.

## Wiring (cut test step)

- Relay module: VCC to 5V, GND to GND, IN to GPIO 5
- Camera power: connect one + wire on the low-voltage side of the camera adapter (the 5V USB cable or the 12V DC cable) between the relay's COM and NO terminals.
  With NO, the camera turns off when the ESP32 loses power (the safe side: no judge chip, no camera).
- Never cut or connect anything on the 220V outlet side.
- For an external button: one side to GPIO 0 (or another pin, then change `BUTTON_PIN`), the other side to GND. The LED goes to GPIO 2 through a 330 Ω resistor.

## Design points that matter

- Over USB serial, the Pi can only send `CUT` (please cut) and `REQ` (approval request). Approve and restore commands do not exist in the firmware at all; they happen only with the button. This is so that even a compromised Pi cannot move the judge chip in a more dangerous direction.
- Only camera-to-router (upload) frames are counted. Retransmitted frames are counted too, so the number is a little higher than the real data.

## Still unknown (to be checked by testing)

- Whether the ESP32 reports every frame of an aggregated transmission (A-MPDU) has not been confirmed. If it reports only some, the absolute value will be low, but the difference between idle and video may still show. If no difference shows, switch the router to 802.11g mode (no aggregation) and test again. If that also fails, go to plan B.
- It can only listen on 2.4 GHz, one channel at a time. This goes into the Brief as a limitation.
- Attacks and measurements are done only on team-owned devices and the team network.

## Pi connection test (`tools/judge_bridge.py`)

Plug the judge chip into the Pi over USB and run `python tools/judge_bridge.py --port /dev/ttyACM0 --request living`. The button LED blinks slowly. Pressing the button within 30 seconds should print `approved_by_button`, and not pressing it should print `approval_timeout`. `--cut living` cuts power right away, and only the button brings it back.

## Second device: fake infected IoT device

The design covers every Wi-Fi IoT device, and the numerical proof is done with the camera. This device is for the scene that shows "devices other than cameras are blocked the same way".

1. Upload `fake_iot_device.ino` to a spare ESP32 and change the Wi-Fi name, password, and team laptop address.
2. Put the MAC printed on serial into the `fakeplug` line of the judge chip's device list. Power it from USB 5V through relay channel 2 (GPIO 6).
3. Measure the normal transmit rate for 2 minutes and set `threshBps`. Then press the BOOT button, and the judge chip should cut its power within a few seconds.

Nothing needs to run on the receiving laptop (it is UDP, so the radio traffic goes out even with no receiving program).
