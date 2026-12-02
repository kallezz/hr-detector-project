from time import ticks_add, ticks_diff, ticks_ms
from analysis.hrv import HrvAnalysis
from config import Analysis, Display, Input, ScreenId, Ui
from ui.assets.measure_view import draw_measure_view
from ui.screen import Screen


class HrvScreen(Screen):
    """Collects a 30 s window of PPIs, then shows the basic HRV analysis."""

    def __init__(self, measurement, led):
        self._measurement = measurement
        self._led = led
        self._result = None
        self._pulse_until_ms = None

    def enter(self):
        self._result = None
        self._pulse_until_ms = None
        # The LED is shared with the heart rate screen, which changes its brightness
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
        if self._result is not None:
            return None

        now_ms = ticks_ms()
        if self._measurement.update():
            self._trigger_led_pulse(now_ms)
        self._update_led_pulse(now_ms)

        if self._measurement.is_complete():
            self._finish()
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
        if self._result is None:
            self._draw_measuring(display)
        else:
            self._draw_result(display)
        display.show()

    def _finish(self):
        self._measurement.stop()
        self._pulse_until_ms = None
        self._led.off()
        self._result = HrvAnalysis(self._measurement.ppis())

    def _draw_measuring(self, display):
        footer = "{} / {} s".format(
            self._measurement.progress_s(), Analysis.HRV_WINDOW_S
        )
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(
            display, "HRV analysis", self._measurement.bpm(), footer, points
        )

    def _draw_result(self, display):
        result = self._result
        display.text("HRV analysis", 0, 0)
        display.text(
            "Mean PPI: {:.0f}".format(result.mean_ppi), 0, 2 * Display.LINE_HEIGHT
        )
        display.text(
            "Mean HR: {:.0f}".format(result.mean_hr), 0, 3 * Display.LINE_HEIGHT
        )
        display.text(
            "RMSSD: {:.0f}".format(result.rmssd), 0, 4 * Display.LINE_HEIGHT
        )
        display.text(
            "SDNN: {:.0f}".format(result.sdnn), 0, 5 * Display.LINE_HEIGHT
        )
        display.text(
            "Press to go back", 0, Display.HEIGHT - Display.LINE_HEIGHT
        )
