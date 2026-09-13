# pwnagotchi-ups-hat-c

A [pwnagotchi](https://pwnagotchi.ai/) plugin for the **Waveshare UPS HAT (C)** for Raspberry Pi Zero. Reads battery voltage/current from the onboard **INA219** chip over I2C and shows a small, unobtrusive battery percentage indicator on the e-paper display.

There is currently no official pwnagotchi plugin for this specific HAT (it's easy to confuse with the older "UPS Lite", which uses a different chip and isn't compatible), so this fills that gap.

![status](https://img.shields.io/badge/status-tested-brightgreen)

## Features

- Reads real battery percentage from the INA219 (not a rough voltage guess) — uses Waveshare's own official calibration values (0.01Ω shunt, 16V/5A range) from their demo code, so readings match what their own `INA219.py` reports.
- Minimal display footprint by default — just a plain percentage number (e.g. `77%`), no label, placed in a corner so it doesn't crowd your existing UI elements (face, name, wardriver, GPS, etc.).
- Shows a `+` suffix while charging.
- Optional automatic safe shutdown below a configurable battery percentage, to avoid deep-discharging the battery.
- Fails gracefully if the HAT isn't detected (e.g. I2C not enabled, or the plugin loaded before the HAT powered up) — logs a warning instead of crashing pwnagotchi.

## Hardware

Waveshare's product page: https://www.waveshare.com/wiki/UPS_HAT_(C)

- Chip: **INA219** (voltage/current monitor), fixed I2C address `0x43`
- Also present on the board (not used by this plugin): ETA6003 (charge management), TPS61088 (5V boost)

## Requirements

- I2C enabled on the Pi (`sudo raspi-config` → Interface Options → I2C → Enable, then reboot — or make sure `dtparam=i2c1=on` / `dtparam=i2c_arm=on` are set in `/boot/firmware/config.txt`)
- `smbus` or `smbus2` available in pwnagotchi's Python environment (already present on stock pwnagotchi images)

## Installation

SSH into your pwnagotchi, then:

```bash
sudo wget -O /usr/local/share/pwnagotchi/installed-plugins/ups_hat_c.py \
  https://raw.githubusercontent.com/netvader/pwnagotchi-ups-hat-c/main/ups_hat_c.py
```

Adjust the destination path if your `main.custom_plugins` config points somewhere else.

Then add this to `/etc/pwnagotchi/config.toml`:

```toml
[main.plugins.ups_hat_c]
enabled = true
label_on = false      # true adds a small "BAT" label next to the percentage
shutdown = 5           # battery percent at which pwnagotchi shuts down safely (0 = disabled)
bat_x_coord = 140      # display position, adjust to taste / your display size
bat_y_coord = 0
```

Restart pwnagotchi:

```bash
sudo systemctl restart pwnagotchi
```

You should see this in the log if the HAT is detected correctly:

```
[ups_hat_c] UPS HAT (C) detected on I2C bus
```

## Configuration options

| Option        | Type | Default | Description |
|---------------|------|---------|-------------|
| `enabled`     | bool | -       | Enable/disable the plugin |
| `label_on`    | bool | `false` | Show a small "BAT" label before the percentage |
| `shutdown`    | int  | `0`     | Battery percent at which to trigger a safe shutdown while discharging (`0` disables this) |
| `bat_x_coord` | int  | `140`   | X position of the indicator on the display |
| `bat_y_coord` | int  | `0`     | Y position of the indicator on the display |

Pick `bat_x_coord`/`bat_y_coord` based on your display resolution and whatever other plugins you have placing UI elements, so nothing overlaps.

## Troubleshooting

**`could not initialize INA219` warning in the log**
- Double-check I2C is enabled and the HAT is properly seated on the pogo pins.
- Check `/dev/i2c-1` exists: `ls /dev/i2c*`
- If you have `i2c-tools` installed, `i2cdetect -y 1` should show a device at address `0x43`.

**Percentage looks off / jumps around**
- This is a known characteristic of the INA219-based voltage-only estimation — Waveshare's own FAQ notes the same behavior, especially while charging (voltage reads higher than the true charge level while a charger is connected).

## Credits

Percentage formula and INA219 calibration values taken from Waveshare's official demo code (`UPS_HAT_C.7z` → `INA219.py`), so results should match what their own demo script reports.

## License

GPL-3.0, matching the pwnagotchi project's own plugin convention.
