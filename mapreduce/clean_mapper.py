"""Map-only Hadoop Streaming job: validate raw CSV and build the HBase row key.

Output (tab separated):
rowkey, farm_zone, sensor_id, ts, soil_moisture, soil_temp, air_temp,
humidity, ph_level, rainfall_mm
"""
import calendar
import sys
import time

# (column index, lowest valid, highest valid)
RANGES = [(3, 0, 100), (4, -20, 70), (5, -30, 60), (6, 0, 100), (7, 0, 14), (8, 0, 500)]
MAX_EPOCH = 9999999999


def count(name):
    sys.stderr.write("reporter:counter:agri,%s,1\n" % name)


def clean(line):
    """Return the cleaned record as a list, or None if it must be rejected."""
    parts = line.rstrip("\r\n").split(",")
    if len(parts) != 9:
        return None
    sensor, zone, ts = parts[0], parts[1], parts[2]
    try:
        for index, low, high in RANGES:
            if not low <= float(parts[index]) <= high:
                return None
        epoch = calendar.timegm(time.strptime(ts, "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return None
    # Reverse timestamp: newest readings of a sensor sort first.
    rowkey = "%s#%s#%010d" % (zone, sensor, MAX_EPOCH - epoch)
    return [rowkey, zone, sensor, ts] + parts[3:]


def main():
    sys.stdout.reconfigure(newline="\n")
    for line in sys.stdin:
        if line.startswith("sensor_id,"):
            continue
        record = clean(line)
        if record is None:
            count("rejected")
        else:
            count("accepted")
            sys.stdout.write("\t".join(record) + "\n")


if __name__ == "__main__":
    main()
