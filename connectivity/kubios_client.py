from time import ticks_ms, ticks_diff

from config import Kubios, KubiosState, Network


class KubiosClient:
    """Sends PPI data to Kubios over MQTT and waits for the analysis, step by step."""

    def __init__(self, mqtt, wifi):
        self._mqtt = mqtt
        self._wifi = wifi
        self._mac = ""
        self._state = KubiosState.IDLE
        self._result = None
        self._sent_ms = 0

    def send(self, ppis):
        """Publish a request with the PPIs (ms) and start waiting for the reply."""
        self._mac = self._wifi.mac().lower()
        self._result = None
        try:
            self._mqtt.publish_json(Network.MQTT_TOPIC_REQ, self._build_request(ppis))
        except OSError:
            self._state = KubiosState.ERROR
            return
        self._sent_ms = ticks_ms()
        self._state = KubiosState.WAITING

    def update(self):
        """Call every frame. Returns the current KubiosState."""
        if self._state == KubiosState.WAITING:
            self._read_responses()
            if self._state == KubiosState.WAITING and self._timed_out():
                self._state = KubiosState.ERROR
        return self._state

    def result(self):
        """The parsed result (a dict keyed by Storage.FIELD_*), or None."""
        return self._result

    def _build_request(self, ppis):
        return {
            Kubios.KEY_MAC: self._mac,
            Kubios.KEY_TYPE: Network.KUBIOS_DATA_TYPE,
            Kubios.KEY_DATA: ppis,
            Kubios.KEY_ANALYSIS: {Kubios.KEY_TYPE: Network.KUBIOS_ANALYSIS_TYPE},
        }

    def _read_responses(self):
        try:
            self._mqtt.poll()
        except OSError:
            self._state = KubiosState.ERROR
            return
        while self._state == KubiosState.WAITING:
            message = self._mqtt.next_message(Network.MQTT_TOPIC_RES)
            if message is None:
                return
            self._handle(message[1])

    def _handle(self, payload):
        """Ignore replies meant for other devices; accept or reject ours."""
        if not self._is_mine(payload):
            return
        self._result = self._parse(payload)
        if self._result is None:
            self._state = KubiosState.ERROR
        else:
            self._state = KubiosState.DONE

    def _is_mine(self, payload):
        if not isinstance(payload, dict):
            return False
        return str(payload.get(Kubios.KEY_MAC, "")).lower() == self._mac

    def _parse(self, payload):
        data = payload.get(Kubios.KEY_DATA)
        if not isinstance(data, dict) or data.get(Kubios.KEY_STATUS) != Kubios.STATUS_OK:
            return None
        analysis = data.get(Kubios.KEY_ANALYSIS, {})
        return {field: analysis[key] for field, key in Kubios.RESULT_FIELDS
                if key in analysis}

    def _timed_out(self):
        return ticks_diff(ticks_ms(), self._sent_ms) > Network.KUBIOS_TIMEOUT_MS