from config import Input, ScreenId, Storage, Ui
from storage.history_store import HistoryStore
from ui.assets.record_view import draw_record
from ui.screen import Screen


class HistoryScreen(Screen):
    def __init__(self):
        self._store = HistoryStore()
        self._records = []
        self._selected_index = 0
        self._open_record = None      # the measurement on the detail page

    def enter(self):
        self._records = self._store.load()[:Ui.HISTORY_RECORD_ROWS]
        self._selected_index = 0
        self._open_record = None

    def handle_input(self, event):
        if self._open_record is not None:
            return self._handle_detail_input(event)
        return self._handle_list_input(event)

    def draw(self, display):
        display.clear()
        if self._open_record is not None:
            self._draw_detail(display)
        else:
            self._draw_list(display)
        display.show()

    def _handle_detail_input(self, event):
        """On the detail page a press goes back to the list."""
        if event == Input.PRESS:
            self._open_record = None
        return None

    def _handle_list_input(self, event):
        row_count = len(self._row_labels())
        if event == Input.RIGHT:
            self._selected_index = (self._selected_index + 1) % row_count
        elif event == Input.LEFT:
            self._selected_index = (self._selected_index - 1) % row_count
        elif event == Input.PRESS:
            return self._press_selected_row()
        return None

    def _press_selected_row(self):
        if self._selected_index == len(self._records):
            return ScreenId.MENU
        self._open_record = self._records[self._selected_index]
        return None

    def _row_labels(self):
        labels = [self._label(record) for record in self._records]
        labels.append(Ui.HISTORY_BACK_LABEL)
        return labels

    @staticmethod
    def _label(record):
        """User name and date, short enough for one row together with the cursor."""
        name = record.get(Storage.FIELD_PATIENT, Ui.HISTORY_NO_USER)
        date = record.get(Storage.FIELD_TIME, "")[:Ui.HISTORY_DATE_CHARS]
        return Ui.HISTORY_LABEL_FORMAT.format(name[:Ui.HISTORY_NAME_CHARS], date)

    def _draw_list(self, display):
        first_row = 0
        if not self._records:
            display.text(Ui.HISTORY_EMPTY_TEXT, Ui.MENU_X, 0)
            first_row = 1
        for index, label in enumerate(self._row_labels()):
            cursor = Ui.MENU_CURSOR if index == self._selected_index else " "
            row_y = (index + first_row) * Ui.HISTORY_ROW_HEIGHT
            display.text(cursor + label, Ui.MENU_X, row_y)

    def _draw_detail(self, display):
        record = self._open_record
        draw_record(display, record.get(Storage.FIELD_TIME, ""), record, Ui.HISTORY_HINT_TEXT)