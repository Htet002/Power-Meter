#!/usr/bin/env python3
"""Read ESP32-C3 power-meter records from serial and append them to CSV."""

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
import sys
from typing import Optional

import serial


CSV_COLUMNS = (
    "timestamp_utc",
    "device_uptime_ms",
    "voltage_v",
    "current_ma",
    "power_mw",
    "energy_wh",
)


@dataclass(frozen=True)
class Reading:
    device_uptime_ms: int
    voltage_v: float
    current_ma: float
    power_mw: float
    energy_wh: float


def parse_reading(line: str) -> Optional[Reading]:
    """Parse one firmware line; return None for non-measurement messages."""
    fields = line.strip().split(",")
    if not fields or fields[0] != "DATA":
        return None
    if len(fields) != 6:
        raise ValueError("expected DATA followed by five comma-separated values")

    try:
        uptime_ms = int(fields[1])
        values = tuple(float(value) for value in fields[2:])
    except ValueError as exc:
        raise ValueError("measurement fields must be numeric") from exc

    if uptime_ms < 0:
        raise ValueError("device uptime must not be negative")
    if not all(math.isfinite(value) for value in values):
        raise ValueError("measurement values must be finite")

    return Reading(uptime_ms, *values)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Save ESP32-C3 power-meter serial readings to CSV."
    )
    parser.add_argument("--port", required=True, help="serial port, e.g. COM3 or /dev/ttyACM0")
    parser.add_argument("--baud", type=int, default=115200, help="serial baud rate (default: 115200)")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("readings.csv"),
        help="CSV output path (default: readings.csv)",
    )
    return parser


def run(port: str, baud: int, output: Path) -> None:
    with serial.Serial(port, baudrate=baud, timeout=1) as device:
        print(f"Logging {port} at {baud} baud to {output}. Press Ctrl+C to stop.")
        with output.open("a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
            if csv_file.tell() == 0:
                writer.writeheader()
                csv_file.flush()

            while True:
                line = device.readline().decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    reading = parse_reading(line)
                except ValueError as exc:
                    print(f"Ignoring malformed measurement: {exc}", file=sys.stderr)
                    continue
                if reading is None:
                    continue

                writer.writerow(
                    {
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(
                            timespec="milliseconds"
                        ),
                        "device_uptime_ms": reading.device_uptime_ms,
                        "voltage_v": reading.voltage_v,
                        "current_ma": reading.current_ma,
                        "power_mw": reading.power_mw,
                        "energy_wh": reading.energy_wh,
                    }
                )
                csv_file.flush()


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.baud <= 0:
        parser.error("--baud must be a positive integer")
    try:
        run(args.port, args.baud, args.output)
    except KeyboardInterrupt:
        print("\nLogging stopped.")
    except (OSError, serial.SerialException) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
