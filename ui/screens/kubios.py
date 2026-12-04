from time import ticks_add, ticks_diff, ticks_ms
from config import (Analysis, Database, Display, Input, KubiosState, KubiosStep, Network,
                    ScreenId, Storage, Ui, WifiState)
from ui.assets.measure_view import draw_measure_view
from ui.assets.record_view import draw_record
from ui.screen import Screen


class KubiosScreen(Screen):
    """Kubios flow: connect, collect 30 s of PPIs, send, wait, show and save the result.

    The screen is a small state machine over KubiosStep. Each step has an
    update method and a draw method, looked up from the dictionaries below.
    """

    def __init__(self, measurement, led, wifi, mqtt, kubios, clock, publisher, saver):
        self._measurement = measurement
        self._led = led
        self._wifi = wifi
        self._mqtt = mqtt
        self._kubios = kubios
        self._clock = clock
        self._publisher = publisher
        self._saver = saver
        self._user_text = ""
        self._step = KubiosStep.CONNECT_WIFI
        self._record = None
        self._error_text = ""
        self._error_ms = 0
        self._now_ms = 0
        self._pulse_until_ms = None
        self._updaters = {
            KubiosStep.CONNECT_WIFI: self._update_wifi,
            KubiosStep.SYNC_TIME: self._update_sync_time,
            KubiosStep.CONNECT_MQTT: self._update_mqtt,
            KubiosStep.READY: self._update_idle,
            KubiosStep.COLLECT: self._update_collect,
            KubiosStep.SEND: self._update_send,
            KubiosStep.RESULT: self._update_idle,
            KubiosStep.ERROR: self._update_error,
        }
        self._drawers = {
            KubiosStep.CONNECT_WIFI: self._draw_status,
            KubiosStep.SYNC_TIME: self._draw_status,
            KubiosStep.CONNECT_MQTT: self._draw_status,
            KubiosStep.READY: self._draw_ready,
            KubiosStep.COLLECT: self._draw_collect,
            KubiosStep.SEND: self._draw_status,
            KubiosStep.RESULT: self._draw_result,
            KubiosStep.ERROR: self._draw_error,
        }

    def enter(self):
        self._restart()

    def exit(self):
        self._stop_measuring()
        self._mqtt.disconnect()

    def handle_input(self, event):
        if self._step == KubiosStep.READY:
            return self._handle_ready_input(event)
        if self._step == KubiosStep.ERROR and event == Input.PRESS:
            self._restart()
            return None
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        self._now_ms = ticks_ms()
        result = self._updaters[self._step]()
        self._update_led_pulse(self._now_ms)
        return result

    def draw(self, display):
        display.clear()
        self._drawers[self._step](display)
        display.show()

    def _restart(self):
        """Start the whole flow from the beginning (also used for retry)."""
        self._stop_measuring()
        self._mqtt.disconnect()
        self._record = None
        self._user_text = Ui.KUBIOS_USER_TEXT.format(self._saver.user_name())[:Ui.TEXT_COLUMNS]
        self._wifi.start()
        self._step = KubiosStep.CONNECT_WIFI

    def _stop_measuring(self):
        self._measurement.stop()
        self._pulse_until_ms = None
        self._led.off()

    def _trigger_led_pulse(self, now_ms):
        self._led.on()
        self._pulse_until_ms = ticks_add(now_ms, Ui.LED_PULSE_MS)

    def _update_led_pulse(self, now_ms):
        if self._pulse_until_ms is None:
            return
        if ticks_diff(now_ms, self._pulse_until_ms) >= 0:
            self._led.off()
            self._pulse_until_ms = None

    def _handle_ready_input(self, event):
        """A press starts collecting; turning the encoder leaves the screen."""
        if event != Input.PRESS:
            return ScreenId.MENU
        self._led.brightness(Ui.LED_MAX_BRIGHTNESS)
        self._measurement.start()
        self._step = KubiosStep.COLLECT
        return None

    def _update_wifi(self):
        state = self._wifi.update()
        if state == WifiState.CONNECTED:
            self._step = KubiosStep.SYNC_TIME
        elif state == WifiState.FAILED:
            self._fail(Ui.KUBIOS_ERROR_WIFI)
        return None

    def _update_sync_time(self):
        """Blocks for up to Network.NTP_TIMEOUT_S. A failed sync is tolerated."""
        if not self._clock.is_synced():
            self._clock.sync()
        self._step = KubiosStep.CONNECT_MQTT
        return None

    def _update_mqtt(self):
        """Blocks while connecting to the broker."""
        if self._mqtt.connect([Network.MQTT_TOPIC_RES]):
            self._step = KubiosStep.READY
        else:
            self._fail(Ui.KUBIOS_ERROR_MQTT)
        return None

    def _update_idle(self):
        return None

    def _update_collect(self):
        if self._measurement.update():
            self._trigger_led_pulse(self._now_ms)
        if self._measurement.is_complete():
            self._send()
        return None

    def _send(self):
        self._stop_measuring()
        self._kubios.send(self._measurement.ppis())
        self._step = KubiosStep.SEND

    def _update_send(self):
        state = self._kubios.update()
        if state == KubiosState.DONE:
            self._finish()
        elif state == KubiosState.ERROR:
            self._fail(Ui.KUBIOS_ERROR_SEND)
        return None

    def _finish(self):
        """Show the result. Tag it with the user, save it and send it to the database."""
        record = self._saver.tag(dict(self._kubios.result()))
        self._saver.save(record)
        self._publisher.publish_now(record, Database.RECORD_TYPE_KUBIOS)
        self._record = record
        self._step = KubiosStep.RESULT

    def _update_error(self):
        """After the timeout, return to the menu (a press retries instead)."""
        waited_ms = ticks_diff(ticks_ms(), self._error_ms)
        if waited_ms >= Ui.ERROR_RETURN_TIMEOUT_MS:
            return ScreenId.MENU
        return None

    def _fail(self, text):
        self._stop_measuring()
        self._error_text = text
        self._error_ms = ticks_ms()
        self._step = KubiosStep.ERROR

    def _draw_status(self, display):
        display.text(Ui.KUBIOS_TITLE, Ui.MENU_X, 0)
        text = Ui.KUBIOS_STATUS_TEXT[self._step]
        display.text(text, Ui.MENU_X, Ui.KUBIOS_BODY_ROW * Display.LINE_HEIGHT)

    def _draw_ready(self, display):
        display.text(Ui.KUBIOS_TITLE, Ui.MENU_X, 0)
        for index, line in enumerate(Ui.KUBIOS_READY_LINES):
            row = Ui.KUBIOS_BODY_ROW + index
            display.text(line, Ui.MENU_X, row * Display.LINE_HEIGHT)
        display.text(self._user_text, Ui.MENU_X, Ui.KUBIOS_USER_ROW * Display.LINE_HEIGHT)
        display.text(Ui.KUBIOS_READY_HINT, Ui.MENU_X, Display.HEIGHT - Display.LINE_HEIGHT)

    def _draw_collect(self, display):
        footer = Ui.KUBIOS_COLLECT_FOOTER.format(self._measurement.progress_s(), Analysis.HRV_WINDOW_S)
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(display, Ui.KUBIOS_TITLE, self._measurement.bpm(), footer, points)

    def _draw_result(self, display):
        title = self._record.get(Storage.FIELD_TIME, Ui.KUBIOS_TITLE)
        draw_record(display, title, self._record, Ui.KUBIOS_RESULT_HINT)

    def _draw_error(self, display):
        display.text(Ui.KUBIOS_ERROR_TITLE, Ui.MENU_X, 0)
        display.text(self._error_text, Ui.MENU_X, Ui.KUBIOS_BODY_ROW * Display.LINE_HEIGHT)
        for index, line in enumerate(Ui.KUBIOS_ERROR_HINT_LINES):
            row = Ui.KUBIOS_HINT_ROW + index
            display.text(line, Ui.MENU_X, row * Display.LINE_HEIGHT)