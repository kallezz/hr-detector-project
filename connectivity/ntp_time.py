import ntptime
from time import gmtime, localtime, time

from config import Network, Ntp


class NtpTime:
    """Syncs the Pico clock over NTP and provides timestamps for storage and MQTT."""

    def __init__(self):
        self._synced = False

    def sync(self):
        """Set the clock from the NTP server. Needs Wi-Fi. Returns True on success."""
        ntptime.host = Network.NTP_HOST
        ntptime.timeout = Network.NTP_TIMEOUT_S
        try:
            ntptime.settime()
        except OSError:
            return False
        self._synced = True
        return True

    def is_synced(self):
        return self._synced

    def unix_timestamp(self):
        """Seconds since 1970 (UTC), for the database records."""
        return time() + self._epoch_offset_s()

    @staticmethod
    def _epoch_offset_s():
        """Firmware epoch is 1970 on some builds and 2000 on others; detect it."""
        if gmtime(0)[0] == Ntp.UNIX_EPOCH_YEAR:
            return 0
        return Ntp.EPOCH_2000_OFFSET_S

    def local_text(self):
        """Local date and time as text, for the history list."""
        offset_s = Ntp.LOCAL_UTC_OFFSET_H * Ntp.SECONDS_PER_HOUR
        year, month, day, hour, minute = localtime(time() + offset_s)[:5]
        return Ntp.TEXT_FORMAT.format(day, month, year, hour, minute)