from config import Analysis, Sampling

class PeakDetector:
    
    def __init__(self):
        self._window_size = Sampling.RATE_HZ * Analysis.THRESHOLD_WINDOW_S
        self._samples_per_minute = Sampling.RATE_HZ * 60
        self._min_interval = Analysis.MIN_PEAK_DISTANCE_MS * Sampling.RATE_HZ // 1000
        self._max_interval = self._samples_per_minute // Analysis.MIN_PLAUSIBLE_BPM
        self.reset()
    
    
    def reset(self):
        self._window = None
        self._recent = []
        self._write_pos = 0
        self._since_update = 0
        self._threshold = 0
        self._amplitude = 0
        self._low = 0
        self._high = 0
        self._previous = None
        self._sample_index = 0
        self._last_beat_index = None
        self._intervals = []
        self._last_ppi = None
        self._beat_count = 0
        
        
    def get_bpm(self):
        if not self._intervals or self._signal_lost() or not self._is_steady():
            return None
        mean_interval = sum(self._intervals) / len(self._intervals)
        bpm = self._samples_per_minute / mean_interval
        if bpm < Analysis.MIN_PLAUSIBLE_BPM or bpm > Analysis.MAX_PLAUSIBLE_BPM:
            return None
        return bpm
    
    
    def update(self, sample):
        sample = self._smooth(sample)
        if self._window is None:
            self._window = [sample] * self._window_size
        self._store_sample(sample)
        beat = self._is_beat(sample)
        self._previous = sample
        self._sample_index += 1
        if beat:
            self._register_beat()
        return beat

    def _smooth(self, sample):
        self._recent.append(sample)
        if len(self._recent) > Analysis.SMOOTHING_WINDOW:
            self._recent.pop(0)
        return sum(self._recent) // len(self._recent)
    
    
    def _store_sample(self, sample):
        self._window[self._write_pos] = sample
        self._write_pos = (self._write_pos + 1) % self._window_size
        self._since_update += 1
        if self._since_update >= Analysis.THRESHOLD_UPDATE_SAMPLES:
            self._since_update = 0
            self._update_threshold()
            
    
    def _update_threshold(self):
        low = min(self._window)
        high = max(self._window)
        self._amplitude = high - low
        self._low = low
        self._high = high
        self._threshold = low + int(self._amplitude * Analysis.PEAK_THRESHOLD_RATIO)


    def _is_beat(self, sample):
        if self._previous is None or not self._has_signal():
            return False
        crossed_up = self._previous < self._threshold <= sample
        return crossed_up and self._far_from_last_beat()


    def _far_from_last_beat(self):
        if self._last_beat_index is None:
            return True
        return (self._sample_index - self._last_beat_index) >= self._min_interval


    def _register_beat(self):
        if self._last_beat_index is not None:
            self._last_ppi = self._sample_index - self._last_beat_index
            self._add_interval(self._last_ppi)
        self._last_beat_index = self._sample_index
        self._beat_count += 1
        
        
    def get_last_ppi_ms(self):
        if self._last_ppi is None:
            return None
        return self._last_ppi * 1000 // Sampling.RATE_HZ
    
    
    def get_beat_count(self):
        return self._beat_count


    def get_graph_points(self, count):
        if self._window is None:
            return []
        size = self._window_size
        return [self._window[(self._write_pos + i * size // count) % size]
                for i in range(count)]
    
    
    def _has_signal(self):
        return Analysis.MIN_SIGNAL_AMPLITUDE <= self._amplitude <= Analysis.MAX_SIGNAL_AMPLITUDE

    def _is_steady(self):
        mean_interval = sum(self._intervals) / len(self._intervals)
        spread = max(self._intervals) - min(self._intervals)
        return spread <= mean_interval * Analysis.MAX_PPI_CHANGE_RATIO

    def get_signal_level(self):
        if self._window is None or not self._has_signal() or self.get_bpm() is None:
            return None
        newest = self._window[(self._write_pos - 1) % self._window_size]
        level = (newest - self._low) / (self._high - self._low)
        return min(1.0, max(0.0, level))
    
    
    def _signal_lost(self):
        return (self._sample_index - self._last_beat_index) > self._max_interval
    
    
    def _add_interval(self, interval):
        if interval > self._max_interval:
            self._intervals = []
            return
        self._intervals.append(interval)
        if len(self._intervals) > Analysis.BEATS_TO_AVERAGE:
            self._intervals.pop(0)

