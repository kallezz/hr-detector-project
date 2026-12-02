import time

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
        self._start_ms = 0

    def enter(self):
        self._result = None
        self._start_ms = time.ticks_ms()
        # The LED is shared with the heart rate screen, which changes its brightness
        self._led.brightness(Ui.LED_MAX_BRIGHTNESS)
        self._measurement.start()

    def exit(self):
        self._measurement.stop()
        self._led.off()

    def handle_input(self, event):
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        if self._result is not None:
            return None
        if self._measurement.update():
            self._led.toggle()
        if self._measurement.is_done() or self._timed_out():
            self._finish()
        return None

    def draw(self, display):
        display.clear()
        if self._result is None:
            self._draw_measuring(display)
        else:
            self._draw_result(display)
        display.show()

    def _elapsed_s(self):
        return time.ticks_diff(time.ticks_ms(), self._start_ms) // 1000

    def _timed_out(self):
        """After the window plus a grace period, finish if there are enough PPIs."""
        limit_s = Analysis.HRV_WINDOW_S + Analysis.HRV_TIMEOUT_GRACE_S
        enough = len(self._measurement.ppis()) >= Analysis.MIN_PPIS_FOR_HRV
        return self._elapsed_s() >= limit_s and enough

    def _finish(self):
        self._measurement.stop()
        self._led.off()
        self._result = HrvAnalysis(self._measurement.ppis())

    def _draw_measuring(self, display):
        recorded_s = sum(self._measurement.ppis()) // 1000
        seconds = min(Analysis.HRV_WINDOW_S, max(recorded_s, self._elapsed_s()))
        footer = "{} / {} s".format(seconds, Analysis.HRV_WINDOW_S)
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(display, "HRV analysis", self._measurement.bpm(), footer, points)

    def _draw_result(self, display):
        result = self._result
        display.text("HRV analysis", 0, 0)
        display.text("Mean PPI: {:.0f}".format(result.mean_ppi), 0, 2 * Display.LINE_HEIGHT)
        display.text("Mean HR: {:.0f}".format(result.mean_hr), 0, 3 * Display.LINE_HEIGHT)
        display.text("RMSSD: {:.0f}".format(result.rmssd), 0, 4 * Display.LINE_HEIGHT)
        display.text("SDNN: {:.0f}".format(result.sdnn), 0, 5 * Display.LINE_HEIGHT)
        display.text("Press to go back", 0, Display.HEIGHT - Display.LINE_HEIGHT)