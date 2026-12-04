from config import Display, Ui


def draw_record(display, title, record, hint):
    """Draw one measurement: a title line, one line per value it has, and a hint.

    Used for saved history entries and for fresh Kubios results. Lines are
    clipped to the display width. The hint is left out when the values fill
    every row (a record with a user name and all Kubios values has seven).
    """
    display.text(title[:Ui.TEXT_COLUMNS], Ui.HISTORY_TEXT_X, 0)
    row = 1
    for label, key, number_format in Ui.HISTORY_FIELDS:
        value = record.get(key)
        if value is None:
            continue
        line = Ui.HISTORY_FIELD_FORMAT.format(label, number_format.format(value))
        display.text(line[:Ui.TEXT_COLUMNS], Ui.HISTORY_TEXT_X, row * Display.LINE_HEIGHT)
        row += 1
    if row < Ui.HISTORY_LIST_ROWS:
        display.text(hint, Ui.HISTORY_TEXT_X, Display.HEIGHT - Display.LINE_HEIGHT)