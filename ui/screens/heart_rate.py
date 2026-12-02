from time import ticks_add, ticks_diff, ticks_ms
from config import Display, Input, ScreenId, Ui
from ui.assets.measure_view import draw_measure_view
from ui.screen import Screen


class HeartRateScreen(Screen):
    """Live BPM and PPG graph; LED pulses on each beat. A press goes back."""

    def __init__(self, measurement, led):
        self._measurement = measurement
        self._led = led
        self._pulse_until_ms = None

    def enter(self):
        self._pulse_until_ms = None
        self._led.brightness(Ui.LED_MAX_BRIGHTNESS)
        self._led.off()
        self._measurement.start()

    def exit(self):
        self._measurement.stop()
        self._pulse_until_ms = None
        self._led.off()

    def handle_input(self, event):
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        now_ms = ticks_ms()
        if self._measurement.update():
            self._trigger_led_pulse(now_ms)
        self._update_led_pulse(now_ms)
        return None

    def _trigger_led_pulse(self, now_ms):
        self._led.on()
        self._pulse_until_ms = ticks_add(now_ms, Ui.LED_PULSE_MS)

    def _update_led_pulse(self, now_ms):
        if self._pulse_until_ms is None:
            return
        if ticks_diff(now_ms, self._pulse_until_ms) >= 0:
            self._led.off()
            self._pulse_until_ms = None

    def draw(self, display):
        display.clear()
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(
            display,
            "Heart rate",
            self._measurement.bpm(),
            "Press to go back",
            points,
        )
        display.show()
