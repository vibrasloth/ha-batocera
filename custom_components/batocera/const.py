"""Constants for the Batocera integration."""

DOMAIN = "batocera"

DEFAULT_PORT = 1234
DEFAULT_SCAN_INTERVAL = 10  # seconds
SYSTEMS_REFRESH_INTERVAL = 600  # seconds

CONF_SCAN_INTERVAL = "scan_interval"

EVENT_GAME_STARTED = "batocera_game_started"
EVENT_GAME_STOPPED = "batocera_game_stopped"

# Order of preference for the "now playing" picture.
PICTURE_KEYS = ("thumbnail", "image", "marquee", "titleshot", "fanart")

# Metadata keys from the running game exposed as sensor attributes.
GAME_ATTRIBUTES = (
    "genre",
    "developer",
    "publisher",
    "releasedate",
    "players",
    "rating",
    "emulator",
    "core",
    "lang",
    "region",
    "playcount",
    "lastplayed",
    "gametime",
    "favorite",
    "desc",
)
