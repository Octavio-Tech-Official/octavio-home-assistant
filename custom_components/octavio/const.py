"""Constants for the Octavio integration."""

DOMAIN = "octavio"

DEFAULT_PORT = 8091

# Products served by the device service (info "model", mDNS TXT "model").
MODELS = {"bridge": "Bridge", "streamg2": "StreamG2"}
CONF_TOKEN = "token"

# Info (names, icons) is re-read this often: the user can rename presets in the app.
INFO_REFRESH_SECONDS = 60

PRESET_IDS = ("1", "2", "3")
PRESET_NONE = "none"

PRESET_CUSTOM = "custom"

# Labels built in code (mixed with free names, so not translatable by Home
# Assistant); they follow the language set in Home Assistant.
MODIFIED_LABELS = {
    "de": "Geänderte Einstellungen",
    "en": "Modified settings",
    "es": "Ajustes modificados",
    "fr": "Réglages modifiés",
    "it": "Impostazioni modificate",
    "nl": "Gewijzigde instellingen",
    "pl": "Zmienione ustawienia",
    "pt": "Definições alteradas",
}
# Input names by id; an id missing here keeps the name given by the device.
SOURCE_LABELS = {
    "spdif": {
        "de": "Optisch",
        "en": "Optical",
        "es": "Óptica",
        "fr": "Optique",
        "it": "Ottica",
        "nl": "Optisch",
        "pl": "Optyczne",
        "pt": "Óptica",
    },
    "aux1": {"en": "RCA 1"},
    "aux2": {"en": "RCA 2"},
    "usbc": {"en": "USB-C"},
    "stream": {"en": "Streaming"},
}

# Inputs that can trigger a preset (auto_preset_<source>).
AUTO_PRESET_SOURCES = ("spdif", "aux1", "aux2", "usbc", "stream")

# Preset icon names given by the device (API 1.1) → Material Design Icons.
PRESET_ICONS = {
    "movie": "mdi:movie-open",
    "music": "mdi:music",
    "television": "mdi:television",
    "popcorn": "mdi:popcorn",
    "microphone": "mdi:microphone",
    "speaking_head": "mdi:account-voice",
    "soccer": "mdi:soccer",
    "racing_car": "mdi:car-sports",
    "esports": "mdi:controller",
    "coffee": "mdi:coffee",
    "celebration": "mdi:party-popper",
    "bunny": "mdi:rabbit",
    "gamepad": "mdi:gamepad-variant",
    "guitar": "mdi:guitar-acoustic",
    "vinyl": "mdi:album",
    "podcast": "mdi:podcast",
    "spa": "mdi:spa",
    "disco_ball": "mdi:disco-ball",
}
DEFAULT_PRESET_ICON = "mdi:tune-variant"
