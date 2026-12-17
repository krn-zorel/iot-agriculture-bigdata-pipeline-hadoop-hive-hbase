"""Generates synthetic farm sensor readings with known problems planted in them."""
import csv
import json
import math
import random
from datetime import datetime, timedelta

FIELDS = ["sensor_id", "farm_zone", "timestamp", "soil_moisture", "soil_temp",
          "air_temp", "humidity", "ph_level", "rainfall_mm"]
ZONES = ["Z01", "Z02", "Z03", "Z04", "Z05"]
DRY_ZONE = "Z03"          # planted drought: low moisture and hotter afternoons
FAULT_VALUE = -999.0      # what a broken probe reports
INTERVAL_MINUTES = 15
START = datetime(2026, 1, 1)


def sensor_count(rows):
    return max(50, min(1000, rows // 1000))


def generate(rows, csv_path, key_path, seed=42):
    """Write `rows` readings to csv_path and the planted answers to key_path."""
    rng = random.Random(seed)
    n = sensor_count(rows)
    sensors = [(f"S{i:04d}", ZONES[i % len(ZONES)]) for i in range(n)]
    faulty = sorted(rng.sample([s for s, _ in sensors], max(2, n // 25)))
    faulty_set = set(faulty)
    base = {s: rng.uniform(-3, 3) for s, _ in sensors}
    fault_rows = 0

    with open(csv_path, "w", newline="", encoding="ascii") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(FIELDS)
        for i in range(rows):
            sensor, zone = sensors[i % n]
            tick = i // n
            ts = START + timedelta(minutes=INTERVAL_MINUTES * tick)
            hour = ts.hour + ts.minute / 60
            day_wave = math.sin((hour - 8) / 24 * 2 * math.pi)   # peaks at 14:00
            dry = zone == DRY_ZONE
            moisture = (16 if dry else 34) + base[sensor] + rng.gauss(0, 2)
            air = 27 + 7 * day_wave + (3 if dry else 0) + rng.gauss(0, 1)
            soil = 24 + 4 * day_wave + rng.gauss(0, 0.6)
            humidity = 62 - 18 * day_wave - (8 if dry else 0) + rng.gauss(0, 3)
            ph = 6.5 + base[sensor] * 0.08 + rng.gauss(0, 0.1)
            rain = round(rng.uniform(0.2, 6), 1) if not dry and rng.random() < 0.04 else 0.0
            # Faulty probes break after their first few good readings.
            if sensor in faulty_set and tick >= 4:
                moisture = FAULT_VALUE
                fault_rows += 1
            out.writerow([sensor, zone, ts.strftime("%Y-%m-%d %H:%M:%S"),
                          f"{moisture:.2f}", f"{soil:.2f}", f"{air:.2f}",
                          f"{humidity:.2f}", f"{ph:.2f}", f"{rain:.1f}"])

    ticks = rows // n
    key = {"rows": rows, "sensors": n, "dry_zone": DRY_ZONE,
           "faulty_sensors": faulty if ticks > 4 else [],
           "fault_rows": fault_rows}
    with open(key_path, "w", encoding="ascii") as handle:
        json.dump(key, handle, indent=2)
    return key
