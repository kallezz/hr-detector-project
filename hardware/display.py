from machine import Pin, I2C

from ssd1306 import SSD1306_I2C

from config import Pins, Display as DisplayConfig


class Display:
    """OLED wrapper. The rest of the project never touches I2C or ssd1306 directly."""

    def __init__(self):
        i2c = I2C(
            DisplayConfig.I2C_ID,
            scl=Pin(Pins.OLED_SCL),
            sda=Pin(Pins.OLED_SDA),
            freq=DisplayConfig.I2C_FREQ,
            timeout=DisplayConfig.I2C_TIMEOUT_US,
        )
        self._oled = SSD1306_I2C(
            DisplayConfig.WIDTH,
            DisplayConfig.HEIGHT,
            i2c,
            addr=DisplayConfig.I2C_ADDRESS,
        )

    def clear(self):
        self._oled.fill(0)

    def text(self, string, x, y):
        self._oled.text(string, x, y)
    
    def line(self, x0, y0, x1, y1):
        self._oled.line(x0, y0, x1, y1, DisplayConfig.COLOR_ON)
        
    def blit(self, framebuffer, x, y):
        """Draw a framebuf.FrameBuffer (icon) at x, y."""
        self._oled.blit(framebuffer, x, y)

    def show(self):
        """Send the frame to the OLED. Returns False if the transfer failed.

        A failed transfer only skips this frame. The next show() sends the whole
        buffer again, so a short I2C glitch does not crash the program.
        """
        try:
            self._oled.show()
        except OSError:
            return False
        return True
