"""Runs the whole pipeline for one dataset size and records every measurement."""
import csv
import json
import time
from collections import defaultdict
from datetime import datetime

from . import hbase_stage, hive_stage
from .cluster import ROOT, CommandError
from .generate import generate

METRIC_FIELDS = ["run_id", "rows", "stage", "variant", "run", "seconds", "records",
                 "bytes", "status", "note"]


class Metrics:
    def __init__(self, path, run_id, rows):
        self.path, self.run_id, self.rows = path, run_id, rows

    def add(self, stage, variant, seconds="", records="", size="", run=1, status="ok", note=""):
        new = not self.path.exists()
        with open(self.path, "a", newline="", encoding="utf-8") as handle:
            out = csv.writer(handle)
            if new:
                out.writerow(METRIC_FIELDS)
            out.writerow([self.run_id, self.rows, stage, variant, run,
                          "%.6f" % seconds if seconds != "" else "", records,
                          "" if size is None else size, status, note])


def step(text):
    print("  [%s] %s" % (datetime.now().strftime("%H:%M:%S"), text), flush=True)


def python_daily(clean_file):
    """Baseline: the same daily zone averages with plain single-process Python."""
    totals = defaultdict(lambda: [0, 0.0, 0.0])
    with open(clean_file, encoding="ascii") as handle:
        for line in handle:
            f = line.rstrip("\r\n").split("\t")
            t = totals[(f[1], f[3][:10])]
            t[0] += 1
            t[1] += float(f[4])
            t[2] += float(f[6])
    return [[z, d, str(n), "%.3f" % (m / n), "%.3f" % (a / n)] for (z, d), (n, m, a) in totals.items()]


def read_rows(path):
    with open(path, encoding="utf-8") as handle:
        return [line.rstrip("\r\n").split(",") for line in handle if line.strip()]


def same_results(a, b, tolerance=0.01):
    """Compare two result sets ignoring row order and tiny float differences."""
    if len(a) != len(b):
        return False
    for left, right in zip(sorted(a), sorted(b)):
        if len(left) != len(right):
            return False
        for x, y in zip(left, right):
            if x != y:
                try:
                    if abs(float(x) - float(y)) > tolerance:
                        return False
                except ValueError:
                    return False
    return True


def run_size(cluster, rows, results, run_id, repeats, skip):
    seed = int(cluster.cfg["pipeline"]["seed"])
    out = results / str(rows)
    data = ROOT / "data"
    work = ROOT / "work" / str(rows)
    for folder in (out, data, work):
        folder.mkdir(parents=True, exist_ok=True)
    cluster.log_file = out / "commands.log"
    cluster.log_file.write_text("", encoding="utf-8")
    metrics = Metrics(results / "metrics.csv", run_id, rows)
    checks = []

    def check(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})
        step("%s %s: %s" % ("PASS" if passed else "FAIL", name, detail))

    hdfs = "%s/%d" % (cluster.base, rows)
    raw_dir, clean_dir = hdfs + "/raw", hdfs + "/clean"
    table = "agri_%d" % rows

    step("1/8 Generating %d readings" % rows)
    raw_file = data / ("sensors_%d.csv" % rows)
    start = time.perf_counter()
    key = generate(rows, raw_file, out / "answer_key.json", seed)
    metrics.add("generate", "python", time.perf_counter() - start, rows, raw_file.stat().st_size)

    step("2/8 Ingesting into HDFS")
    cluster.dfs("-rm", "-r", "-f", cluster.uri(hdfs))
    cluster.dfs("-mkdir", "-p", cluster.uri(raw_dir))
    seconds = cluster.dfs("-put", "-f", raw_file.as_posix(), cluster.uri(raw_dir))[2]
    metrics.add("ingest", "hdfs_put", seconds, rows, cluster.size(raw_dir))

    step("3/8 Cleaning with MapReduce")
    seconds = cluster.streaming(raw_dir, clean_dir, "clean_mapper.py")[2]
    clean_file = work / "clean.tsv"
    cluster.getmerge(clean_dir, clean_file)
    last_day, accepted = "", 0
    with open(clean_file, encoding="ascii") as handle:
        for line in handle:
            accepted += 1
            last_day = max(last_day, line.split("\t")[3][:10])
    metrics.add("process", "mapreduce_clean", seconds, accepted, cluster.size(clean_dir))
    expected = rows - key["fault_rows"]
    check("cleaning", accepted == expected, "%d accepted, %d expected" % (accepted, expected))

    step("4/8 Daily zone averages: MapReduce and plain Python")
    for run in range(1, repeats + 1):
        seconds = cluster.streaming(clean_dir, hdfs + "/mr_daily", "agg_mapper.py", "agg_reducer.py")[2]
        metrics.add("aggregate", "mapreduce", seconds, accepted, run=run)
        start = time.perf_counter()
        baseline = python_daily(clean_file)
        metrics.add("aggregate", "plain_python", time.perf_counter() - start, accepted, run=run)
    cluster.getmerge(hdfs + "/mr_daily", out / "mr_daily.csv")
    check("mapreduce_vs_python", same_results(read_rows(out / "mr_daily.csv"), baseline),
          "%d zone-day rows" % len(baseline))

    step("5/8 Loading HBase (Put-based and bulk load)")
    hbase_stage.create_table(cluster, work, table)
    seconds = hbase_stage.import_tsv(cluster, work, table, clean_dir)
    metrics.add("hbase_load", "importtsv_put", seconds, accepted)
    if "bulk" not in skip:
        bulk_table = table + "_bulk"
        try:
            hbase_stage.create_table(cluster, work, bulk_table)
            seconds = hbase_stage.import_tsv(cluster, work, bulk_table, clean_dir, hdfs + "/hfiles")
            count = hbase_stage.row_count(cluster, bulk_table)
            metrics.add("hbase_load", "bulk_hfile", seconds, count if count is not None else "")
            check("hbase_bulk_count", count == accepted, "%s of %d rows" % (count, accepted))
        except CommandError as error:
            metrics.add("hbase_load", "bulk_hfile", status="failed", note=str(error)[:200])
            step("WARNING bulk load failed, continuing. See commands.log")
    count = hbase_stage.row_count(cluster, table)
    check("hbase_count", count == accepted, "%s of %d rows" % (count, accepted))

    sample = hbase_stage.sample_records(
        clean_file, max(int(cluster.cfg["pipeline"]["shell_put_rows"]),
                        int(cluster.cfg["pipeline"]["lookups"])), seed)
    puts = sample[:int(cluster.cfg["pipeline"]["shell_put_rows"])]
    seconds = hbase_stage.shell_put(cluster, work, table + "_shellput", puts)
    metrics.add("hbase_load", "shell_row_by_row", seconds, len(puts))

    step("6/8 Timing HBase lookups")
    found = hbase_stage.lookups(cluster, work, table, sample[:int(cluster.cfg["pipeline"]["lookups"])],
                                out / "hbase_lookups.txt")
    for pattern, values in found.items():
        for i, seconds in enumerate(values, 1):
            metrics.add("lookup", pattern, seconds, run=i)

    step("7/8 Building Hive tables")
    for label, seconds in hive_stage.build_tables(cluster, work, rows, raw_dir, clean_dir).items():
        metrics.add("hive_build", label, seconds, accepted)
    sources = ["text", "orc", "part"]
    if "hive-hbase" not in skip:
        works, reason = hive_stage.try_hbase_table(cluster, work, rows, table)
        if works:
            sources.append("hbase")
        else:
            # step("Hive cannot read HBase on this setup, skipping that variant: " + reason)
            metrics.add("hive_query", "hbase", status="unsupported", note=reason)

    warehouse = cluster.size(clean_dir)
    metrics.add("storage", "csv_raw", records=rows, size=cluster.size(raw_dir))
    metrics.add("storage", "tsv_clean", records=accepted, size=warehouse)
    for name in ("orc", "part"):
        code, text, _ = cluster.hive_file(_describe(work, name, rows), check=False)
        location = _location(text, cluster.fs)
        size = cluster.size(location) if location else None
        metrics.add("storage", "orc" if name == "orc" else "orc_partitioned", records=accepted,
                    size=size, status="ok" if size else "unknown")
    hbase_dir = cluster.cfg["paths"]["hbase_hdfs_dir"].rstrip("/")
    cluster.hbase_shell(_write(work / "flush.rb", "flush '%s'\nexit\n" % table))
    size = cluster.size("%s/data/default/%s" % (hbase_dir, table))
    metrics.add("storage", "hbase", records=accepted, size=size, status="ok" if size else "unknown")

    step("8/8 Running Hive queries (%d run(s) on %s)" % (repeats, ", ".join(sources)))
    query_dir = hdfs + "/query_output"
    cluster.dfs("-rm", "-r", "-f", cluster.uri(query_dir))
    times = hive_stage.run_queries(cluster, work, rows, sources, last_day, query_dir, repeats)
    for (query, source, run), seconds in times.items():
        metrics.add("hive_query", "%s:%s" % (query, source), seconds, accepted, run=run)
    check("hive_timing_valid", min(times.values()) > 0.05,
          "fastest query took %.2fs (near zero would mean Hive buffered its output)" % min(times.values()))

    for source in sources:
        for query in hive_stage.QUERY_NAMES:
            if query == "q6_faulty" and source != "text":
                continue
            target = out / ("%s.csv" % query if source == "text" else "%s_%s.csv" % (query, source))
            cluster.getmerge("%s/%s/%s" % (query_dir, source, query), target)
            if source != "text":
                check("%s_%s_matches_text" % (query, source),
                      same_results(read_rows(out / ("%s.csv" % query)), read_rows(target)),
                      "same answer from %s and text tables" % source)
    check("hive_vs_mapreduce", same_results(read_rows(out / "q2_daily_zone.csv"),
                                            read_rows(out / "mr_daily.csv")),
          "Hive q2 equals the MapReduce job")

    found_faulty = sorted(r[0] for r in read_rows(out / "q6_faulty.csv"))
    check("faulty_sensors_found", found_faulty == key["faulty_sensors"],
          "%d found, %d planted" % (len(found_faulty), len(key["faulty_sensors"])))
    zones = read_rows(out / "q4_irrigation.csv")
    driest = min(zones, key=lambda r: float(r[1]))[0]
    check("dry_zone_found", driest == key["dry_zone"],
          "driest zone %s, planted %s" % (driest, key["dry_zone"]))

    (out / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    return all(c["passed"] for c in checks)


def _write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


def _describe(work, name, rows):
    return _write(work / ("describe_%s.hql" % name),
                  "SHOW CREATE TABLE agri.%s_%d;\n" % (name, rows))


def _location(show_create_output, fs):
    """Pull the table directory out of SHOW CREATE TABLE output."""
    lines = show_create_output.splitlines()
    for i, line in enumerate(lines):
        if "LOCATION" in line:
            for candidate in lines[i:i + 3]:
                parts = candidate.split("'")
                if len(parts) >= 3:
                    path = parts[1]
                    if path.startswith(fs):
                        return path[len(fs):]
                    if "://" in path:
                        return "/" + path.split("://", 1)[1].split("/", 1)[-1]
                    return path.replace("file:", "", 1)
    return None
