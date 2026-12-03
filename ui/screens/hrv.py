from time import ticks_add, ticks_diff, ticks_ms
from analysis.hrv import HrvAnalysis
from config import Analysis, Display, HrvStep, Input, PublishState, ScreenId, Storage, Ui, Database
from ui.assets.measure_view import draw_measure_view
from ui.screen import Screen


class HrvScreen(Screen):
    """Instruction, 30 s collection, sending, then the basic HRV analysis.

    The result is published over MQTT and, when the clock is synced, saved to
    the history the same way the Kubios screen does it. The screen is a small
    state machine over HrvStep.
    """

    def __init__(self, measurement, led, publisher, clock, store):
        self._measurement = measurement
        self._led = led
        self._publisher = publisher
        self._clock = clock
        self._store = store
        self._step = HrvStep.READY
        self._result = None
        self._record = None
        self._sent = False
        self._publish_state = PublishState.IDLE
        self._pulse_until_ms = None
        self._ignore_turn_until_ms = 0
        self._updaters = {
            HrvStep.READY: self._update_idle,
            HrvStep.COLLECT: self._update_collect,
            HrvStep.SEND: self._update_send,
            HrvStep.RESULT: self._update_idle,
        }
        self._drawers = {
            HrvStep.READY: self._draw_ready,
            HrvStep.COLLECT: self._draw_collect,
            HrvStep.SEND: self._draw_sending,
            HrvStep.RESULT: self._draw_result,
        }

    def enter(self):
        self._step = HrvStep.READY
        self._result = None
        self._record = None
        self._sent = False
        self._publish_state = PublishState.IDLE
        self._pulse_until_ms = None
        # The LED is shared with the heart rate screen, which changes its brightness
        self._led.brightness(Ui.LED_MAX_BRIGHTNESS)
        self._led.off()
        self._ignore_turn_until_ms = ticks_add(ticks_ms(), Ui.ENCODER_PRESS_LOCKOUT_MS)

    def exit(self):
        self._measurement.stop()
        self._publisher.cancel()
        self._pulse_until_ms = None
        self._led.off()

    def handle_input(self, event):
        if self._step == HrvStep.READY:
            return self._handle_ready_input(event)
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        self._updaters[self._step]()
        return None

    def draw(self, display):
        display.clear()
        self._drawers[self._step](display)
        display.show()

    def _handle_ready_input(self, event):
        """A press starts collecting; turning the encoder leaves the screen."""
        if event != Input.PRESS:
            if ticks_diff(ticks_ms(), self._ignore_turn_until_ms) < 0:
                return None
            return ScreenId.MENU
        self._measurement.start()
        self._step = HrvStep.COLLECT
        return None

    def _update_idle(self):
        return None

    def _update_collect(self):
        now_ms = ticks_ms()
        if self._measurement.update():
            self._trigger_led_pulse(now_ms)
        self._update_led_pulse(now_ms)
        if self._measurement.is_complete():
            self._finish_collecting()

    def _update_send(self):
        state = self._publisher.update()
        if state == PublishState.DONE:
            self._finish_sending(True)
        elif state == PublishState.FAILED:
            self._finish_sending(False)
        state = self._publisher.update()
        self._publish_state = state

    def _trigger_led_pulse(self, now_ms):
        self._led.on()
        self._pulse_until_ms = ticks_add(now_ms, Ui.LED_PULSE_MS)

    def _update_led_pulse(self, now_ms):
        if self._pulse_until_ms is None:
            return
        if ticks_diff(now_ms, self._pulse_until_ms) >= 0:
            self._led.off()
            self._pulse_until_ms = None

    def _finish_collecting(self):
        """Analyse the PPIs and start sending the result."""
        self._measurement.stop()
        self._pulse_until_ms = None
        self._led.off()
        self._result = HrvAnalysis(self._measurement.ppis())
        self._record = self._build_record()
        self._publisher.start(self._record, Database.RECORD_TYPE_HRV)
        self._step = HrvStep.SEND

    def _finish_sending(self, sent):
        """Save the result with a timestamp when the clock is synced, then show it."""
        self._sent = sent
        if self._clock.is_synced():
            self._record[Storage.FIELD_TIME] = self._clock.local_text()
            self._store.save(self._record)
        self._step = HrvStep.RESULT

    def _build_record(self):
        result = self._result
        return {
            Storage.FIELD_PATIENT: self._patient_name(),
            Storage.FIELD_MEAN_HR: result.mean_hr,
            Storage.FIELD_MEAN_PPI: result.mean_ppi,
            Storage.FIELD_RMSSD: result.rmssd,
            Storage.FIELD_SDNN: result.sdnn,
        }

    def _patient_name(self):
        """The one place that decides who was measured; a user system can replace it."""
        return Ui.PATIENT_NAME

    def _draw_ready(self, display):
        display.text(Ui.HRV_TITLE, Ui.MENU_X, 0)
        for index, line in enumerate(Ui.HRV_READY_LINES):
            row = Ui.HRV_BODY_ROW + index
            display.text(line, Ui.MENU_X, row * Display.LINE_HEIGHT)
        display.text(Ui.HRV_READY_HINT, Ui.MENU_X, Display.HEIGHT - Display.LINE_HEIGHT)

    def _draw_collect(self, display):
        footer = "{} / {} s".format(
            self._measurement.progress_s(), Analysis.HRV_WINDOW_S
        )
        points = self._measurement.graph_points(Display.WIDTH)
        draw_measure_view(
            display, Ui.HRV_TITLE, self._measurement.bpm(), footer, points
        )

    def _draw_sending(self, display):
        display.text(Ui.HRV_TITLE, Ui.MENU_X, 0)
        text = Ui.PUBLISH_STATUS_TEXT.get(self._publish_state, Ui.HRV_SENDING_TEXT)
        display.text(text, Ui.MENU_X, Ui.HRV_BODY_ROW * Display.LINE_HEIGHT)

    def _draw_result(self, display):
        result = self._result
        display.text(Ui.HRV_TITLE, 0, 0)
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
        status = Ui.HRV_SENT_TEXT if self._sent else Ui.HRV_NOT_SENT_TEXT
        display.text(status, Ui.MENU_X, Ui.HRV_STATUS_ROW * Display.LINE_HEIGHT)
        display.text(
            "Press to go back", 0, Display.HEIGHT - Display.LINE_HEIGHT
        )