from config import Display, Input, ScreenId, Ui
from ui.assets.measure_view import draw_measure_view
from ui.screen import Screen


class HeartRateScreen(Screen):
    """Live BPM and PPG graph; the LED follows the signal. A press goes back."""

    def __init__(self, measurement, led):
        self._measurement = measurement
        self._led = led

    def enter(self):
        self._measurement.start()

    def exit(self):
        self._measurement.stop()
        self._led.off()

    def handle_input(self, event):
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        self._measurement.update()
        self._update_led()
        return None

    def _update_led(self):
        level = self._measurement.signal_level()
        if level is None:
            self._led.off()
            return
        self._led.brightness(level * Ui.LED_MAX_BRIGHTNESS)
        self._led.on()

    def draw(self, display):
        display.clear()
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(display, "Heart rate", self._measurement.bpm(),
                          "Press to go back", points)
        display.show()