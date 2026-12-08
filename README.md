# HR detector

A standalone heart rate and HRV device built on a Raspberry Pi Pico W
(MicroPython) for the Metropolia Hardware 2 project. It reads a PPG
(photoplethysmography) sensor, shows the heart rate and a live signal on an OLED
display, calculates HRV locally, sends results over MQTT, and can request a full
analysis from Kubios Cloud. The device is controlled with a rotary encoder with
a push button.

## Features

- Live heart rate (BPM) with a scrolling PPG graph; the LED pulses on every beat
- Basic HRV analysis calculated on the Pico: mean PPI, mean HR, RMSSD, SDNN
  (30 s of data)
- Kubios Cloud analysis (via MQTT) that adds SNS and PNS indexes
- History of the last 5 measurements, stored on the Pico with an NTP timestamp
- User selection: the measured person's name is stored and sent with every result
- Results are published to the database over MQTT
- Animated startup screen and a menu with icons

## Hardware and wiring

| Part | Pico pin (GPIO) |
|---|---|
| PPG sensor (analog out) | 26 (ADC0) |
| OLED SDA / SCL (I2C1) | 14 / 15 |
| Heartbeat LED | 20 |
| Encoder A / B | 10 / 11 |
| Encoder push button | 12 |

All pin numbers are in `config.py` (`Pins`). The OLED is a 128x64 SSD1306 at
I2C address `0x3C`.

## How to use the device

On startup an ECG line draws a heart (press to skip), then the main menu opens.
Turn the encoder to move, press to select.

| Menu item | What it does |
|---|---|
| Measure HR | Shows BPM and the live PPG graph. Press to stop and send the BPM to the database. |
| HRV analysis | Place a finger on the sensor and press to start. After 30 s the device shows mean PPI, mean HR, RMSSD and SDNN, and sends them over MQTT. |
| Kubios | Connects to Wi-Fi, syncs the time and connects to the broker, then collects 30 s of data, sends it to Kubios Cloud, waits for the reply and shows the result (including SNS and PNS). On an error, press to retry or wait to return to the menu. |
| History | Lists the saved measurements; press one to see its values. |
| Users | Loads the list of users from the database, press a name to make it the active user. "Refresh" reloads the list. |

The active user is shown at the bottom of the menu. Without a selected user the
measurements are saved under the name "Patient".

## How it works

### Measurement pipeline

1. `PpgSampler` starts a PIO timer (`piotimer`) at 250 Hz. In the timer callback
   it only reads one ADC value and puts it into a FIFO. Nothing else happens in
   the interrupt.
2. Every frame of the main loop, `Measurement` reads the new samples from the
   FIFO and gives them to `PeakDetector`.
3. `PeakDetector` smooths the signal (moving average), keeps a 2 s window of
   samples and sets a threshold at 70 % between the window minimum and maximum.
   A beat is a rising crossing of the threshold, at least 250 ms after the
   previous beat. A signal that is too weak or too strong is ignored.
4. The BPM is calculated from the mean of the last 5 beat intervals. It is
   shown only when the intervals are steady and the value is a possible human
   heart rate (30-240 BPM).
5. `PpiRecorder` collects the peak-to-peak intervals (PPIs). Intervals outside
   the plausible range, or changing more than 45 % from the previous one, are
   discarded. The window is complete after 30 s of valid intervals.
6. `HrvAnalysis` calculates mean PPI, mean HR, SDNN and RMSSD from the PPIs.

### User interface

`App` (`ui/app.py`) is a small screen manager. Every screen is a subclass of
`Screen` with `enter`, `exit`, `handle_input`, `update` and `draw`. The encoder
interrupts only queue turn events and set a press flag; `App` reads them in the
main loop and passes them to the active screen. Screens that need several steps
(HRV, Kubios, Users) are state machines, so the display keeps updating while
Wi-Fi and MQTT work.

### Networking

- `WifiManager` connects to Wi-Fi in steps with retries.
- `NtpTime` sets the clock from an NTP server; the time is used for history
  entries and database records.
- `MqttClient` is a thin wrapper around `umqtt.simple`.
- `KubiosClient` publishes the PPIs and waits for the reply that matches this
  device's MAC address.
- `ResultPublisher` sends HR, HRV and Kubios results to the database.
- `UserLoader` registers the device and asks the database for the user list.

MQTT topics (all in `config.py`, class `Network`):

| Topic | Use |
|---|---|
| `kubios/request` | Request to Kubios Cloud (PPIs) |
| `kubios/response` | Kubios analysis result |
| `database/devices/add` | Register this device |
| `database/patients/list` | Ask for the list of users |
| `database/records/add` | Send a measurement record |
| `database/response` | Replies from the database |

Every record contains the measured person's name and id (when a user is
selected), the values, the record type (`hr`, `hrv` or `kubios`), the device
MAC address and a timestamp.

### Storage

- `history.json`: the last measurements (newest first, max
  `Storage.HISTORY_MAX_ENTRIES`). A result is saved only when the clock has
  been synced, because every entry needs a valid timestamp.
- `users.json`: the cached user list and the selected user.

Both files are created on the Pico when needed.

## Project structure

```
main.py              entry point: builds the objects and starts the App
config.py            all constants (pins, timings, texts, topics, thresholds)
secrets_example.py   template for secrets.py (Wi-Fi credentials)
hardware/            display, encoder, PPG sensor, PIO-timer sampler
analysis/            peak detection, PPI recorder, HRV maths, measurement pipeline
connectivity/        Wi-Fi, NTP, MQTT, Kubios, result publishing, user loading
storage/             history file, user file, measurement saving rules
ui/app.py            screen manager (main loop)
ui/screen.py         base class for screens
ui/screens/          startup, menu, heart rate, HRV, Kubios, history, users
ui/assets/           icons, startup animation path, shared drawing helpers
lib/                 libraries copied to the Pico (ssd1306, umqtt, piotimer, fifo, led)
```

Dependencies go one way: `ui` may import everything, and the other packages
never import `ui`. The `analysis` package has no hardware imports. Objects are
created in `main.py` and passed to the classes that need them, so there are no
global variables.

## Deployment

### Requirements
- Raspberry Pi Pico W running MicroPython
- Thonny (or another tool that can copy files to the Pico)
- Access to the group Wi-Fi network, which can reach the MQTT broker (see `config.py`)

### Copying the project to the Pico
The Pico starts empty, so everything below must be copied. Keep the folder
structure exactly as in the repository: the folders go in the root of the Pico.

Copy:
- `main.py`
- `config.py`
- `secrets.py` (see the next section; it is not in the repository)
- the folders `hardware/`, `analysis/`, `connectivity/`, `storage/`, `ui/`
- the folder `lib/` (display, MQTT and timer libraries the project depends on)

Do not copy: `docs/`, `.git/`, and debug scripts.

In Thonny:
1. Connect the Pico and select the MicroPython interpreter (bottom right).
2. Open View > Files.
3. In the local file pane, right-click each item above and choose
   "Upload to /". For folders this uploads their whole content.
4. Check in the Pico file pane that the structure matches the repository.

### Starting the program
`main.py` runs automatically when the Pico powers on, so the device works
without Thonny. To restart it:
- unplug and replug the USB cable, or
- press the reset button on the board, or
- in Thonny, press Ctrl+D (soft reboot) while the shell is focused.

When a file has changed, re-upload it first and then restart.

### Troubleshooting
- `ImportError: no module named ...`: a file or folder is missing on the Pico.
  Compare the Pico file pane with the repository.
- Wi-Fi shows as failed: check `WIFI_SSID` and `WIFI_PASSWORD` in `secrets.py`.
- MQTT cannot connect: the Pico must be on a network that can reach the
  broker host and port set in `config.py`.
- Time sync fails: the network needs internet access to the NTP server in
  `config.py`. The clock is lost on every power-off and synced again on start.
  Without a synced clock, results are not saved to the history or sent to the
  database.
- The BPM stays at "--": check that the finger covers the sensor and rests
  still. A signal that is too weak or too strong is ignored.

## Credentials (`secrets.py`)

Wi-Fi credentials must not be stored in the repository. They are kept in a
file called `secrets.py` that is listed in `.gitignore`, so git never
commits it.

Setup:
1. Copy `secrets_example.py` to `secrets.py`.
2. Fill in the real values:

   ```python
   WIFI_SSID = "name-of-the-wifi-network"
   WIFI_PASSWORD = "password-of-the-wifi-network"
   ```
3. Upload `secrets.py` to the Pico together with the other files.

Rules:
- Never commit `secrets.py`. Only `secrets_example.py`, which contains
  placeholder values, belongs in the repository.
- Settings that are not secret, such as the broker address, port, topics and
  timeouts, are in `config.py`.
- If a real password has ever been committed, changing it is not enough
  because it stays in the git history; change the password itself.

## Code conventions

- Object-oriented: classes with methods, one responsibility per class
- No global variables; dependencies are passed in through constructors
- No magic numbers: constants live in `config.py`
- Names of private methods and variables start with an underscore (`_name`)
- Interrupt handlers only set flags or queue values; no drawing, sleeping or
  waiting in an interrupt
- The code is split into files by responsibility

## Team

Add the group members and the course information here.