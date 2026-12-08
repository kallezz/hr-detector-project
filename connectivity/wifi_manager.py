import network
import ubinascii
from time import ticks_ms, ticks_diff

import secrets
from config import Network, WifiState


class WifiManager:
    """Connects to Wi-Fi in small steps; call update() every frame."""

    def __init__(self):
        self._wlan = network.WLAN(network.STA_IF)
        self._state = WifiState.IDLE
        self._attempts = 0
        self._attempt_start_ms = 0

    def start(self):
        """Begin connecting (does nothing if already connected)."""
        self._wlan.active(True)
        if self._wlan.isconnected():
            self._state = WifiState.CONNECTED
            return
        self._attempts = 0
        self._begin_attempt()

    def update(self):
        """Advance the connection; returns the current WifiState."""
        if self._state == WifiState.CONNECTING:
            if self._wlan.isconnected():
                self._state = WifiState.CONNECTED
            elif self._attempt_timed_out():
                self._retry_or_fail()
        return self._state

    def mac(self):
        """The device MAC as a hex string, used to identify the Pico in MQTT messages."""
        return ubinascii.hexlify(self._wlan.config("mac")).decode().upper()

    def _begin_attempt(self):
        self._attempts += 1
        self._attempt_start_ms = ticks_ms()
        self._state = WifiState.CONNECTING
        self._wlan.connect(secrets.WIFI_SSID, secrets.WIFI_PASSWORD)

    def _attempt_timed_out(self):
        elapsed = ticks_diff(ticks_ms(), self._attempt_start_ms)
        return elapsed > Network.WIFI_CONNECT_TIMEOUT_MS

    def _retry_or_fail(self):
        if self._attempts < Network.WIFI_RETRY_COUNT:
            self._begin_attempt()
        else:
            self._state = WifiState.FAILED