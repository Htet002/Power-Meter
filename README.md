# ESP32-C3 Power Meter

A low-voltage DC power meter built with an ESP32-C3, INA226 current/voltage
sensor, and SSD1306 OLED. It measures voltage, current, and power, integrates
power into accumulated watt-hours, displays live readings, and streams samples
to a laptop program that records them in CSV.

The project is intended for devices such as USB-powered electronics and mobile
phones. **Do not connect this project to mains voltage.** Use only a properly
rated, low-voltage DC source and wiring.

## Features

- ESP32-C3 firmware with I2C SDA on GPIO4 and SCL on GPIO5.
- INA226 measurements and an SSD1306 128x64 OLED display.
- Energy integration from measured power and elapsed time (Wh); it resets when
  the ESP32-C3 restarts.
- Serial data stream at 115200 baud.
- Python serial logger that timestamps readings and appends them to a CSV file.

## Hardware and wiring

The pictured build uses an ESP32-C3 SuperMini, an INA226 module, an SSD1306
I2C OLED, USB-C input/output breakout boards, a 6 A VBUS fuse (F1), an
SMBJ22A TVS diode (D1), and 100 uF (10 V or higher) / 100 nF decoupling
capacitors. Confirm the INA226 board's shunt marking and each USB-C breakout's
pinout; boards that look alike can be wired differently.

### Logic and I2C

The sensor and OLED share the I2C bus. Keep the grounds common:

| Connection | ESP32-C3 / meter |
|---|---|
| INA226 VCC | 3V3 (or the module's documented supply) |
| INA226 GND | ESP32-C3 GND |
| INA226 SDA | GPIO4 |
| INA226 SCL | GPIO5 |
| OLED VCC | 3V3 (or the module's documented supply) |
| OLED GND | ESP32-C3 GND |
| OLED SDA | GPIO4 |
| OLED SCL | GPIO5 |

### USB-C power path

Wire the measured positive VBUS path in series, following the schematic:

1. USB-C input VBUS -> fuse F1 -> INA226 IN+.
2. INA226 IN- -> USB-C output VBUS.
3. Connect the INA226 VBS voltage-sense pin to the output/load-side VBUS.
4. Pass USB-C GND through to the output and connect it to ESP32-C3 GND.
5. The diagram labels CC1 and CC2 between the USB-C connectors. Do not assume
   that straight-through CC1/CC2 wiring alone is a compliant pass-through:
   cable orientation and source/sink roles must be handled correctly. Use a
   verified USB-C pass-through design for the intended connectors and roles.
6. Connect the TVS diode across VBUS and GND as shown, with its polarity and
   voltage rating appropriate for every voltage the meter may encounter.
7. The pictured circuit does not show a D+/D- data path. Add a correctly wired
   pass-through if USB data or a charger protocol that uses those lines is
   required.

The diagram also shows 100 uF (10 V or higher) and 100 nF capacitors across the
3.3 V logic supply and ground. Observe electrolytic capacitor polarity. Keep
the INA226 and OLED I2C pull-ups compatible with the ESP32-C3's 3.3 V logic.

The INA226 address is `0x40` and the OLED address is `0x3C` in the sketch;
change these if your boards use different addresses. The pictured circuit
does not show a USB Power Delivery controller, CC orientation/role handling,
or e-marker support. A passive breakout is not automatically a compliant
USB-C pass-through. Verify that the source, load, breakout boards, CC wiring,
fuse, TVS, and all conductors support the exact USB-C mode and
voltage/current you intend to use. The INA226 bus input must remain within its
36 V rating. For initial bring-up, use a verified 5 V source and stay within
the breadboard's 1 A continuous limit; do not use higher-voltage USB PD modes
until the complete design is validated for them.

**Breadboard limit:** the supplied stage-1 diagram cautions that breadboard
contacts are rated for no more than 1 A continuous. Keep the complete VBUS and
ground current path off the breadboard for higher-current testing; use
appropriately rated wiring and connections. A 6 A fuse does not increase the
breadboard's current rating. Do not test a phone's high-current charging mode
until the entire path is suitable for that current. The stated fuse value is
the schematic's value, not confirmation that the selected fuse protects every
wire, breakout, or component in your build.

## Configure and upload the firmware

1. Install Arduino IDE and add ESP32 board support. Select the board that
   matches your ESP32-C3 module.
2. Install these libraries from Arduino Library Manager:
   - `INA226_WE` by Wolfgang Ewald
   - `Adafruit GFX Library`
   - `Adafruit SSD1306`
3. Open [`firmware/power_meter/power_meter.ino`](firmware/power_meter/power_meter.ino)
   and confirm the shunt configuration near the top of the file. The default
   assumes a **0.01 Ω shunt** and a 5 A expected range. Change both values to
   match your actual INA226 board and load. Incorrect shunt configuration makes
   current and power readings inaccurate; never exceed the sensor/module rating.
   The firmware setting is a measurement range, not a safe-current limit for
   the physical circuit.
4. Connect the ESP32-C3 over USB, select its port, and upload the sketch.
   Enable USB CDC on boot in the ESP32 board options if your board package
   requires it for serial logging over the USB connector.

The firmware prints records in this format:

```text
DATA,uptime_ms,voltage_v,current_ma,power_mw,energy_wh
```

Only lines starting with `DATA,` are treated as measurements by the logger.

## Run the laptop CSV logger

Python 3.9 or newer is required.

```bash
python -m venv .venv
```

Activate the virtual environment, then install the dependency:

```bash
# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Find the serial port for the ESP32-C3, then run:

```bash
python logger/serial_logger.py --port /dev/ttyACM0 --output readings.csv
```

On Windows, use the device's COM port, for example:

```powershell
python logger/serial_logger.py --port COM3 --output readings.csv
```

The baud rate defaults to 115200. Override it with `--baud` if you change the
firmware. Existing output files are appended to; a header is written only when
the file is empty. Press Ctrl+C to stop logging. The CSV columns are
`timestamp_utc`, `device_uptime_ms`, `voltage_v`, `current_ma`, `power_mw`, and
`energy_wh`.

## Tests

Run the logger parser tests with:

```bash
python -m unittest discover -s logger -v
```
