from time import ticks_add, ticks_diff, ticks_ms
from config import Database, Display, HrStep, Input, PublishState, ScreenId, Storage, Ui
from ui.assets.measure_view import draw_measure_view
from ui.screen import Screen


class HeartRateScreen(Screen):
    """Live BPM and PPG graph; LED pulses on each beat.

    A press stops the measurement and sends the BPM with the patient name over MQTT.
    """

    def __init__(self, measurement, led, publisher):
        self._measurement = measurement
        self._led = led
        self._publisher = publisher
        self._pulse_until_ms = None
        self._step = HrStep.MEASURE
        self._sent = False
        self._publish_state = PublishState.IDLE
        self._shown_since_ms = None

    def enter(self):
        self._step = HrStep.MEASURE
        self._pulse_until_ms = None
        self._led.brightness(Ui.LED_MAX_BRIGHTNESS)
        self._led.off()
        self._measurement.start()

    def exit(self):
        self._measurement.stop()
        self._publisher.cancel()
        self._pulse_until_ms = None
        self._led.off()

    def handle_input(self, event):
        if event != Input.PRESS:
            return None
        if self._step == HrStep.MEASURE:
            return self._finish_measuring()
        return ScreenId.MENU

    def update(self):
        if self._step == HrStep.MEASURE:
            self._update_measure()
        elif self._step == HrStep.SEND:
            self._update_send()
        elif self._timed_out():
            return ScreenId.MENU
        return None

    def _update_measure(self):
        now_ms = ticks_ms()
        if self._measurement.update():
            self._trigger_led_pulse(now_ms)
        self._update_led_pulse(now_ms)

    def _update_send(self):
        state = self._publisher.update()
        self._publish_state = state
        if state == PublishState.DONE:
            self._show_result(True)
        elif state == PublishState.FAILED:
            self._show_result(False)

    def _finish_measuring(self):
        """Stop measuring; send the BPM if there is one, otherwise just go back."""
        bpm = self._measurement.bpm()
        if bpm is None:
            return ScreenId.MENU
        self._measurement.stop()
        self._pulse_until_ms = None
        self._led.off()
        record = {Storage.FIELD_PATIENT: self._patient_name(), Storage.FIELD_MEAN_HR: bpm}
        self._publisher.start(record, Database.RECORD_TYPE_HR)
        self._step = HrStep.SEND
        return None

    def _show_result(self, sent):
        self._sent = sent
        self._shown_since_ms = ticks_ms()
        self._step = HrStep.RESULT

    def _timed_out(self):
        """True once the Sent / Not sent message has been shown long enough."""
        waited_ms = ticks_diff(ticks_ms(), self._shown_since_ms)
        return waited_ms >= Ui.ERROR_RETURN_TIMEOUT_MS

    def _patient_name(self):
        """The one place that decides who was measured; a user system can replace it."""
        return Ui.PATIENT_NAME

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
        if self._step == HrStep.MEASURE:
            self._draw_measure(display)
        else:
            self._draw_status(display)
        display.show()

    def _draw_measure(self, display):
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(
            display, Ui.HR_TITLE, self._measurement.bpm(), Ui.HR_MEASURE_HINT, points
        )

    def _draw_status(self, display):
        display.text(Ui.HR_TITLE, Ui.MENU_X, 0)
        if self._step == HrStep.SEND:
            text = Ui.PUBLISH_STATUS_TEXT.get(self._publish_state, Ui.HRV_SENDING_TEXT)
        else:
            text = Ui.HRV_SENT_TEXT if self._sent else Ui.HRV_NOT_SENT_TEXT
        display.text(text, Ui.MENU_X, Ui.HR_STATUS_ROW * Display.LINE_HEIGHT)
        display.text(Ui.HR_BACK_HINT, 0, Display.HEIGHT - Display.LINE_HEIGHT)