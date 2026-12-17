"""Reducer for daily zone averages. Input arrives sorted by key."""
import sys


def emit(key, n, moisture, air):
    zone, day = key.split("|")
    sys.stdout.write("%s,%s,%d,%.3f,%.3f\n" % (zone, day, n, moisture / n, air / n))


def main():
    sys.stdout.reconfigure(newline="\n")
    current, n, moisture, air = None, 0, 0.0, 0.0
    for line in sys.stdin:
        key, value = line.rstrip("\r\n").split("\t")
        if key != current:
            if current is not None:
                emit(current, n, moisture, air)
            current, n, moisture, air = key, 0, 0.0, 0.0
        m, a = value.split(",")
        n += 1
        moisture += float(m)
        air += float(a)
    if current is not None:
        emit(current, n, moisture, air)


if __name__ == "__main__":
    main()
