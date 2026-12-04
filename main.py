from analysis.measurement import Measurement
from analysis.ppi_recorder import PpiRecorder
from analysis.threshold import PeakDetector
from config import Pins, ScreenId
from connectivity.kubios_client import KubiosClient
from connectivity.mqtt_client import MqttClient
from connectivity.ntp_time import NtpTime
from connectivity.result_publisher import ResultPublisher
from connectivity.user_loader import UserLoader
from connectivity.wifi_manager import WifiManager
from hardware.display import Display
from hardware.encoder import Encoder
from hardware.ppg_sampler import PpgSampler
from hardware.ppg_sensor import PPGSensor
from led import Led
from storage.history_store import HistoryStore
from storage.measurement_saver import MeasurementSaver
from storage.user_store import UserStore
from ui.app import App
from ui.screens.heart_rate import HeartRateScreen
from ui.screens.history import HistoryScreen
from ui.screens.hrv import HrvScreen
from ui.screens.kubios import KubiosScreen
from ui.screens.menu import MenuScreen
from ui.screens.startup import StartupScreen
from ui.screens.users import UsersScreen


def build_measurement():
    """One shared pipeline: sensor, sampler, beat detector and PPI recorder."""
    sampler = PpgSampler(PPGSensor())
    return Measurement(sampler, PeakDetector(), PpiRecorder())


def build_screens(measurement, led):
    """All screens. Wi-Fi, the MQTT client, the clock and the user store are shared."""
    wifi, mqtt, clock = WifiManager(), MqttClient(), NtpTime()
    users = UserStore()
    saver = MeasurementSaver(HistoryStore(), users, clock)
    publisher = ResultPublisher(wifi, mqtt, clock)
    kubios = KubiosClient(mqtt, wifi)
    return {
        ScreenId.STARTUP: StartupScreen(),
        ScreenId.MENU: MenuScreen(users),
        ScreenId.HEART_RATE: HeartRateScreen(measurement, led, publisher, saver),
        ScreenId.HRV: HrvScreen(measurement, led, publisher, saver),
        ScreenId.KUBIOS: KubiosScreen(measurement, led, wifi, mqtt, kubios, clock, publisher, saver),
        ScreenId.HISTORY: HistoryScreen(),
        ScreenId.USERS: UsersScreen(wifi, mqtt, UserLoader(mqtt, wifi), users),
    }


def main():
    encoder = Encoder()
    display = Display()
    led = Led(Pins.HEARTBEAT_LED)
    App(encoder, display, build_screens(build_measurement(), led)).run()


main()