class Measurement:
    """One PPG measurement pipeline: samples become beats, BPM and PPIs.

    Shared by the heart rate and HRV screens (and later Kubios). The sampler
    is passed in, so this module has no hardware imports.
    """

    def __init__(self, sampler, detector, recorder):
        self._sampler = sampler
        self._detector = detector
        self._recorder = recorder
        self._bpm = None

    def start(self):
        """Reset all state and start sampling."""
        self._detector.reset()
        self._recorder.reset()
        self._bpm = None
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

    def is_done(self):
        """True when enough PPIs are recorded for the HRV window."""
        return self._recorder.is_done()

    def ppis(self):
        return self._recorder.get_ppis()

    def _rounded_bpm(self):
        bpm = self._detector.get_bpm()
        if bpm is None:
            return None
        return round(bpm)