# Smart home on Home Assistant - sanitized example config

A public-safe slice of a real, daily-driven Home Assistant setup: a custom dark "glass" theme,
four dashboards, a set of resilient automations, and the helper scripts that keep the house
running. Everything here is rewritten as a clean example - entity IDs, schedules and device
names are placeholders, and no credentials, addresses, or personal data are included.

## What's in the box

| Path | What it does |
|------|--------------|
| `dashboards/glass_night_theme.yaml` | Frosted-glass dark theme (teal/cyan accents, blurred cards, dark map palette). Optional [card-mod](https://github.com/thomasloven/lovelace-card-mod) for the blur. |
| `dashboards/lights.yaml` | One page listing every light, including smart plugs for seasonal lights. |
| `dashboards/shades.yaml` | Master list of every motorized shade, grouped by room with inline open/close. |
| `dashboards/network.yaml` | Internet/failover status, UPS, router/switch/AP health, host stats. Tap any row for a 30-day chart of the **daily mean** (a single plain line, no min/max). |
| `dashboards/energy.yaml` | Live whole-home power, today's kWh, daily-usage bars and the built-in Energy cards. |
| `automations/landscaping_sunset.yaml` | Lights on at sunset at set levels, plus an **after-dark correction** that resets them if another app changes them. Off at sunrise. |
| `automations/deck_lights.yaml` | Sunset to midnight schedule with **startup catch-up** so a reboot never leaves the lights in the wrong state. |
| `automations/shades_schedule.yaml` | Weekday/weekend open + nightly close, hub-offline retries (6 tries, 2 min apart), a hold switch, and a phone alert if it finally fails. **All times are examples.** |
| `automations/thermostat_away.yaml` | Away preset when nobody is home for 10 minutes; resumes only if this automation set it, and never during a vacation hold. |
| `automations/network_and_power_alerts.yaml` | ISP failover alerts, UPS on-battery / restored / low alerts, and a clean host shutdown before the UPS dies. |
| `automations/security_failed_login.yaml` | Pushes failed-login and IP-ban events to a phone. |
| `scripts/ha_ws.py` | Small WebSocket client with retry logic (cloud tunnels drop connections). |
| `scripts/green_button_import.py` | Converts a utility's Green Button XML into hourly kWh statistics and back-fills the Energy dashboard. Has `--dry-run`. |
| `scripts/zwave_include.py` | Z-Wave S2 inclusion from the command line; the PIN is a CLI argument, never stored. |
| `zha_quirks/aqara_fp300.py` | Custom ZHA quirk for the Aqara FP300 presence sensor (community quirk from [zigpy/zha-device-handlers#4504](https://github.com/zigpy/zha-device-handlers/pull/4504), kept here with its upstream header; it is not original work and is licensed upstream). |
| `docs/zwave_dimmer_settings.md` | The standard parameters applied to every Z-Wave dimmer. |
| `secrets.yaml.example` | Placeholders for everything that must stay private. |

## Hardware (general terms)

- Home Assistant OS on a single-board computer with a Z-Wave Long Range USB stick and a Zigbee coordinator
- Z-Wave wall dimmers and outdoor smart plugs, a Z-Wave smoke/CO interconnect bridge for existing hardwired alarms
- Motorized shades on a cloud-bridged hub; Wi-Fi smart plugs for seasonal lights; smart outdoor landscaping lights
- Smart thermostat with presence-based away mode
- Prosumer network gear (router, PoE switch, access points) with a cellular/satellite backup uplink and a UPS monitored over NUT
- Utility energy bridge publishing live power over local MQTT
- Optional cloud service for secure remote access and phone notifications through the companion app

## How to adapt it

1. **Entity IDs**: search-and-replace the placeholders (`light.front_landscaping`, `person.resident_1`, `notify.mobile_app_resident_1_phone`, `sensor.ups_*`, ...) with yours (Settings > Devices & services > Entities).
2. **Automations**: paste a file's contents into `automations.yaml` (or use `automation: !include_dir_merge_list automations/`). Adjust times, brightness levels and the helper names; create the `input_boolean` helpers mentioned in comments.
3. **Dashboards**: Settings > Dashboards > Add dashboard, open it, choose "Raw configuration editor" and paste a file. For the Network page's sub-view links, keep the dashboard URL path `dash-network` or edit `back_path`/`navigation_path`.
4. **Theme**: copy `glass_night_theme.yaml` into `<config>/themes/`, add `frontend: themes: !include_dir_merge_named themes`, reload themes, and pick it in your profile.
5. **Scripts**: `pip install websocket-client`, then `export HA_URL=... HA_TOKEN=...` (a long-lived token from your profile page) and run with `--help`.
6. **Secrets**: copy `secrets.yaml.example` to `secrets.yaml` (git-ignored) and fill in your own values. Never commit the real file, `.storage/`, databases, logs or raw exports.

## Design principles

- **Resilient by default**: retries, startup catch-up, and "only undo what I did" checks beat naive triggers.
- **One source of truth per category**: the Lights and Shades pages list every device of that type.
- **Quiet charts**: long-term graphs use a single daily mean line.
- **Least privilege and no secrets in the repo**: tokens come from the environment; use limited accounts for integrations.

## License

MIT - see [LICENSE](LICENSE). The FP300 quirk retains its upstream license.
