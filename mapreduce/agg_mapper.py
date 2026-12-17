"""Mapper for daily zone averages: key = zone|day, value = moisture,air_temp."""
import sys

sys.stdout.reconfigure(newline="\n")
for line in sys.stdin:
    f = line.rstrip("\r\n").split("\t")
    if len(f) == 10:
        sys.stdout.write("%s|%s\t%s,%s\n" % (f[1], f[3][:10], f[4], f[6]))
