class Pins:
    PPG_SENSOR_ADC = 26
    OLED_SDA = 14
    OLED_SCL = 15
    HEARTBEAT_LED = 20
    ENCODER_A = 10
    ENCODER_B = 11
    ENCODER_BUTTON = 12
    BUTTON_SW_0 = 9
    BUTTON_SW_1 = 8
    BUTTON_SW_2 = 7

class Encoder:
    FIFO_SIZE = 30
    FIFO_TYPECODE = 'i'
    TURN_LEFT = -1
    TURN_RIGHT = 1
    BUTTON_DEBOUNCE_MS = 200

class Sampling:
    RATE_HZ = 250
    FIFO_DEPTH = 64          # how many samples you read per batch
    BUTTON_DEBOUNCE_MS = 200
    FIFO_SIZE = 256

class Analysis:
    MIN_PLAUSIBLE_BPM = 30
    MAX_PLAUSIBLE_BPM = 240
    BPM_UPDATE_INTERVAL_S = 3        # criteria: at least once per 5 s
    PEAK_THRESHOLD_RATIO = 0.7       # tune against real data
    MIN_PEAK_DISTANCE_MS = 250
    HRV_WINDOW_S = 30                # criteria: at least 30 s
    SMOOTHING_WINDOW = 5
    THRESHOLD_WINDOW_S = 2          
    THRESHOLD_UPDATE_SAMPLES = 25   
    MIN_SIGNAL_AMPLITUDE = 700
    MAX_SIGNAL_AMPLITUDE = 7000
    BEATS_TO_AVERAGE = 5
    MAX_PPI_CHANGE_RATIO = 0.45
    HRV_TIMEOUT_GRACE_S = 1          # extra wait after the window before giving up
    MIN_PPIS_FOR_HRV = 2

class Display:
    WIDTH = 128
    HEIGHT = 64
    COLOR_ON = 1
    LINE_HEIGHT = 8
    CHAR_WIDTH = 8
    GRAPH_TOP = 16
    GRAPH_HEIGHT = 40
    I2C_ID = 1
    I2C_FREQ = 400000
    I2C_ADDRESS = 0x3C
    I2C_TIMEOUT_US = 200000          # default is 50000; Wi-Fi activity can delay a transfer

class Storage:
    HISTORY_FILE = "history.json"
    HISTORY_MAX_ENTRIES = 5          # at least 3
    USERS_FILE = "users.json"        # cached user list and the selected user
    USERS_KEY = "users"
    SELECTED_KEY = "selected_id"
    USER_ID = "id"                   # keys of one user
    USER_NAME = "name"
    FIELD_TIME = "time"              # keys of one saved measurement
    FIELD_MEAN_HR = "mean_hr"
    FIELD_MEAN_PPI = "mean_ppi"
    FIELD_RMSSD = "rmssd"
    FIELD_SDNN = "sdnn"
    FIELD_SNS = "sns"                # only Kubios results have SNS and PNS
    FIELD_PNS = "pns"
    FIELD_PATIENT = "patient"        # name of who was measured
    FIELD_PATIENT_ID = "patient_id"  # their id in the database, when a user is selected

class Network:
    WIFI_CONNECT_TIMEOUT_MS = 15000
    WIFI_RETRY_COUNT = 3
    MQTT_BROKER_HOST = "192.168.11.253"
    MQTT_PORT = 21883
    MQTT_TOPIC_REQ = "kubios/request"
    MQTT_TOPIC_RES = "kubios/response"
    TOPIC_DEVICES_ADD = "database/devices/add"
    TOPIC_PATIENTS_ADD = "database/patients/add"
    TOPIC_PATIENTS_LIST = "database/patients/list"
    TOPIC_RECORDS_ADD = "database/records/add"
    TOPIC_DB_RESPONSE = "database/response"
    KUBIOS_DATA_TYPE = "RRI"
    KUBIOS_ANALYSIS_TYPE = "readiness"
    NTP_HOST = "pool.ntp.org"
    NTP_TIMEOUT_S = 3
    MQTT_KEEPALIVE_S = 60
    KUBIOS_TIMEOUT_MS = 30000
    DB_TIMEOUT_MS = 5000
    DEVICE_NAME = "HR detector"      # name this device is registered under

class Ntp:
    UNIX_EPOCH_YEAR = 1970
    EPOCH_2000_OFFSET_S = 946684800    # added only on firmware that counts from 2000
    LOCAL_UTC_OFFSET_H = 2
    SECONDS_PER_HOUR = 3600
    TEXT_FORMAT = "{}.{}.{} {:02d}:{:02d}"

class WifiState:
    IDLE = "idle"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    FAILED = "failed"

class KubiosState:
    IDLE = "idle"
    WAITING = "waiting"
    DONE = "done"
    ERROR = "error"

class Kubios:
    KEY_MAC = "mac"
    KEY_TYPE = "type"
    KEY_DATA = "data"
    KEY_ANALYSIS = "analysis"
    KEY_STATUS = "status"
    STATUS_OK = "ok"
    RESULT_FIELDS = (
        (Storage.FIELD_MEAN_HR, "mean_hr_bpm"),
        (Storage.FIELD_MEAN_PPI, "mean_rr_ms"),
        (Storage.FIELD_RMSSD, "rmssd_ms"),
        (Storage.FIELD_SDNN, "sdnn_ms"),
        (Storage.FIELD_SNS, "sns_index"),
        (Storage.FIELD_PNS, "pns_index"),
    )

class PublishState:
    IDLE = "idle"
    WIFI = "wifi"
    TIME = "time"
    MQTT = "mqtt"
    DONE = "done"
    FAILED = "failed"

class Database:
    KEY_MAC = "mac"                  # the API identifies the device by "mac"
    KEY_MESSAGE = "message"
    KEY_DATA = "data"
    KEY_DEVICE_NAME = "device_name"
    KEY_TIMESTAMP = "timestamp"
    KEY_TYPE = "type"
    STATUS_OK = "OK"
    API_ID = "ID"                    # keys in the patient list the API returns
    API_NAME = "Name"
    RECORD_TYPE_HR = "hr"
    RECORD_TYPE_HRV = "hrv"
    RECORD_TYPE_KUBIOS = "kubios"
    # (our field, key in the message). Of these, "patient" and "type" are not
    # in the API docs; "patient_id" links a record to a user.
    RECORD_FIELDS = (
        (Storage.FIELD_PATIENT, "patient"),
        (Storage.FIELD_PATIENT_ID, "patient_id"),
        (Storage.FIELD_MEAN_HR, "mean_hr"),
        (Storage.FIELD_MEAN_PPI, "mean_ppi"),
        (Storage.FIELD_RMSSD, "rmssd"),
        (Storage.FIELD_SDNN, "sdnn"),
        (Storage.FIELD_SNS, "sns"),
        (Storage.FIELD_PNS, "pns"),
    )

class DbState:
    IDLE = "idle"
    WAITING = "waiting"
    DONE = "done"
    ERROR = "error"

class UsersStep:
    LIST = "list"
    CONNECT_WIFI = "connect_wifi"
    CONNECT_MQTT = "connect_mqtt"
    FETCH = "fetch"
    ERROR = "error"

class HrStep:
    MEASURE = "measure"
    SEND = "send"
    RESULT = "result"
    
class HrvStep:
    READY = "ready"
    COLLECT = "collect"
    SEND = "send"
    RESULT = "result"

class KubiosStep:
    CONNECT_WIFI = "connect_wifi"
    SYNC_TIME = "sync_time"
    CONNECT_MQTT = "connect_mqtt"
    READY = "ready"
    COLLECT = "collect"
    SEND = "send"
    RESULT = "result"
    ERROR = "error"

class Input:
    LEFT = "left"
    RIGHT = "right"
    PRESS = "press"

class ScreenId:
    STARTUP = "startup"
    MENU = "menu"
    HEART_RATE = "heart_rate"
    HRV = "hrv"
    KUBIOS = "kubios"
    HISTORY = "history"
    USERS = "users"

class Ui:
    START_SCREEN = ScreenId.STARTUP
    LED_MAX_BRIGHTNESS = 20
    LED_PULSE_MS = 100
    ENCODER_PRESS_LOCKOUT_MS = 250
    ERROR_RETURN_TIMEOUT_MS = 3000
    TEXT_COLUMNS = Display.WIDTH // Display.CHAR_WIDTH
    MENU_ITEMS = ("Measure HR", "HRV analysis", "Kubios", "History", "Users")
    MENU_TARGETS = (ScreenId.HEART_RATE, ScreenId.HRV, ScreenId.KUBIOS, ScreenId.HISTORY, ScreenId.USERS)
    MENU_USER_TEXT = "User: {}"
    NO_USER_TEXT = "none"
    MENU_X = 0
    MENU_CURSOR = ">"
    MENU_ICON_X = 8        # cursor at MENU_X, then icon, then text
    MENU_TEXT_X = 18
    FRAME_INTERVAL_MS = 50
    PATIENT_NAME = "Patient"         # level 4: sent with MQTT data
    HISTORY_ROW_HEIGHT = Display.LINE_HEIGHT   # 6 list rows fit in 64 px
    HISTORY_LIST_ROWS = Display.HEIGHT // HISTORY_ROW_HEIGHT
    HISTORY_RECORD_ROWS = HISTORY_LIST_ROWS - 1    # the last row is Back
    HISTORY_TEXT_X = 0
    HISTORY_BACK_LABEL = "Back"
    HISTORY_EMPTY_TEXT = "No history yet"
    HISTORY_HINT_TEXT = "Press to go back"
    HISTORY_FIELD_FORMAT = "{}: {}"
    HISTORY_NO_USER = "-"
    HISTORY_DATE_CHARS = 5                 # "30.11" from "30.11.2026 14:30"
    HISTORY_LABEL_FORMAT = "{} {}"         # user name and date
    HISTORY_NAME_CHARS = TEXT_COLUMNS - 2 - HISTORY_DATE_CHARS   # minus cursor and space
    HISTORY_FIELDS = (
        ("USER", Storage.FIELD_PATIENT, "{}"),
        ("MEAN HR", Storage.FIELD_MEAN_HR, "{:.0f}"),
        ("MEAN PPI", Storage.FIELD_MEAN_PPI, "{:.0f}"),
        ("RMSSD", Storage.FIELD_RMSSD, "{:.0f}"),
        ("SDNN", Storage.FIELD_SDNN, "{:.0f}"),
        ("SNS", Storage.FIELD_SNS, "{:.3f}"),
        ("PNS", Storage.FIELD_PNS, "{:.3f}"),
    )
    KUBIOS_TITLE = "Kubios"
    KUBIOS_BODY_ROW = 2              # rows are Display.LINE_HEIGHT tall
    KUBIOS_HINT_ROW = 4
    KUBIOS_STATUS_TEXT = {
        KubiosStep.CONNECT_WIFI: "Connecting WiFi",
        KubiosStep.SYNC_TIME: "Syncing time",
        KubiosStep.CONNECT_MQTT: "Connecting MQTT",
        KubiosStep.SEND: "Sending data...",
    }
    KUBIOS_READY_LINES = ("Place finger on", "the sensor, then", "press to start")
    KUBIOS_READY_HINT = "Turn: back"
    KUBIOS_USER_ROW = 5
    KUBIOS_USER_TEXT = "User: {}"
    KUBIOS_COLLECT_FOOTER = "{} / {} s"
    KUBIOS_RESULT_HINT = "Press to go back"
    KUBIOS_ERROR_TITLE = "Error"
    KUBIOS_ERROR_WIFI = "WiFi failed"
    KUBIOS_ERROR_MQTT = "MQTT failed"
    KUBIOS_ERROR_SEND = "No Kubios reply"
    KUBIOS_ERROR_HINT_LINES = ("Press to retry", "or wait to exit")
    USERS_TITLE = "Select user"
    USERS_MAX = HISTORY_LIST_ROWS - 3      # the title, Refresh and Back also need a row
    USERS_EXTRA_ROWS = 2                   # Refresh and Back
    USERS_REFRESH_LABEL = "Refresh"
    USERS_BACK_LABEL = "Back"
    USERS_ACTIVE_MARK = "*"
    USERS_NAME_CHARS = TEXT_COLUMNS - 2    # minus cursor and active mark
    USERS_BODY_ROW = 2
    USERS_HINT_ROW = 4
    USERS_STATUS_TEXT = {
        UsersStep.CONNECT_WIFI: "Connecting WiFi",
        UsersStep.CONNECT_MQTT: "Connecting MQTT",
        UsersStep.FETCH: "Loading users...",
    }
    USERS_ERROR_TITLE = "Error"
    USERS_ERROR_WIFI = "WiFi failed"
    USERS_ERROR_MQTT = "MQTT failed"
    USERS_ERROR_LOAD = "No reply"
    USERS_ERROR_EMPTY = "No users found"
    USERS_ERROR_HINT_LINES = ("Press to retry", "or wait to exit")
    HRV_TITLE = "HRV analysis"
    HRV_BODY_ROW = 2
    HRV_READY_LINES = ("Place finger on", "the sensor then", "press to start")
    HRV_READY_HINT = "Turn: back"
    HR_TITLE = "Heart rate"
    HR_MEASURE_HINT = "Press to send"
    HR_BACK_HINT = "Press to go back"
    HR_STATUS_ROW = 2
    HRV_SENDING_TEXT = "Sending data..."
    HRV_SENT_TEXT = "Data sent"
    HRV_NOT_SENT_TEXT = "Not sent"
    HRV_STATUS_ROW = 6
    PUBLISH_STATUS_TEXT = {
        PublishState.WIFI: "Connecting WiFi",
        PublishState.TIME: "Syncing time",
        PublishState.MQTT: "Sending data...",
    }

class Icons:
    SIZE = 8

class StartupAnim:
    HEART_SCALE = 1.4
    HEART_GAP = 0.6              # bottom opening width
    HEART_STEPS = 48
    HEART_Y_OFFSET = 2.5
    PULSES_PER_SIDE = 2
    MARGIN = 6                   # clear space between pulses and the heart
    INTERPOLATION_STEP = 4       # keeps the drawing speed even
    PULSE_WIDTH = 6
    PULSE_SLOT_MARGIN = 2
    PULSE_MIN_HEIGHT = 5
    PULSE_MAX_HEIGHT = 12
    SEGMENTS_PER_FRAME = 4       # segments revealed per App frame
    HOLD_MS = 1000               # pause on the finished drawing