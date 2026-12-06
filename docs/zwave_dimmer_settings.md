# Z-Wave dimmer defaults (example)

After including each wall dimmer, set the same configuration so every room behaves
the same. Parameter numbers are device-specific (these are from a Zooz ZEN77 800LR):

| Parameter | Value | Meaning |
|-----------|-------|---------|
| 11 | 95 | Maximum brightness (%), leaves headroom so LEDs run cooler |
| 27 | 1  | Ramp rate for manual (paddle) control, in seconds |

Set them in the UI (device > Configure) or with the `zwave_js.set_config_parameter` action:

```yaml
action: zwave_js.set_config_parameter
target:
  entity_id: light.living_room_dimmer
data:
  parameter: 11
  value: 95
```
