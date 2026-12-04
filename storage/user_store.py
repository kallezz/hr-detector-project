import json

from config import Storage


class UserStore:
    """Keeps the cached user list and the selected user in a JSON file.

    A user is a dict like {"id": 2, "name": "Kalle"}.
    """

    def __init__(self, path=Storage.USERS_FILE):
        self._path = path

    def users(self):
        """The cached users (an empty list when nothing is cached)."""
        users = self._load().get(Storage.USERS_KEY, [])
        return [user for user in users if self._is_user(user)]

    def save_users(self, users):
        """Replace the cached list. The selection stays if that user still exists."""
        data = self._load()
        data[Storage.USERS_KEY] = users
        if self._find(users, data.get(Storage.SELECTED_KEY)) is None:
            data.pop(Storage.SELECTED_KEY, None)
        return self._write(data)

    def selected(self):
        """The selected user, or None."""
        data = self._load()
        return self._find(self.users(), data.get(Storage.SELECTED_KEY))

    def select(self, user):
        """Remember which user is active. Returns False if it could not be saved."""
        data = self._load()
        data[Storage.SELECTED_KEY] = user[Storage.USER_ID]
        return self._write(data)

    def _load(self):
        """The file contents; a missing, empty or broken file counts as empty."""
        try:
            with open(self._path) as users_file:
                data = json.load(users_file)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write(self, data):
        try:
            with open(self._path, "w") as users_file:
                json.dump(data, users_file)
        except OSError:
            return False
        return True

    @staticmethod
    def _is_user(user):
        return (isinstance(user, dict) and Storage.USER_ID in user
                and isinstance(user.get(Storage.USER_NAME), str))

    @staticmethod
    def _find(users, user_id):
        for user in users:
            if user.get(Storage.USER_ID) == user_id:
                return user
        return None