from config import Storage, Ui


class MeasurementSaver:
    """Prepares a result for saving: who was measured, and when. Stores it in the history.

    The heart rate, HRV and Kubios screens all use it, so the rules live here once.
    """

    def __init__(self, history, users, clock):
        self._history = history
        self._users = users
        self._clock = clock

    def user_name(self):
        """Name of the selected user, or the "no user" text."""
        user = self._users.selected()
        if user is None:
            return Ui.NO_USER_TEXT
        return user[Storage.USER_NAME]

    def tag(self, record):
        """Add who was measured: the selected user, or the default patient name.

        Only a selected user has a database id, so only then is patient_id added.
        """
        user = self._users.selected()
        if user is None:
            record[Storage.FIELD_PATIENT] = Ui.PATIENT_NAME
        else:
            record[Storage.FIELD_PATIENT] = user[Storage.USER_NAME]
            record[Storage.FIELD_PATIENT_ID] = user[Storage.USER_ID]
        return record

    def save(self, record):
        """Add the time and store the record in the history.

        Returns False without a synced clock (no valid timestamp) or when the
        file cannot be written.
        """
        if not self._clock.is_synced():
            return False
        record[Storage.FIELD_TIME] = self._clock.local_text()
        return self._history.save(record)