import time

from config import Network
from connectivity.mqtt_client import MqttClient
from connectivity.wifi_manager import WifiManager

FAKE_RRI = [820, 835, 810, 845, 830, 815, 840, 825] * 5
WAIT_S = 30

wifi = WifiManager()
wifi.start()
while wifi.update() == "connecting":
    time.sleep_ms(200)
print("wifi:", wifi.update(), wifi.mac())

from connectivity.ntp_time import NtpTime

clock = NtpTime()
print("ntp:", clock.sync(), clock.unix_timestamp(), clock.local_text())

mqtt = MqttClient("debug-" + wifi.mac())
print("mqtt:", mqtt.connect([Network.MQTT_TOPIC_RES]))

from config import KubiosState
from connectivity.kubios_client import KubiosClient

kubios = KubiosClient(mqtt, wifi.mac())
kubios.send(FAKE_RRI)
while kubios.update() == KubiosState.WAITING:
    time.sleep_ms(200)
print(kubios.update(), kubios.result())