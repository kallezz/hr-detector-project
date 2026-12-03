from analysis.measurement import Measurement
from analysis.ppi_recorder import PpiRecorder
from analysis.threshold import PeakDetector
from config import Pins, ScreenId, Ui
from connectivity.kubios_client import KubiosClient
from connectivity.mqtt_client import MqttClient
from connectivity.ntp_time import NtpTime
from connectivity.wifi_manager import WifiManager
from hardware.display import Display
from hardware.encoder import Encoder
from hardware.ppg_sampler import PpgSampler
from hardware.ppg_sensor import PPGSensor
from led import Led
from storage.history_store import HistoryStore
from ui.app import App
from ui.screens.startup import StartupScreen
from ui.screens.menu import MenuScreen
from ui.screens.placeholder import PlaceholderScreen
from ui.screens.heart_rate import HeartRateScreen
from ui.screens.hrv import HrvScreen
from ui.screens.history import HistoryScreen
from ui.screens.kubios import KubiosScreen
from connectivity.result_publisher import ResultPublisher


def build_measurement():
    """One shared pipeline: sensor, sampler, beat detector and PPI recorder."""
    sampler = PpgSampler(PPGSensor())
    return Measurement(sampler, PeakDetector(), PpiRecorder())


def build_network_screens(measurement, led):
    """The HR, HRV and Kubios screens share one Wi-Fi, MQTT, clock and history object."""
    wifi = WifiManager()
    mqtt = MqttClient()
    clock = NtpTime()
    store = HistoryStore()
    publisher = ResultPublisher(wifi, mqtt, clock)
    heart_rate = HeartRateScreen(measurement, led, publisher)
    hrv = HrvScreen(measurement, led, publisher, clock, store)
    kubios = KubiosScreen(measurement, led, wifi, mqtt, KubiosClient(mqtt, wifi), clock, store)
    return heart_rate, hrv, kubios


def build_screens(measurement, led):
    hr_screen, hrv_screen, kubios_screen = build_network_screens(measurement, led)
    screens = {
        ScreenId.STARTUP: StartupScreen(),
        ScreenId.MENU: MenuScreen(),
        ScreenId.HEART_RATE: hr_screen,
        ScreenId.HRV: hrv_screen,
        ScreenId.KUBIOS: kubios_screen,
        ScreenId.HISTORY: HistoryScreen(),
    }
    for screen_id, title in zip(Ui.MENU_TARGETS, Ui.MENU_ITEMS):
        if screen_id not in screens:
            screens[screen_id] = PlaceholderScreen(title)
    return screens


def main():
    encoder = Encoder()
    display = Display()
    led = Led(Pins.HEARTBEAT_LED)
    App(encoder, display, build_screens(build_measurement(), led)).run()


main()