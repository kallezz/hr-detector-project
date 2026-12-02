from analysis.measurement import Measurement
from analysis.ppi_recorder import PpiRecorder
from analysis.threshold import PeakDetector
from config import Pins, ScreenId, Ui
from hardware.display import Display
from hardware.encoder import Encoder
from hardware.ppg_sampler import PpgSampler
from hardware.ppg_sensor import PPGSensor
from led import Led
from ui.app import App
from ui.screens.startup import StartupScreen
from ui.screens.menu import MenuScreen
from ui.screens.placeholder import PlaceholderScreen
from ui.screens.heart_rate import HeartRateScreen
from ui.screens.hrv import HrvScreen
from ui.screens.history import HistoryScreen


def build_measurement():
    """One shared pipeline: sensor, sampler, beat detector and PPI recorder."""
    sampler = PpgSampler(PPGSensor())
    return Measurement(sampler, PeakDetector(), PpiRecorder())


def build_screens(measurement, led):
    screens = {
        ScreenId.STARTUP: StartupScreen(),
        ScreenId.MENU: MenuScreen(),
        ScreenId.HEART_RATE: HeartRateScreen(measurement, led),
        ScreenId.HRV: HrvScreen(measurement, led),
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