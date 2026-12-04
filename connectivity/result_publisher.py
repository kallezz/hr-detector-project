from config import Database, Network, PublishState, WifiState


class ResultPublisher:
    """Sends one measurement result (HR, HRV or Kubios) to the database over MQTT."""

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

    def publish_now(self, record, record_type):
        """Publish over a connection that is already open (the Kubios screen has one).

        Returns False when nothing was sent: no synced clock, or the send failed.
        """
        if not self._clock.is_synced():
            return False
        message = self._build_message(record, record_type)
        try:
            self._mqtt.publish_json(Network.TOPIC_RECORDS_ADD, message)
        except OSError:
            return False
        return True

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
        if not self._clock.is_synced():
            self._state = PublishState.FAILED    # the API drops records without a timestamp
            return
        if not self._mqtt.connect([Network.TOPIC_DB_RESPONSE]):
            self._state = PublishState.FAILED
            return
        try:
            self._mqtt.publish_json(Network.TOPIC_RECORDS_ADD,
                                    self._build_message(self._record, self._record_type))
            self._state = PublishState.DONE
        except OSError:
            self._state = PublishState.FAILED
        self._mqtt.disconnect()

    def _build_message(self, record, record_type):
        """The record with database key names, the device's mac and the time."""
        message = {key: record[field] for field, key in Database.RECORD_FIELDS
                   if field in record}
        message[Database.KEY_MAC] = self._wifi.mac()
        message[Database.KEY_TYPE] = record_type
        message[Database.KEY_TIMESTAMP] = self._clock.unix_timestamp()
        return message