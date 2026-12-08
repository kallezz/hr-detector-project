from fifo import Fifo
from piotimer import Piotimer
from config import Sampling


class PpgSampler:
    """Collects PPG samples at Sampling.RATE_HZ using a PIO timer and a FIFO."""

    def __init__(self, sensor):
        self._sensor = sensor
        self._fifo = Fifo(Sampling.FIFO_SIZE)
        self._timer = None
        # Bound method created once, so the IRQ does not allocate memory
        self._tick_handler = self._on_tick

    def start(self):
        """Clear old samples and start the sampling timer."""
        self.stop()
        self._clear()
        self._timer = Piotimer(mode=Piotimer.PERIODIC, freq=Sampling.RATE_HZ,
                               callback=self._tick_handler)

    def stop(self):
        """Stop the timer. Safe to call when it is not running."""
        if self._timer is not None:
            self._timer.deinit()
            self._timer = None

    def read_new_samples(self):
        """Return all samples collected since the last call."""
        samples = []
        while self._fifo.has_data():
            samples.append(self._fifo.get())
        return samples

    def _clear(self):
        while self._fifo.has_data():
            self._fifo.get()

    def _on_tick(self, _state_machine):
        """IRQ: store one sample if there is room. Nothing else happens here."""
        fifo = self._fifo
        if (fifo.head + 1) % fifo.size != fifo.tail:
            fifo.put(self._sensor.read())
