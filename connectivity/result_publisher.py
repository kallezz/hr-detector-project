from config import Database, Network, PublishState, WifiState


class ResultPublisher:
    """Sends one measurement result (HR or HRV)"""

    def __init__(self, wifi, mqtt, clock):
        self._wifi = wifi
        self._mqtt = mqtt
        self._clock = clock
        self._record = None
        self._record_type = None
        self._state = PublishState.IDLE
        self._steps = {
            PublishState.WIFI: self._update_wifi,
            PublishState.TIME: self._update_time,
            PublishState.MQTT: self._update_mqtt,
        }

    def start(self, record, record_type):
        """Begin sending record (a dict keyed by Storage.FIELD_*) as record_type."""
        self._record = record
        self._record_type = record_type
        self._wifi.start()
        self._state = PublishState.WIFI

    def update(self):
        """Call every frame. Returns the current PublishState."""
        step = self._steps.get(self._state)
        if step is not None:
            step()
        return self._state

    def cancel(self):
        """Stop sending and close the connection. Safe to call at any time."""
        self._mqtt.disconnect()
        self._state = PublishState.IDLE

    def _update_wifi(self):
        state = self._wifi.update()
        if state == WifiState.CONNECTED:
            self._state = PublishState.TIME
        elif state == WifiState.FAILED:
            self._state = PublishState.FAILED

    def _update_time(self):
        """Blocks for up to Network.NTP_TIMEOUT_S. A failed sync is tolerated."""
        if not self._clock.is_synced():
            self._clock.sync()
        self._state = PublishState.MQTT

    def _update_mqtt(self):
        """Blocks while connecting. Publishes the record, then closes the connection."""
        if not self._mqtt.connect([Network.TOPIC_DB_RESPONSE]):
            self._state = PublishState.FAILED
            return
        try:
            self._mqtt.publish_json(Network.TOPIC_RECORDS_ADD, self._build_message())
            self._state = PublishState.DONE
        except OSError:
            self._state = PublishState.FAILED
        self._mqtt.disconnect()

    def _build_message(self):
        """The record with database key names, the device id and the time when known."""
        message = {key: self._record[field] for field, key in Database.RECORD_FIELDS
                   if field in self._record}
        message[Database.KEY_DEVICE] = self._wifi.mac()
        message[Database.KEY_TYPE] = self._record_type
        if self._clock.is_synced():
            message[Database.KEY_TIMESTAMP] = self._clock.unix_timestamp()
        return message