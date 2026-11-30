import json

from umqtt.simple import MQTTClient

from config import Network


class MqttClient:
    """Thin MQTT wrapper. The callback only stores messages; screens read them later."""

    def __init__(self, client_id):
        self._client = MQTTClient(
            client_id, Network.MQTT_BROKER_HOST,
            port=Network.MQTT_PORT, keepalive=Network.MQTT_KEEPALIVE_S,
        )
        self._client.set_callback(self._on_message)
        self._messages = []

    def connect(self, topics):
        """Connect and subscribe. Returns False if the broker can't be reached."""
        try:
            self._client.connect()
            for topic in topics:
                self._client.subscribe(topic)
        except OSError:
            return False
        return True

    def publish_json(self, topic, data):
        self._client.publish(topic, json.dumps(data))

    def poll(self):
        """Check for incoming messages (non-blocking)."""
        self._client.check_msg()

    def next_message(self, topic=None):
        """Return (topic, decoded JSON) for the oldest unread message on topic, or None."""
        for index, (message_topic, payload) in enumerate(self._messages):
            if topic is None or message_topic == topic:
                del self._messages[index]
                return message_topic, self._decode(payload)
        return None

    @staticmethod
    def _decode(payload):
        try:
            return json.loads(payload)
        except ValueError:
            return None

    def _on_message(self, topic, payload):
        self._messages.append((topic.decode(), payload))