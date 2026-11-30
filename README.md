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

Do not copy: `docs/`, `.git/`, debug scripts
such as `debug_*.py`.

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
