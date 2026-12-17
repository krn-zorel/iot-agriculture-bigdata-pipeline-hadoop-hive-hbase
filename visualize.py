"""Reads results/ and writes charts plus results/report.md.

  python visualize.py
  python visualize.py --results results --run-id 20261217-160000
"""
import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # fixed order, colour-blind checked
INK, MUTED, GRID = "#1f1f1e", "#6b6a66", "#e6e5e0"
SOURCE_NAMES = {"text": "Hive text", "orc": "Hive ORC", "part": "Hive ORC partitioned",
                "hbase": "Hive on HBase"}
QUERY_TITLES = {"q1_alerts": "Heat and drought alerts", "q2_daily_zone": "Daily zone averages",
                "q3_volatile": "Top 10 volatile sensors", "q4_irrigation": "Irrigation decision",
                "q5_last_day": "Last day only", "q6_faulty": "Faulty sensors"}


def load_metrics(path, run_id=None):
    """Latest run for each dataset size (or one specific run), successful rows only."""
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if run_id:
        rows = [r for r in rows if r["run_id"] == run_id]
    latest = {}
    for r in rows:
        latest[r["rows"]] = max(latest.get(r["rows"], ""), r["run_id"])
    return [r for r in rows if r["run_id"] == latest[r["rows"]]]


def medians(rows, stage, field="seconds"):
    """{variant: {dataset size: median value}}"""
    values = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["stage"] == stage and r["status"] == "ok" and r[field]:
            values[r["variant"]][int(r["rows"])].append(float(r[field]))
    return {v: {n: statistics.median(x) for n, x in by_size.items()} for v, by_size in values.items()}


def throughput(rows, stage):
    """{variant: {dataset size: records per second}}"""
    records = medians(rows, stage, "records")
    return {v: {n: records[v][n] / s for n, s in by_size.items() if s > 0 and n in records.get(v, {})}
            for v, by_size in medians(rows, stage).items()}


def label_size(n):
    if n >= 1000000:
        return "%gM" % (n / 1000000)
    return "%gk" % (n / 1000)


def style(ax, title, ylabel):
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)


def grouped(ax, series, title, ylabel, names=None):
    """Grouped bars: one group per dataset size, one bar per variant."""
    variants = list(series)[:len(COLORS)]
    sizes = sorted({n for v in variants for n in series[v]})
    width = 0.8 / max(1, len(variants))
    for i, variant in enumerate(variants):
        xs = [k - 0.4 + width * (i + 0.5) for k, n in enumerate(sizes) if n in series[variant]]
        ys = [series[variant][n] for n in sizes if n in series[variant]]
        ax.bar(xs, ys, width * 0.92, color=COLORS[i], label=(names or {}).get(variant, variant))
    ax.set_xticks(range(len(sizes)))
    ax.set_xticklabels([label_size(n) for n in sizes])
    style(ax, title, ylabel)
    if len(variants) > 1:
        ax.set_ylim(top=ax.get_ylim()[1] * 1.35)          # headroom for the legend
        ax.legend(frameon=False, fontsize=8, labelcolor=INK)


def save(fig, folder, name):
    fig.tight_layout()
    fig.savefig(folder / name, dpi=150)
    plt.close(fig)
    return name


def performance_charts(rows, folder):
    made = []
    specs = [
        ("01_ingest_process.png", [("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning")]),
        ("02_hbase_load.png", [("hbase_load", "HBase loading methods")]),
        ("03_aggregation.png", [("aggregate", "Daily averages: MapReduce vs Python")]),
    ]
    for name, panels in specs:
        fig, axes = plt.subplots(2, len(panels), figsize=(5.5 * len(panels), 7), squeeze=False)
        for col, (stage, title) in enumerate(panels):
            times = medians(rows, stage)
            times.pop("shell_row_by_row", None)   # loads fewer rows, so only its rate is comparable
            grouped(axes[0][col], times, title + " - time", "seconds")
            grouped(axes[1][col], throughput(rows, stage), title + " - throughput", "records / second")
            if stage == "hbase_load":
                axes[1][col].set_yscale("log")
        made.append(save(fig, folder, name))

    query_times = defaultdict(dict)
    for variant, by_size in medians(rows, "hive_query").items():
        query, source = variant.split(":")
        query_times[query][source] = by_size
    if query_times:
        queries = [q for q in QUERY_TITLES if q in query_times]
        fig, axes = plt.subplots(3, 2, figsize=(11, 10), squeeze=False)
        for ax, query in zip(axes.flat, queries):
            ordered = {s: query_times[query][s] for s in SOURCE_NAMES if s in query_times[query]}
            grouped(ax, ordered, QUERY_TITLES[query], "seconds", SOURCE_NAMES)
        for ax in list(axes.flat)[len(queries):]:
            ax.axis("off")
        made.append(save(fig, folder, "04_hive_queries.png"))

    storage = medians(rows, "storage", "bytes")
    if storage:
        names = [v for v in ("csv_raw", "tsv_clean", "orc", "orc_partitioned", "hbase") if v in storage]
        sizes = sorted({n for v in names for n in storage[v]})
        fig, axes = plt.subplots(1, len(sizes), figsize=(max(5, 3.6 * len(sizes)), 3.8), squeeze=False)
        for ax, n in zip(axes[0], sizes):
            present = [v for v in names if n in storage[v]]
            bars = ax.bar(present, [storage[v][n] / 1e6 for v in present], 0.65, color=COLORS[0])
            ax.bar_label(bars, fmt="%.2f", fontsize=8, color=INK)
            style(ax, "Storage, %s rows" % label_size(n), "MB (one replica)")
            ax.tick_params(axis="x", rotation=35)
        made.append(save(fig, folder, "05_storage.png"))

    lookup = medians(rows, "lookup")
    if lookup:
        grouped_order = {k: lookup[k] for k in ("point_get", "latest_10_by_prefix", "full_scan_filter")
                         if k in lookup}
        fig, ax = plt.subplots(figsize=(7, 4))
        grouped(ax, grouped_order, "HBase lookups: with and without the row key", "seconds (log scale)")
        ax.set_yscale("log")
        made.append(save(fig, folder, "06_hbase_lookups.png"))
    return made


def business_chart(results, size, folder):
    path = results / str(size) / "q4_irrigation.csv"
    if not path.exists():
        return None, []
    with open(path, encoding="utf-8") as handle:
        zones = sorted(line.strip().split(",") for line in handle if line.strip())
    fig, ax = plt.subplots(figsize=(7, 4))
    bars = ax.bar([z[0] for z in zones], [float(z[1]) for z in zones], 0.6, color=COLORS[0])
    ax.bar_label(bars, labels=["%s\n%s" % (z[1], z[4]) for z in zones], fontsize=8, color=INK)
    ax.axhline(20, color=MUTED, linestyle="--", linewidth=1)
    ax.set_ylim(0, max(float(z[1]) for z in zones) * 1.3)
    style(ax, "Average soil moisture by zone (dashed: irrigate below 20%)", "soil moisture %")
    return save(fig, folder, "07_zone_moisture.png"), zones


def table(headers, body):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines) + "\n"


def timing_table(series, names=None, digits=2):
    sizes = sorted({n for v in series.values() for n in v})
    body = [[(names or {}).get(v, v)] + [("%.*f" % (digits, s[n])) if n in s else "-" for n in sizes]
            for v, s in series.items()]
    return table(["Variant"] + [label_size(n) for n in sizes], body)


def scaling_notes(rows):
    """How much slower each step gets compared with how much bigger the data gets."""
    notes = []
    for stage in ("ingest", "process", "hbase_load", "aggregate"):
        for variant, by_size in medians(rows, stage).items():
            if variant == "shell_row_by_row" or len(by_size) < 2:
                continue
            low, high = min(by_size), max(by_size)
            if by_size[low] > 0:
                notes.append([variant, "%.0fx" % (high / low), "%.1fx" % (by_size[high] / by_size[low])])
    return notes


def build(results, run_id=None):
    rows = load_metrics(results / "metrics.csv", run_id)
    if not rows:
        raise SystemExit("No matching rows in %s" % (results / "metrics.csv"))
    folder = results / "charts"
    folder.mkdir(exist_ok=True)
    charts = performance_charts(rows, folder)
    sizes = sorted({int(r["rows"]) for r in rows})
    largest = sizes[-1]
    zone_chart, zones = business_chart(results, largest, folder)

    report = ["# Pipeline results\n"]
    machine = results / "machine.json"
    if machine.exists():
        m = json.loads(machine.read_text(encoding="utf-8"))
        report.append("Machine: %s, %s CPUs. Sizes: %s.\n" % (
            m["os"], m["cpus"], ", ".join(label_size(n) for n in sizes)))
    report.append("Times are medians. HDFS, MapReduce and HBase times include Java start-up; "
                  "Hive query times do not.\n")

    report.append("## What the farm gains\n")
    if zones:
        report.append(table(["Zone", "Avg moisture %", "Dry readings %", "Avg rain mm", "Action"], zones))
    alerts = results / str(largest) / "q1_alerts.csv"
    faulty = results / str(largest) / "q6_faulty.csv"
    if alerts.exists() and faulty.exists():
        alert_rows = [l.split(",") for l in alerts.read_text(encoding="utf-8").splitlines() if l]
        bad = [l.split(",") for l in faulty.read_text(encoding="utf-8").splitlines() if l]
        by_zone = defaultdict(int)
        for r in alert_rows:
            by_zone[r[0]] += 1
        report.append("- Sensors with heat-and-drought alerts, by zone: %s"
                      % (", ".join("%s: %d" % z for z in sorted(by_zone.items())) or "none"))
        report.append("- Sensors to repair or replace (%d): %s\n"
                      % (len(bad), ", ".join(sorted("%s (%s)" % (r[0], r[1]) for r in bad)) or "none"))
    if zone_chart:
        report.append("![zones](charts/%s)\n" % zone_chart)

    report.append("## Correctness checks\n")
    checks = []
    for n in sizes:
        path = results / str(n) / "checks.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            failed = [c["check"] for c in data if not c["passed"]]
            checks.append([label_size(n), "%d/%d" % (len(data) - len(failed), len(data)),
                           ", ".join(failed) or "-"])
    report.append(table(["Rows", "Passed", "Failed checks"], checks))

    report.append("## Performance\n")
    for stage, title in [("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning"),
                         ("hbase_load", "HBase loading"), ("aggregate", "Daily averages"),
                         ("hive_build", "Hive table builds")]:
        series = medians(rows, stage)
        if series:
            report.append("### %s (seconds)\n" % title)
            report.append(timing_table(series))
            report.append("Throughput (records/second)\n")
            report.append(timing_table(throughput(rows, stage), digits=0))
    for stage, title, digits in [("lookup", "HBase lookups (seconds)", 4),
                                 ("hive_query", "Hive queries (seconds)", 2)]:
        series = medians(rows, stage)
        if series:
            report.append("### %s\n" % title)
            report.append(timing_table(series, digits=digits))
    storage = medians(rows, "storage", "bytes")
    if storage:
        report.append("### Storage (bytes, one replica)\n")
        report.append(timing_table(storage, digits=0))
    skipped = sorted({(r["stage"], r["variant"], r["status"]) for r in rows if r["status"] != "ok"})
    if skipped:
        report.append("### Not measured\n")
        report.append(table(["Stage", "Variant", "Status"], skipped))
    notes = scaling_notes(rows)
    if notes:
        report.append("## Scaling: data growth vs time growth\n")
        report.append("Time growing more slowly than data means fixed start-up cost dominated the small run.\n")
        report.append(table(["Step", "Data grew", "Time grew"], notes))
    report.append("## Charts\n")
    report += ["![%s](charts/%s)\n" % (c, c) for c in charts]
    path = results / "report.md"
    path.write_text("\n".join(report), encoding="utf-8")
    return path, charts, zones


def main():
    parser = argparse.ArgumentParser(description="Summarise pipeline results")
    parser.add_argument("--results", default=str(Path(__file__).resolve().parent / "results"))
    parser.add_argument("--run-id", help="use one specific run instead of the latest per size")
    args = parser.parse_args()
    path, charts, zones = build(Path(args.results), args.run_id)
    for z in zones:
        print("  %s  moisture %s%%  ->  %s" % (z[0], z[1], z[4]))
    print("Report: %s\nCharts: %d files in %s" % (path, len(charts) + bool(zones), path.parent / "charts"))


if __name__ == "__main__":
    main()
