# Plugin for the Waveshare UPS HAT (C) for Raspberry Pi Zero.
# Hardware: INA219 voltage/current monitor over I2C, fixed address 0x43.
# Percentage formula and calibration values are taken verbatim from Waveshare's
# own demo code (UPS_HAT_C.7z -> INA219.py), since the INA219 itself has no
# built-in fuel gauge - capacity is derived from bus voltage only.
#
# Config options (main.plugins.ups_hat_c):
#   enabled       bool  - enable the plugin
#   label_on      bool  - show a small "BAT" label next to the value (default: false)
#   shutdown      int   - battery percent at which pwnagotchi shuts down safely (0 disables)
#   bat_x_coord   int   - x position of the indicator on the display
#   bat_y_coord   int   - y position of the indicator on the display

import logging
import struct

import pwnagotchi
import pwnagotchi.plugins as plugins
import pwnagotchi.ui.fonts as fonts
from pwnagotchi.ui.components import LabeledValue
from pwnagotchi.ui.view import BLACK

_REG_CONFIG = 0x00
_REG_SHUNTVOLTAGE = 0x01
_REG_BUSVOLTAGE = 0x02
_REG_POWER = 0x03
_REG_CURRENT = 0x04
_REG_CALIBRATION = 0x05


class INA219:
    """Minimal INA219 driver, calibrated for 16V/5A as shipped by Waveshare
    for the UPS HAT (C) (0.01 ohm shunt resistor)."""

    def __init__(self, i2c_bus=1, addr=0x43):
        import smbus
        self.bus = smbus.SMBus(i2c_bus)
        self.addr = addr
        self._current_lsb = 0.1524  # 100uA per bit, per Waveshare's calibration
        self._cal_value = 26868
        self._power_lsb = 0.003048
        self._configure()

    def _read(self, reg):
        data = self.bus.read_i2c_block_data(self.addr, reg, 2)
        return (data[0] << 8) + data[1]

    def _write(self, reg, data):
        self.bus.write_i2c_block_data(self.addr, reg, [(data >> 8) & 0xFF, data & 0xFF])

    def _configure(self):
        self._write(_REG_CALIBRATION, self._cal_value)
        # bus_voltage_range=16V(0x00), gain=/2 80mV(0x01), 12bit/32samples adc(0x0D), continuous mode(0x07)
        config = (0x00 << 13) | (0x01 << 11) | (0x0D << 7) | (0x0D << 3) | 0x07
        self._write(_REG_CONFIG, config)

    def bus_voltage(self):
        self._write(_REG_CALIBRATION, self._cal_value)
        return (self._read(_REG_BUSVOLTAGE) >> 3) * 0.004

    def current_mA(self):
        value = self._read(_REG_CURRENT)
        if value > 32767:
            value -= 65535
        return value * self._current_lsb


class UPSHatC(plugins.Plugin):
    __author__ = 'netvader'
    __version__ = '1.0.0'
    __license__ = 'GPL3'
    __description__ = 'Battery indicator for the Waveshare UPS HAT (C) (INA219), shown as a small unobtrusive corner readout.'

    def __init__(self):
        self.ups = None
        self.ready = False
        self._shutdown_triggered = False

    def on_loaded(self):
        try:
            self.ups = INA219()
            self.ready = True
            logging.info("[ups_hat_c] UPS HAT (C) detected on I2C bus")
        except Exception as e:
            logging.warning("[ups_hat_c] could not initialize INA219 (is I2C enabled and the HAT connected?): %s" % e)

    def _capacity(self):
        voltage = self.ups.bus_voltage()
        percent = (voltage - 3.0) / 1.2 * 100
        return max(0, min(100, percent))

    def on_ui_setup(self, ui):
        x = int(self.options.get('bat_x_coord', 140))
        y = int(self.options.get('bat_y_coord', 0))
        label = 'BAT' if self.options.get('label_on', False) else ''
        ui.add_element('ups_hat_c', LabeledValue(
            color=BLACK,
            label=label,
            value='-',
            position=(x, y),
            label_font=fonts.Small,
            text_font=fonts.Small,
        ))

    def on_unload(self, ui):
        with ui._lock:
            ui.remove_element('ups_hat_c')

    def on_ui_update(self, ui):
        if not self.ready:
            return

        try:
            capacity = self._capacity()
            current = self.ups.current_mA()
        except Exception as e:
            logging.debug("[ups_hat_c] read failed: %s" % e)
            return

        charging = current >= 0
        ui.set('ups_hat_c', "%d%%%s" % (round(capacity), '+' if charging else ''))

        threshold = int(self.options.get('shutdown', 0))
        if threshold > 0 and not charging and capacity <= threshold and not self._shutdown_triggered:
            self._shutdown_triggered = True
            logging.warning("[ups_hat_c] battery at %d%%, shutting down to protect the battery" % round(capacity))
            pwnagotchi.shutdown()
