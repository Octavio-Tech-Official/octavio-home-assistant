# Octavio for Home Assistant

Local control of the Octavio Bridge and Octavio StreamG2 from Home Assistant:
power, volume, mute and playback on both, plus input, presets and sound
settings on the Bridge. Updates are pushed by the device in
real time, with no cloud.

## Requirements

- An Octavio Bridge or StreamG2 with the IP control service (API 1.1 or later).
- Home Assistant 2025.1 or later.

## Installation

With [HACS](https://hacs.xyz): add this repository as a custom repository
(type "Integration"), install **Octavio**, then restart Home Assistant.

Manually: copy `custom_components/octavio` into the `custom_components`
folder of your Home Assistant configuration, then restart.

## Setup

The product is discovered automatically on the local network: open
**Settings → Devices & services** and add it. You can also add it by IP
address (port 8091). A password is only needed if the installer enabled one on
the device.

## Entities

| Entity | Purpose |
|---|---|
| Media player | power, volume, mute, input, preset (sound mode), playback and now playing |
| Buttons (Bridge) | one per preset, with the name and icon chosen in the Octavio app |
| Select "Preset" (Bridge) | active preset; its icon follows the preset |
| Switches | spatial mode, night mode, loudness, room calibration, keep previous volume |
| Numbers | maximum volume, volume on startup |
| Selects | preset at startup, preset per input |
| Sensor | optical input format |

Playback controls are available while streaming; physical inputs are live.

## Development

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python homeassistant
mkdir -p config/custom_components
ln -s ../../custom_components/octavio config/custom_components/octavio
.venv/bin/hass -c config
```

The IP control protocol is documented in
[PROTOCOL.md](https://github.com/Octavio-Tech-Official/octavio-pro-drivers/blob/main/PROTOCOL.md).

## License

MIT
