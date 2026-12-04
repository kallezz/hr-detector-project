from time import ticks_diff, ticks_ms

from config import (DbState, Display, Input, Network, ScreenId, Storage, Ui,
                    UsersStep, WifiState)
from ui.screen import Screen


class UsersScreen(Screen):
    """Pick the active user.

    The list is cached on the device, so choosing works without Wi-Fi.
    "Refresh" loads the list again from the database API.
    """

    def __init__(self, wifi, mqtt, loader, store):
        self._wifi = wifi
        self._mqtt = mqtt
        self._loader = loader
        self._store = store
        self._users = []
        self._active_id = None
        self._row = 0
        self._step = UsersStep.LIST
        self._error_text = ""
        self._error_ms = 0
        self._updaters = {
            UsersStep.LIST: self._update_idle,
            UsersStep.CONNECT_WIFI: self._update_wifi,
            UsersStep.CONNECT_MQTT: self._update_mqtt,
            UsersStep.FETCH: self._update_fetch,
            UsersStep.ERROR: self._update_error,
        }
        self._drawers = {
            UsersStep.LIST: self._draw_list,
            UsersStep.CONNECT_WIFI: self._draw_status,
            UsersStep.CONNECT_MQTT: self._draw_status,
            UsersStep.FETCH: self._draw_status,
            UsersStep.ERROR: self._draw_error,
        }

    def enter(self):
        """Show the cached users; with none cached, load them straight away."""
        self._users = self._store.users()[:Ui.USERS_MAX]
        self._load_active()
        if self._users:
            self._step = UsersStep.LIST
        else:
            self._start_refresh()

    def exit(self):
        self._mqtt.disconnect()

    def handle_input(self, event):
        if self._step == UsersStep.LIST:
            return self._handle_list_input(event)
        if self._step == UsersStep.ERROR and event == Input.PRESS:
            self._start_refresh()
            return None
        if event == Input.PRESS:
            return ScreenId.MENU
        return None

    def update(self):
        return self._updaters[self._step]()

    def draw(self, display):
        display.clear()
        self._drawers[self._step](display)
        display.show()

    def _load_active(self):
        """Read the selected user once, and put the cursor on it."""
        selected = self._store.selected()
        self._active_id = None if selected is None else selected[Storage.USER_ID]
        self._row = 0
        for index, user in enumerate(self._users):
            if user[Storage.USER_ID] == self._active_id:
                self._row = index

    def _handle_list_input(self, event):
        """Turn moves the cursor, a press picks the row."""
        row_count = len(self._users) + Ui.USERS_EXTRA_ROWS
        if event == Input.RIGHT:
            self._row = (self._row + 1) % row_count
        elif event == Input.LEFT:
            self._row = (self._row - 1) % row_count
        elif event == Input.PRESS:
            return self._press_row()
        return None

    def _press_row(self):
        if self._row < len(self._users):
            self._store.select(self._users[self._row])
            return ScreenId.MENU
        if self._row == len(self._users):
            self._start_refresh()
            return None
        return ScreenId.MENU

    def _start_refresh(self):
        self._mqtt.disconnect()
        self._wifi.start()
        self._step = UsersStep.CONNECT_WIFI

    def _update_idle(self):
        return None

    def _update_wifi(self):
        state = self._wifi.update()
        if state == WifiState.CONNECTED:
            self._step = UsersStep.CONNECT_MQTT
        elif state == WifiState.FAILED:
            self._fail(Ui.USERS_ERROR_WIFI)
        return None

    def _update_mqtt(self):
        """Blocks while connecting to the broker."""
        if self._mqtt.connect([Network.TOPIC_DB_RESPONSE]):
            self._loader.request_users()
            self._step = UsersStep.FETCH
        else:
            self._fail(Ui.USERS_ERROR_MQTT)
        return None

    def _update_fetch(self):
        state = self._loader.update()
        if state == DbState.DONE:
            self._finish_refresh()
        elif state == DbState.ERROR:
            self._fail(Ui.USERS_ERROR_LOAD)
        return None

    def _finish_refresh(self):
        users = self._loader.users()
        if not users:
            self._fail(Ui.USERS_ERROR_EMPTY)
            return
        self._store.save_users(users)
        self._mqtt.disconnect()
        self._users = users[:Ui.USERS_MAX]
        self._load_active()
        self._step = UsersStep.LIST

    def _update_error(self):
        """After the timeout, return to the menu (a press retries instead)."""
        waited_ms = ticks_diff(ticks_ms(), self._error_ms)
        if waited_ms >= Ui.ERROR_RETURN_TIMEOUT_MS:
            return ScreenId.MENU
        return None

    def _fail(self, text):
        self._error_text = text
        self._error_ms = ticks_ms()
        self._step = UsersStep.ERROR

    def _draw_list(self, display):
        display.text(Ui.USERS_TITLE, Ui.MENU_X, 0)
        labels = [self._user_label(user) for user in self._users]
        labels.append(Ui.USERS_REFRESH_LABEL)
        labels.append(Ui.USERS_BACK_LABEL)
        for index, label in enumerate(labels):
            cursor = Ui.MENU_CURSOR if index == self._row else " "
            display.text(cursor + label, Ui.MENU_X, (index + 1) * Display.LINE_HEIGHT)

    def _user_label(self, user):
        """The name, marked with a star when it is the active user."""
        mark = Ui.USERS_ACTIVE_MARK if user[Storage.USER_ID] == self._active_id else " "
        return mark + user[Storage.USER_NAME][:Ui.USERS_NAME_CHARS]

    def _draw_status(self, display):
        display.text(Ui.USERS_TITLE, Ui.MENU_X, 0)
        text = Ui.USERS_STATUS_TEXT[self._step]
        display.text(text, Ui.MENU_X, Ui.USERS_BODY_ROW * Display.LINE_HEIGHT)

    def _draw_error(self, display):
        display.text(Ui.USERS_ERROR_TITLE, Ui.MENU_X, 0)
        display.text(self._error_text, Ui.MENU_X, Ui.USERS_BODY_ROW * Display.LINE_HEIGHT)
        for index, line in enumerate(Ui.USERS_ERROR_HINT_LINES):
            row = Ui.USERS_HINT_ROW + index
            display.text(line, Ui.MENU_X, row * Display.LINE_HEIGHT)