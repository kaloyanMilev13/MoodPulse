# MoodPulse

MoodPulse is a six-week university project focused on developing an AI-assisted well-being journaling application.

## Project Overview

The application combines three sources of information:

1. Physiological sensor measurements (heart rate and optional additional signals)
2. Optional facial expression analysis from selfies
3. User-written journal entries and self-reported moods

The goal is to help users identify personal well-being patterns over time.

MoodPulse is an educational prototype, not a medical diagnostic tool.

## Team

| Specialisation | Member |
|---|---|
| Intelligent Technologies | Kaloyan |
| Network & Cloud | Radoslav |
| Software Design & Engineering | Jonathan |
| Cybersecurity | Maduro |
| Smart Industry | Dobromir |

## Modules

- `firmware/` - ESP32 firmware and sensors
- `frontend/` - Web application
- `backend/` - API and data storage logic
- `analytics/` - Trends and experimental AI
- `infrastructure/` - Azure deployment and infrastructure
- `security/` - Security testing and threat models
- `docs/` - Shared technical documentation

## Development

### XIAO BLE payload

The XIAO firmware sends a packed 17-byte binary record, with multibyte integers
in little-endian order. Raw IR and red-light readings remain internal to the
sensor processing and are no longer transmitted. Receivers using the previous
25-byte format must update their expected length and battery/flags offsets.

| Field | Byte offset | Size (bytes) |
|---|---:|---:|
| `device_id` | 0 | 2 |
| `sequence` | 2 | 4 |
| `uptime_ms` | 6 | 4 |
| `heart_bpm` | 10 | 1 |
| `heart_lastBeat` | 11 | 4 |
| `batt_lvl` | 15 | 1 |
| `flags` | 16 | 1 |

The legacy nRF52 sketch still uses its original protocol. The XIAO keeps its
100-reading RAM ring buffer and spills the oldest reading to LittleFS when the
ring fills. Transmission drains flash before RAM. The 1 MiB flash file adds up to
61,680 readings (about 17 hours at 1 Hz) from an empty file. Flash writes occur
only when RAM fills. If flash is unavailable or full, the RAM ring retains its
original overwrite-oldest behaviour and the new reading carries the overflow flag.

For setup, select the XIAO's **No OTA (2MB APP/2MB SPIFFS)** partition scheme.
Set `FLASH_FORMAT_ON_FAIL` in `firmware/xiao/config.h` to `true` for the first
boot on an empty partition, then restore `false` and upload again. Formatting
erases filesystem contents. Normal firmware updates use USB with this scheme.

This prototype keeps the flash read cursor in RAM: reboot can replay transmitted
flash records, and the newest readings in the RAM ring are lost on power failure.
The file is reclaimed on a later spill after it has fully drained; transmitted
records occupy space until then. BLE stack acceptance still controls removal,
not an acknowledgment from the phone. Interrupted partial final records are
ignored/overwritten, but records have no corruption checksum.

We use an Agile Scrumban approach with two three-week sprints.

All changes should be developed on feature branches and reviewed through pull requests.
