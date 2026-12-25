"""Constants for the Fichero printer integration (D11s labels, A4 pages)."""

DOMAIN = "fichero_printer"
PLATFORMS = ["binary_sensor", "button", "number", "select", "sensor"]
VERSION = "0.9.0"

CONF_ADDRESS = "address"
CONF_SWITCHBOT_ENTITY = "switchbot_entity"
CONF_STARTUP_DELAY = "startup_delay"
CONF_LABEL_LENGTH = "label_length"
CONF_DENSITY = "density"
CONF_POWER_OFF_ON_DISCONNECT = "power_off_on_disconnect"
CONF_OFFSET = "offset_mm"
CONF_MODEL = "model"
CONF_MARGIN = "margin_mm"
CONF_FONT_SIZE = "font_size"
CONF_CHANNEL = "channel"
CONF_CHUNK_DELAY = "chunk_delay_ms"
CONF_A4_PROTOCOL = "a4_protocol"
CONF_A4_WIDTH = "a4_width"
CONF_WRITE_MODE = "write_mode"
CONF_A4_BANDS = "a4_bands"
CONF_A4_FEED = "a4_feed"
CONF_FEED = "feed_mm"
CONF_IDLE_OFF = "idle_off_minutes"

MODEL_D11S = "d11s"
MODEL_A4 = "a4"
MODEL_AUTO = "auto"
MODELS = (MODEL_D11S, MODEL_A4)
MODEL_LABELS = {MODEL_D11S: "D11s", MODEL_A4: "A4 (6181)"}
# Parts of the Bluetooth name that identify a model, e.g. FICHERO_5836 and
# FICHERO_6181_BLE.
MODEL_NAME_HINTS = {MODEL_D11S: ("5836", "d11s"), MODEL_A4: ("6181",)}
DEFAULT_NAMES = {MODEL_D11S: "Fichero D11s", MODEL_A4: "Fichero A4"}

DEFAULT_STARTUP_DELAY = 3.0
DEFAULT_LABEL_LENGTH = 30
DEFAULT_DENSITY = 2
DEFAULT_OFFSET = 0.0
# Shifting by more than this would push content off a 30 mm label.
MAX_OFFSET_MM = 5.0
DEFAULT_MARGIN = 6.0
MAX_MARGIN = 30.0
DEFAULT_FONT_SIZE = 12
MIN_FONT_SIZE = 6
MAX_FONT_SIZE = 72
# Bluetooth write/notify channels to try first: automatic, or one pair.
CHANNELS = ("auto", "2af1", "ff02", "issc")
# Pause per 200 bytes sent to the A4 printer. Any pause starves it: it then
# prints faint dotted copies of rows from about 12 mm earlier.
DEFAULT_CHUNK_DELAY = 0
# A4 job sequences: "app" as the vendor app/Fichero Studio sends it, "web" as
# the web tool for the 6181 does.
A4_PROTOCOLS = ("app", "web")
WRITE_MODES = ("fast", "safe")
# How an A4 page is sent: as one raster, as 30 mm bands in one job, or as
# bands with a job each (waiting for the printer in between). All three
# printed correctly on a FICHERO_6181.
A4_BAND_MODES = ("single", "stream", "jobs")
# How the paper is fed after a page: with the printer's feed command or with
# blank rows in the raster.
A4_FEED_MODES = ("command", "rows")
# Paper fed after an A4 page so that its last row clears the tear bar.
DEFAULT_FEED = 20
MAX_FEED = 60
# Minutes without a job until the printer is switched off; 0 leaves it on.
DEFAULT_IDLE_OFF = 30
MAX_IDLE_OFF = 240
# The A4 printer has five darkness levels, the D11s three.
DENSITY_LEVELS = {MODEL_D11S: 3, MODEL_A4: 5}

SERVICE_CONNECT = "connect"
SERVICE_DISCONNECT = "disconnect"
SERVICE_PRINT = "print_label"
SERVICE_SAVE_FAVORITE = "save_favorite"
SERVICE_DELETE_FAVORITE = "delete_favorite"
SERVICE_CALIBRATE_GAP = "calibrate_gap"

WS_PREVIEW = f"{DOMAIN}/preview"
WS_ICONS = f"{DOMAIN}/icons"

CARD_URL = "/fichero-printer/fichero-printer-card.js"
