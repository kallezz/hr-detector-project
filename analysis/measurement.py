from time import ticks_diff, ticks_ms

from config import Analysis


class Measurement:
    """One PPG measurement pipeline: samples become beats, BPM and PPIs.

    Shared by the heart rate, HRV and Kubios screens. The sampler is passed
    in, so this module has no hardware imports.
    """

    def __init__(self, sampler, detector, recorder):
        self._sampler = sampler
        self._detector = detector
        self._recorder = recorder
        self._bpm = None
        self._start_ms = 0

    def start(self):
        """Reset all state and start sampling."""
        self._detector.reset()
        self._recorder.reset()
        self._bpm = None
        self._start_ms = ticks_ms()
        self._sampler.start()

    def stop(self):
        """Stop sampling. Safe to call when not running."""
        self._sampler.stop()

    def update(self):
        """Process new samples; call every frame. Returns the beats found."""
        beats = 0
        for sample in self._sampler.read_new_samples():
            if self._detector.update(sample):
                self._recorder.add(self._detector.get_last_ppi_ms())
                beats += 1
        self._bpm = self._rounded_bpm()
        return beats

    def bpm(self):
        """Latest BPM as an integer, or None when there is no steady signal."""
        return self._bpm

    def signal_level(self):
        """Newest sample as 0.0-1.0 of the signal range, or None without signal."""
        return self._detector.get_signal_level()

    def graph_points(self, count):
        return self._detector.get_graph_points(count)

    def ppis(self):
        return self._recorder.get_ppis()

    def elapsed_s(self):
        """Whole seconds since start()."""
        return ticks_diff(ticks_ms(), self._start_ms) // 1000

    def progress_s(self):
        """Seconds of the HRV window covered so far, for the progress text."""
        recorded_s = sum(self._recorder.get_ppis()) // 1000
        return min(Analysis.HRV_WINDOW_S, max(recorded_s, self.elapsed_s()))

    def is_complete(self):
        """True when the HRV window is full, or its time is up with enough PPIs."""
        if self._recorder.is_done():
            return True
        limit_s = Analysis.HRV_WINDOW_S + Analysis.HRV_TIMEOUT_GRACE_S
        enough = len(self._recorder.get_ppis()) >= Analysis.MIN_PPIS_FOR_HRV
        return self.elapsed_s() >= limit_s and enough

    def _rounded_bpm(self):
        bpm = self._detector.get_bpm()
        if bpm is None:
            return None
        return round(bpm)