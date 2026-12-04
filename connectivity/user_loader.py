from time import ticks_diff, ticks_ms

from config import Database, DbState, Network, Storage


class UserLoader:
    """Loads the list of users (patients) from the database API over MQTT."""

    def __init__(self, mqtt, wifi):
        self._mqtt = mqtt
        self._wifi = wifi
        self._mac = ""
        self._state = DbState.IDLE
        self._users = []
        self._sent_ms = 0

    def request_users(self):
        """Register this device (repeating it is harmless), then ask for the users."""
        self._mac = self._wifi.mac().lower()
        self._users = []
        device = {Database.KEY_MAC: self._mac, Database.KEY_DEVICE_NAME: Network.DEVICE_NAME}
        try:
            self._mqtt.publish_json(Network.TOPIC_DEVICES_ADD, device)
            self._mqtt.publish_json(Network.TOPIC_PATIENTS_LIST, {Database.KEY_MAC: self._mac})
        except OSError:
            self._state = DbState.ERROR
            return
        self._sent_ms = ticks_ms()
        self._state = DbState.WAITING

    def update(self):
        """Call every frame. Returns the current DbState."""
        if self._state == DbState.WAITING:
            self._read_responses()
            if self._state == DbState.WAITING and self._timed_out():
                self._state = DbState.ERROR
        return self._state

    def users(self):
        """The users from the last successful request, as {"id", "name"} dicts."""
        return self._users

    def _read_responses(self):
        try:
            self._mqtt.poll()
        except OSError:
            self._state = DbState.ERROR
            return
        while self._state == DbState.WAITING:
            message = self._mqtt.next_message(Network.TOPIC_DB_RESPONSE)
            if message is None:
                return
            self._handle(message[1])

    def _handle(self, payload):
        """Use the patient list meant for this device; ignore every other reply."""
        if not isinstance(payload, dict):
            return
        if str(payload.get(Database.KEY_MAC, "")).lower() != self._mac:
            return
        data = payload.get(Database.KEY_DATA)
        if payload.get(Database.KEY_MESSAGE) == Database.STATUS_OK and isinstance(data, list):
            self._users = self._parse_users(data)
            self._state = DbState.DONE

    @staticmethod
    def _parse_users(patients):
        users = []
        for patient in patients:
            if isinstance(patient, dict) and Database.API_ID in patient and Database.API_NAME in patient:
                users.append({Storage.USER_ID: patient[Database.API_ID],
                              Storage.USER_NAME: str(patient[Database.API_NAME])})
        return users

    def _timed_out(self):
        return ticks_diff(ticks_ms(), self._sent_ms) > Network.DB_TIMEOUT_MS