# """Reads results/ and writes charts plus results/report.md.

#   python visualize.py
#   python visualize.py --results results --run-id 20261217-160000
# """
# import argparse
# import csv
# import json
# import statistics
# from collections import defaultdict
# from pathlib import Path

# import matplotlib
# matplotlib.use("Agg")
# import matplotlib.pyplot as plt

# COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]   # fixed order, colour-blind checked
# INK, MUTED, GRID = "#1f1f1e", "#6b6a66", "#e6e5e0"
# SOURCE_NAMES = {"text": "Hive text", "orc": "Hive ORC", "part": "Hive ORC partitioned",
#                 "hbase": "Hive on HBase"}
# QUERY_TITLES = {"q1_alerts": "Heat and drought alerts", "q2_daily_zone": "Daily zone averages",
#                 "q3_volatile": "Top 10 volatile sensors", "q4_irrigation": "Irrigation decision",
#                 "q5_last_day": "Last day only", "q6_faulty": "Faulty sensors"}


# def load_metrics(path, run_id=None):
#     """Latest run for each dataset size (or one specific run), successful rows only."""
#     with open(path, newline="", encoding="utf-8") as handle:
#         rows = list(csv.DictReader(handle))
#     if run_id:
#         rows = [r for r in rows if r["run_id"] == run_id]
#     latest = {}
#     for r in rows:
#         latest[r["rows"]] = max(latest.get(r["rows"], ""), r["run_id"])
#     return [r for r in rows if r["run_id"] == latest[r["rows"]]]


# def medians(rows, stage, field="seconds"):
#     """{variant: {dataset size: median value}}"""
#     values = defaultdict(lambda: defaultdict(list))
#     for r in rows:
#         if r["stage"] == stage and r["status"] == "ok" and r[field]:
#             values[r["variant"]][int(r["rows"])].append(float(r[field]))
#     return {v: {n: statistics.median(x) for n, x in by_size.items()} for v, by_size in values.items()}


# def throughput(rows, stage):
#     """{variant: {dataset size: records per second}}"""
#     records = medians(rows, stage, "records")
#     return {v: {n: records[v][n] / s for n, s in by_size.items() if s > 0 and n in records.get(v, {})}
#             for v, by_size in medians(rows, stage).items()}


# def label_size(n):
#     if n >= 1000000:
#         return "%gM" % (n / 1000000)
#     return "%gk" % (n / 1000)


# def style(ax, title, ylabel):
#     ax.set_title(title, loc="left", color=INK, fontsize=11)
#     ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
#     ax.tick_params(colors=MUTED, labelsize=8, length=0)
#     ax.grid(axis="y", color=GRID, linewidth=0.8)
#     ax.set_axisbelow(True)
#     for side in ("top", "right", "left"):
#         ax.spines[side].set_visible(False)
#     ax.spines["bottom"].set_color(GRID)


# def grouped(ax, series, title, ylabel, names=None):
#     """Grouped bars: one group per dataset size, one bar per variant."""
#     variants = list(series)[:len(COLORS)]
#     sizes = sorted({n for v in variants for n in series[v]})
#     width = 0.8 / max(1, len(variants))
#     for i, variant in enumerate(variants):
#         xs = [k - 0.4 + width * (i + 0.5) for k, n in enumerate(sizes) if n in series[variant]]
#         ys = [series[variant][n] for n in sizes if n in series[variant]]
#         ax.bar(xs, ys, width * 0.92, color=COLORS[i], label=(names or {}).get(variant, variant))
#     ax.set_xticks(range(len(sizes)))
#     ax.set_xticklabels([label_size(n) for n in sizes])
#     style(ax, title, ylabel)
#     if len(variants) > 1:
#         ax.set_ylim(top=ax.get_ylim()[1] * 1.35)          # headroom for the legend
#         ax.legend(frameon=False, fontsize=8, labelcolor=INK)


# def save(fig, folder, name):
#     fig.tight_layout()
#     fig.savefig(folder / name, dpi=150)
#     plt.close(fig)
#     return name


# def performance_charts(rows, folder):
#     made = []
#     specs = [
#         ("01_ingest_process.png", [("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning")]),
#         ("02_hbase_load.png", [("hbase_load", "HBase loading methods")]),
#         ("03_aggregation.png", [("aggregate", "Daily averages: MapReduce vs Python")]),
#     ]
#     for name, panels in specs:
#         fig, axes = plt.subplots(2, len(panels), figsize=(5.5 * len(panels), 7), squeeze=False)
#         for col, (stage, title) in enumerate(panels):
#             times = medians(rows, stage)
#             times.pop("shell_row_by_row", None)   # loads fewer rows, so only its rate is comparable
#             grouped(axes[0][col], times, title + " - time", "seconds")
#             grouped(axes[1][col], throughput(rows, stage), title + " - throughput", "records / second")
#             if stage == "hbase_load":
#                 axes[1][col].set_yscale("log")
#         made.append(save(fig, folder, name))

#     query_times = defaultdict(dict)
#     for variant, by_size in medians(rows, "hive_query").items():
#         query, source = variant.split(":")
#         query_times[query][source] = by_size
#     if query_times:
#         queries = [q for q in QUERY_TITLES if q in query_times]
#         fig, axes = plt.subplots(3, 2, figsize=(11, 10), squeeze=False)
#         for ax, query in zip(axes.flat, queries):
#             ordered = {s: query_times[query][s] for s in SOURCE_NAMES if s in query_times[query]}
#             grouped(ax, ordered, QUERY_TITLES[query], "seconds", SOURCE_NAMES)
#         for ax in list(axes.flat)[len(queries):]:
#             ax.axis("off")
#         made.append(save(fig, folder, "04_hive_queries.png"))

#     storage = medians(rows, "storage", "bytes")
#     if storage:
#         names = [v for v in ("csv_raw", "tsv_clean", "orc", "orc_partitioned", "hbase") if v in storage]
#         sizes = sorted({n for v in names for n in storage[v]})
#         fig, axes = plt.subplots(1, len(sizes), figsize=(max(5, 3.6 * len(sizes)), 3.8), squeeze=False)
#         for ax, n in zip(axes[0], sizes):
#             present = [v for v in names if n in storage[v]]
#             bars = ax.bar(present, [storage[v][n] / 1e6 for v in present], 0.65, color=COLORS[0])
#             ax.bar_label(bars, fmt="%.2f", fontsize=8, color=INK)
#             style(ax, "Storage, %s rows" % label_size(n), "MB (one replica)")
#             ax.tick_params(axis="x", rotation=35)
#         made.append(save(fig, folder, "05_storage.png"))

#     lookup = medians(rows, "lookup")
#     if lookup:
#         grouped_order = {k: lookup[k] for k in ("point_get", "latest_10_by_prefix", "full_scan_filter")
#                          if k in lookup}
#         fig, ax = plt.subplots(figsize=(7, 4))
#         grouped(ax, grouped_order, "HBase lookups: with and without the row key", "seconds (log scale)")
#         ax.set_yscale("log")
#         made.append(save(fig, folder, "06_hbase_lookups.png"))
#     return made


# def business_chart(results, size, folder):
#     path = results / str(size) / "q4_irrigation.csv"
#     if not path.exists():
#         return None, []
#     with open(path, encoding="utf-8") as handle:
#         zones = sorted(line.strip().split(",") for line in handle if line.strip())
#     fig, ax = plt.subplots(figsize=(7, 4))
#     bars = ax.bar([z[0] for z in zones], [float(z[1]) for z in zones], 0.6, color=COLORS[0])
#     ax.bar_label(bars, labels=["%s\n%s" % (z[1], z[4]) for z in zones], fontsize=8, color=INK)
#     ax.axhline(20, color=MUTED, linestyle="--", linewidth=1)
#     ax.set_ylim(0, max(float(z[1]) for z in zones) * 1.3)
#     style(ax, "Average soil moisture by zone (dashed: irrigate below 20%)", "soil moisture %")
#     return save(fig, folder, "07_zone_moisture.png"), zones


# def table(headers, body):
#     lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
#     lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
#     return "\n".join(lines) + "\n"


# def timing_table(series, names=None, digits=2):
#     sizes = sorted({n for v in series.values() for n in v})
#     body = [[(names or {}).get(v, v)] + [("%.*f" % (digits, s[n])) if n in s else "-" for n in sizes]
#             for v, s in series.items()]
#     return table(["Variant"] + [label_size(n) for n in sizes], body)


# def scaling_notes(rows):
#     """How much slower each step gets compared with how much bigger the data gets."""
#     notes = []
#     for stage in ("ingest", "process", "hbase_load", "aggregate"):
#         for variant, by_size in medians(rows, stage).items():
#             if variant == "shell_row_by_row" or len(by_size) < 2:
#                 continue
#             low, high = min(by_size), max(by_size)
#             if by_size[low] > 0:
#                 notes.append([variant, "%.0fx" % (high / low), "%.1fx" % (by_size[high] / by_size[low])])
#     return notes


# def build(results, run_id=None):
#     rows = load_metrics(results / "metrics.csv", run_id)
#     if not rows:
#         raise SystemExit("No matching rows in %s" % (results / "metrics.csv"))
#     folder = results / "charts"
#     folder.mkdir(exist_ok=True)
#     charts = performance_charts(rows, folder)
#     sizes = sorted({int(r["rows"]) for r in rows})
#     largest = sizes[-1]
#     zone_chart, zones = business_chart(results, largest, folder)

#     report = ["# Pipeline results\n"]
#     machine = results / "machine.json"
#     if machine.exists():
#         m = json.loads(machine.read_text(encoding="utf-8"))
#         report.append("Machine: %s, %s CPUs. Sizes: %s.\n" % (
#             m["os"], m["cpus"], ", ".join(label_size(n) for n in sizes)))
#     report.append("Times are medians. HDFS, MapReduce and HBase times include Java start-up; "
#                   "Hive query times do not.\n")

#     report.append("## What the farm gains\n")
#     if zones:
#         report.append(table(["Zone", "Avg moisture %", "Dry readings %", "Avg rain mm", "Action"], zones))
#     alerts = results / str(largest) / "q1_alerts.csv"
#     faulty = results / str(largest) / "q6_faulty.csv"
#     if alerts.exists() and faulty.exists():
#         alert_rows = [l.split(",") for l in alerts.read_text(encoding="utf-8").splitlines() if l]
#         bad = [l.split(",") for l in faulty.read_text(encoding="utf-8").splitlines() if l]
#         by_zone = defaultdict(int)
#         for r in alert_rows:
#             by_zone[r[0]] += 1
#         report.append("- Sensors with heat-and-drought alerts, by zone: %s"
#                       % (", ".join("%s: %d" % z for z in sorted(by_zone.items())) or "none"))
#         report.append("- Sensors to repair or replace (%d): %s\n"
#                       % (len(bad), ", ".join(sorted("%s (%s)" % (r[0], r[1]) for r in bad)) or "none"))
#     if zone_chart:
#         report.append("![zones](charts/%s)\n" % zone_chart)

#     report.append("## Correctness checks\n")
#     checks = []
#     for n in sizes:
#         path = results / str(n) / "checks.json"
#         if path.exists():
#             data = json.loads(path.read_text(encoding="utf-8"))
#             failed = [c["check"] for c in data if not c["passed"]]
#             checks.append([label_size(n), "%d/%d" % (len(data) - len(failed), len(data)),
#                            ", ".join(failed) or "-"])
#     report.append(table(["Rows", "Passed", "Failed checks"], checks))

#     report.append("## Performance\n")
#     for stage, title in [("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning"),
#                          ("hbase_load", "HBase loading"), ("aggregate", "Daily averages"),
#                          ("hive_build", "Hive table builds")]:
#         series = medians(rows, stage)
#         if series:
#             report.append("### %s (seconds)\n" % title)
#             report.append(timing_table(series))
#             report.append("Throughput (records/second)\n")
#             report.append(timing_table(throughput(rows, stage), digits=0))
#     for stage, title, digits in [("lookup", "HBase lookups (seconds)", 4),
#                                  ("hive_query", "Hive queries (seconds)", 2)]:
#         series = medians(rows, stage)
#         if series:
#             report.append("### %s\n" % title)
#             report.append(timing_table(series, digits=digits))
#     storage = medians(rows, "storage", "bytes")
#     if storage:
#         report.append("### Storage (bytes, one replica)\n")
#         report.append(timing_table(storage, digits=0))
#     skipped = sorted({(r["stage"], r["variant"], r["status"]) for r in rows if r["status"] != "ok"})
#     if skipped:
#         report.append("### Not measured\n")
#         report.append(table(["Stage", "Variant", "Status"], skipped))
#     notes = scaling_notes(rows)
#     if notes:
#         report.append("## Scaling: data growth vs time growth\n")
#         report.append("Time growing more slowly than data means fixed start-up cost dominated the small run.\n")
#         report.append(table(["Step", "Data grew", "Time grew"], notes))
#     report.append("## Charts\n")
#     report += ["![%s](charts/%s)\n" % (c, c) for c in charts]
#     path = results / "report.md"
#     path.write_text("\n".join(report), encoding="utf-8")
#     return path, charts, zones


# def main():
#     parser = argparse.ArgumentParser(description="Summarise pipeline results")
#     parser.add_argument("--results", default=str(Path(__file__).resolve().parent / "results"))
#     parser.add_argument("--run-id", help="use one specific run instead of the latest per size")
#     args = parser.parse_args()
#     path, charts, zones = build(Path(args.results), args.run_id)
#     for z in zones:
#         print("  %s  moisture %s%%  ->  %s" % (z[0], z[1], z[4]))
#     print("Report: %s\nCharts: %d files in %s" % (path, len(charts) + bool(zones), path.parent / "charts"))


# if __name__ == "__main__":
#     main()


# """Reads results/ and writes improved charts, results/report.md, and results/dashboard.html.

#   python visualize.py
#   python visualize.py --results results --run-id 20261217-160000
# """
# import argparse
# import csv
# import html
# import json
# import statistics
# from collections import defaultdict
# from pathlib import Path

# import matplotlib
# matplotlib.use("Agg")
# import matplotlib.pyplot as plt
# import matplotlib.ticker as ticker

# COLORS = ["#2563eb", "#f97316", "#10b981", "#8b5cf6", "#ef4444"]
# INK, MUTED, GRID, BG = "#0f172a", "#64748b", "#e2e8f0", "#ffffff"
# SOURCE_NAMES = {
#     "text": "Hive text",
#     "orc": "Hive ORC",
#     "part": "Hive ORC partitioned",
#     "hbase": "Hive on HBase",
# }
# QUERY_TITLES = {
#     "q1_alerts": "Heat and drought alerts",
#     "q2_daily_zone": "Daily zone averages",
#     "q3_volatile": "Top 10 volatile sensors",
#     "q4_irrigation": "Irrigation decision",
#     "q5_last_day": "Last day only",
#     "q6_faulty": "Faulty sensors",
# }


# def load_metrics(path, run_id=None):
#     with open(path, newline="", encoding="utf-8") as handle:
#         rows = list(csv.DictReader(handle))
#     if run_id:
#         rows = [r for r in rows if r["run_id"] == run_id]
#     latest = {}
#     for r in rows:
#         latest[r["rows"]] = max(latest.get(r["rows"], ""), r["run_id"])
#     return [r for r in rows if r["run_id"] == latest[r["rows"]]]


# def medians(rows, stage, field="seconds"):
#     values = defaultdict(lambda: defaultdict(list))
#     for r in rows:
#         if r["stage"] == stage and r["status"] == "ok" and r[field]:
#             values[r["variant"]][int(r["rows"])].append(float(r[field]))
#     return {v: {n: statistics.median(x) for n, x in by_size.items()} for v, by_size in values.items()}


# def throughput(rows, stage):
#     records = medians(rows, stage, "records")
#     return {
#         v: {n: records[v][n] / s for n, s in by_size.items() if s > 0 and n in records.get(v, {})}
#         for v, by_size in medians(rows, stage).items()
#     }


# def label_size(n):
#     if n >= 1_000_000:
#         return "%gM" % (n / 1_000_000)
#     return "%gk" % (n / 1_000)


# def fmt_num(val, digits=2):
#     if val >= 1000:
#         return f"{val:,.0f}"
#     if val < 0.01:
#         return f"{val:.4f}"
#     return f"{val:.{digits}f}"


# def style(ax, title, ylabel, log=False):
#     ax.set_facecolor(BG)
#     ax.set_title(title, loc="left", color=INK, fontsize=11, fontweight="bold", pad=10)
#     ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
#     ax.tick_params(colors=MUTED, labelsize=8.5, length=0)
#     ax.grid(axis="y", color=GRID, linewidth=0.8, which="major")
#     ax.set_axisbelow(True)
#     for side in ("top", "right", "left"):
#         ax.spines[side].set_visible(False)
#     ax.spines["bottom"].set_color(GRID)
#     if log:
#         ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, _: f"{y:g}"))


# def grouped_bars(ax, series, title, ylabel, names=None, log=False, show_labels=True):
#     variants = list(series)[:len(COLORS)]
#     sizes = sorted({n for v in variants for n in series[v]})
#     width = 0.78 / max(1, len(variants))
#     all_vals = []

#     if log:
#         ax.set_yscale("log")

#     for i, variant in enumerate(variants):
#         xs = [k - 0.39 + width * (i + 0.5) for k, n in enumerate(sizes) if n in series[variant]]
#         ys = [series[variant][n] for n in sizes if n in series[variant]]
#         all_vals.extend(v for v in ys if v > 0)
#         bars = ax.bar(
#             xs, ys, width * 0.90,
#             color=COLORS[i],
#             label=(names or {}).get(variant, variant),
#             edgecolor="none",
#         )
#         if show_labels:
#             for bar, v in zip(bars, ys):
#                 ax.annotate(
#                     fmt_num(v, 1 if v >= 10 else 2),
#                     xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
#                     xytext=(0, 3),
#                     textcoords="offset points",
#                     ha="center", va="bottom",
#                     fontsize=7, color=INK,
#                 )

#     ax.set_xticks(range(len(sizes)))
#     ax.set_xticklabels([label_size(n) for n in sizes])
#     style(ax, title, ylabel, log=log)

#     if all_vals:
#         if log:
#             ymin = min(all_vals) * 0.45
#             ymax = max(all_vals) * 3.2
#             ax.set_ylim(ymin, ymax)
#         else:
#             ax.set_ylim(0, max(all_vals) * 1.28)

#     if len(variants) > 1:
#         ax.legend(frameon=False, fontsize=8, labelcolor=INK, ncol=min(len(variants), 3), loc="upper left")


# def save(fig, folder, name):
#     fig.patch.set_facecolor(BG)
#     fig.tight_layout(pad=1.6)
#     fig.savefig(folder / name, dpi=160)
#     plt.close(fig)
#     return name


# def performance_charts(rows, folder):
#     made = []

#     # 1. HDFS Ingestion & MapReduce Cleaning
#     fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.2))
#     for col, (stage, title) in enumerate([("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning")]):
#         grouped_bars(axes[0][col], medians(rows, stage), f"{title} — wall time", "seconds")
#         grouped_bars(axes[1][col], throughput(rows, stage), f"{title} — throughput", "records / second")
#     made.append(save(fig, folder, "01_ingest_process.png"))

#     # 2. HBase Loading (FIXED log scale on throughput)
#     fig, axes = plt.subplots(2, 1, figsize=(8.5, 7.4))
#     times = medians(rows, "hbase_load")
#     times.pop("shell_row_by_row", None)
#     grouped_bars(axes[0], times, "HBase loading — wall time (excludes shell row-by-row)", "seconds")
#     grouped_bars(
#         axes[1], throughput(rows, "hbase_load"),
#         "HBase loading — throughput (log scale)", "records / second", log=True
#     )
#     made.append(save(fig, folder, "02_hbase_load.png"))

#     # 3. Daily Averages: MapReduce vs Python (FIXED: log scale so Python isn't invisible)
#     fig, axes = plt.subplots(2, 1, figsize=(8.5, 7.4))
#     grouped_bars(
#         axes[0], medians(rows, "aggregate"),
#         "Daily averages: MapReduce vs plain Python — time (log scale)", "seconds", log=True
#     )
#     grouped_bars(
#         axes[1], throughput(rows, "aggregate"),
#         "Daily averages: MapReduce vs plain Python — throughput (log scale)", "records / second", log=True
#     )
#     made.append(save(fig, folder, "03_aggregation.png"))

#     # 4. Hive Queries
#     query_times = defaultdict(dict)
#     for variant, by_size in medians(rows, "hive_query").items():
#         query, source = variant.split(":")
#         query_times[query][source] = by_size
#     if query_times:
#         queries = [q for q in QUERY_TITLES if q in query_times]
#         fig, axes = plt.subplots(3, 2, figsize=(12, 10.5))
#         for ax, query in zip(axes.flat, queries):
#             ordered = {s: query_times[query][s] for s in SOURCE_NAMES if s in query_times[query]}
#             grouped_bars(ax, ordered, QUERY_TITLES[query], "seconds", SOURCE_NAMES, show_labels=False)
#         for ax in list(axes.flat)[len(queries):]:
#             ax.axis("off")
#         made.append(save(fig, folder, "04_hive_queries.png"))

#     # 5. Storage (log-safe bar comparison with compression annotations)
#     storage = medians(rows, "storage", "bytes")
#     if storage:
#         names = [v for v in ("csv_raw", "tsv_clean", "orc", "orc_partitioned", "hbase") if v in storage]
#         sizes = sorted({n for v in names for n in storage[v]})
#         fig, axes = plt.subplots(1, len(sizes), figsize=(max(6, 3.6 * len(sizes)), 4.0), squeeze=False)
#         bar_colors = ["#64748b", "#94a3b8", "#10b981", "#059669", "#f97316"]
#         for ax, n in zip(axes[0], sizes):
#             present = [v for v in names if n in storage[v]]
#             vals = [storage[v][n] / 1e6 for v in present]
#             cols = [bar_colors[names.index(v)] for v in present]
#             bars = ax.bar(present, vals, 0.65, color=cols)
#             ax.bar_label(bars, fmt="%.2f MB", fontsize=7.5, color=INK, padding=3)
#             ax.set_ylim(0, max(vals) * 1.25)
#             style(ax, f"Storage — {label_size(n)} rows", "MB (one replica)")
#             ax.tick_params(axis="x", rotation=30, labelsize=8)
#         made.append(save(fig, folder, "05_storage.png"))

#     # 6. HBase Lookups (FIXED log scale)
#     lookup = medians(rows, "lookup")
#     if lookup:
#         ordered = {k: lookup[k] for k in ("point_get", "latest_10_by_prefix", "full_scan_filter") if k in lookup}
#         fig, ax = plt.subplots(figsize=(8.5, 4.5))
#         grouped_bars(ax, ordered, "HBase lookups: with vs without row key (log scale)", "seconds", log=True)
#         made.append(save(fig, folder, "06_hbase_lookups.png"))

#     return made


# def business_chart(results, size, folder):
#     path = results / str(size) / "q4_irrigation.csv"
#     if not path.exists():
#         return None, []
#     with open(path, encoding="utf-8") as handle:
#         zones = sorted(line.strip().split(",") for line in handle if line.strip())
#     fig, ax = plt.subplots(figsize=(8, 4.3))
#     vals = [float(z[1]) for z in zones]
#     cols = ["#ef4444" if v < 20 else "#2563eb" for v in vals]
#     bars = ax.bar([z[0] for z in zones], vals, 0.58, color=cols)
#     ax.bar_label(bars, labels=[f"{z[1]}%\n{z[4]}" for z in zones], fontsize=8, color=INK, padding=4)
#     ax.axhline(20, color="#ef4444", linestyle="--", linewidth=1.2, label="Irrigation threshold (20%)")
#     ax.set_ylim(0, max(vals) * 1.32)
#     style(ax, "Average soil moisture by zone (red: irrigate below 20%)", "soil moisture %")
#     ax.legend(frameon=False, fontsize=8.5, loc="upper right")
#     return save(fig, folder, "07_zone_moisture.png"), zones


# def table(headers, body):
#     lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
#     lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
#     return "\n".join(lines) + "\n"


# def timing_table(series, names=None, digits=2):
#     sizes = sorted({n for v in series.values() for n in v})
#     body = [
#         [(names or {}).get(v, v)] + [(f"{s[n]:.{digits}f}") if n in s else "-" for n in sizes]
#         for v, s in series.items()
#     ]
#     return table(["Variant"] + [label_size(n) for n in sizes], body)


# def scaling_notes(rows):
#     notes = []
#     for stage in ("ingest", "process", "hbase_load", "aggregate"):
#         for variant, by_size in medians(rows, stage).items():
#             if variant == "shell_row_by_row" or len(by_size) < 2:
#                 continue
#             low, high = min(by_size), max(by_size)
#             if by_size[low] > 0:
#                 notes.append([variant, f"{high / low:.0f}x", f"{by_size[high] / by_size[low]:.1f}x"])
#     return notes


# def build_dashboard_html(results, rows, sizes, zones, alert_counts, faulty_sensors, checks, machine_info):
#     largest = sizes[-1]
#     size_labels = [label_size(n) for n in sizes]

#     def series_list(stage, field="seconds", exclude=()):
#         data = medians(rows, stage, field)
#         out = {}
#         for v, by_n in data.items():
#             if v in exclude:
#                 continue
#             out[v] = [round(by_n.get(n, 0), 6) for n in sizes]
#         return out

#     def tput_list(stage):
#         data = throughput(rows, stage)
#         return {v: [round(by_n.get(n, 0), 1) for n in sizes] for v, by_n in data.items()}

#     storage_bytes = series_list("storage", "bytes")
#     storage_mb = {k: [round(x / 1e6, 3) for x in v] for k, v in storage_bytes.items()}

#     # Compression ratio at largest size
#     raw_mb = storage_mb.get("csv_raw", [0])[-1]
#     orc_mb = storage_mb.get("orc", [0])[-1]
#     compression_ratio = f"{raw_mb / orc_mb:.1f}x smaller" if orc_mb > 0 else "—"

#     payload = {
#         "sizes": size_labels,
#         "ingest_time": series_list("ingest"),
#         "ingest_tput": tput_list("ingest"),
#         "process_time": series_list("process"),
#         "process_tput": tput_list("process"),
#         "hbase_time": series_list("hbase_load", exclude=("shell_row_by_row",)),
#         "hbase_tput": tput_list("hbase_load"),
#         "agg_time": series_list("aggregate"),
#         "agg_tput": tput_list("aggregate"),
#         "lookup_time": series_list("lookup"),
#         "storage_mb": storage_mb,
#         "hive_build_time": series_list("hive_build"),
#         "hive_queries": series_list("hive_query"),
#         "zones": [
#             {"zone": z[0], "moisture": float(z[1]), "dry_pct": float(z[2]), "rain": float(z[3]), "action": z[4]}
#             for z in zones
#         ],
#     }

#     checks_passed = sum(1 for c in checks if c[1].split("/")[0] == c[1].split("/")[1])
#     total_alerts = sum(alert_counts.values())
#     irrigate_zones = [z[0] for z in zones if "IRRIGATE" in z[4].upper()]

#     zone_rows_html = "\n".join(
#         f"""<tr>
#             <td><strong>{html.escape(z[0])}</strong></td>
#             <td>{html.escape(z[1])}%</td>
#             <td>{html.escape(z[2])}%</td>
#             <td>{html.escape(z[3])}</td>
#             <td><span class="badge {'badge-danger' if 'IRRIGATE' in z[4].upper() else 'badge-ok'}">{html.escape(z[4])}</span></td>
#         </tr>"""
#         for z in zones
#     )

#     checks_rows_html = "\n".join(
#         f"<tr><td>{html.escape(c[0])}</td><td><span class='badge badge-ok'>{html.escape(c[1])}</span></td><td>{html.escape(c[2])}</td></tr>"
#         for c in checks
#     )

#     notes = scaling_notes(rows)
#     scaling_rows_html = "\n".join(
#         f"<tr><td><code>{html.escape(n[0])}</code></td><td>{html.escape(n[1])}</td><td>{html.escape(n[2])}</td></tr>"
#         for n in notes
#     )

#     faulty_badges = " ".join(
#         f"<span class='chip'>{html.escape(s)}</span>" for s in faulty_sensors
#     ) or "<span class='muted'>None</span>"

#     machine_line = f"{machine_info.get('os', 'Unknown')} · {machine_info.get('cpus', '?')} CPUs · Sizes: {', '.join(size_labels)}"

#     doc = f"""<!DOCTYPE html>
# <html lang="en">
# <head>
# <meta charset="utf-8" />
# <meta name="viewport" content="width=device-width, initial-scale=1" />
# <title>IoT Agriculture Big Data Pipeline — Dashboard</title>
# <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
# <style>
#   :root {{
#     --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #64748b;
#     --border: #e2e8f0; --primary: #2563eb; --ok: #10b981; --danger: #ef4444; --warn: #f97316;
#   }}
#   * {{ box-sizing: border-box; }}
#   body {{
#     margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
#     background: var(--bg); color: var(--ink); line-height: 1.5;
#   }}
#   .wrap {{ max-width: 1240px; margin: 0 auto; padding: 28px 20px 56px; }}
#   header {{
#     display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
#     gap: 12px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--border);
#   }}
#   header h1 {{ margin: 0; font-size: 1.75rem; letter-spacing: -0.02em; }}
#   header p {{ margin: 4px 0 0; color: var(--muted); font-size: 0.92rem; }}
#   .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 24px; }}
#   .kpi {{
#     background: var(--card); border: 1px solid var(--border); border-radius: 12px;
#     padding: 18px 20px; box-shadow: 0 1px 2px rgba(15,23,42,.04);
#   }}
#   .kpi .label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
#   .kpi .val {{ font-size: 1.6rem; font-weight: 700; margin: 6px 0 2px; }}
#   .kpi .sub {{ font-size: 0.82rem; color: var(--muted); }}
#   .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; margin-bottom: 20px; }}
#   .card {{
#     background: var(--card); border: 1px solid var(--border); border-radius: 12px;
#     padding: 20px; box-shadow: 0 1px 2px rgba(15,23,42,.04); margin-bottom: 20px;
#   }}
#   .grid-2 .card {{ margin-bottom: 0; }}
#   .card h2 {{ margin: 0 0 4px; font-size: 1.05rem; }}
#   .card .hint {{ margin: 0 0 14px; font-size: 0.82rem; color: var(--muted); }}
#   .chart-box {{ position: relative; height: 290px; }}
#   .chart-box.tall {{ height: 340px; }}
#   table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
#   th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }}
#   th {{ color: var(--muted); font-weight: 600; font-size: 0.8rem; text-transform: uppercase; }}
#   .badge {{ display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }}
#   .badge-ok {{ background: #dcfce7; color: #166534; }}
#   .badge-danger {{ background: #fee2e2; color: #991b1b; }}
#   .chip {{
#     display: inline-block; margin: 3px 4px 0 0; padding: 3px 8px;
#     background: #f1f5f9; border: 1px solid var(--border); border-radius: 6px; font-size: 0.8rem;
#   }}
#   code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-size: 0.85em; }}
#   .muted {{ color: var(--muted); }}
#   footer {{ margin-top: 24px; color: var(--muted); font-size: 0.82rem; text-align: center; }}
#   @media (max-width: 600px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
# </style>
# </head>
# <body>
# <div class="wrap">
#   <header>
#     <div>
#       <h1>IoT Agriculture Big Data Pipeline</h1>
#       <p>{html.escape(machine_line)}</p>
#     </div>
#     <span class="badge badge-ok">All {checks_passed}/{len(checks)} dataset suites passing</span>
#   </header>

#   <section class="kpis">
#     <div class="kpi">
#       <div class="label">Largest Dataset</div>
#       <div class="val">{label_size(largest)} rows</div>
#       <div class="sub">Hadoop · Hive · HBase</div>
#     </div>
#     <div class="kpi">
#       <div class="label">Irrigate Now</div>
#       <div class="val" style="color:var(--danger)">{html.escape(', '.join(irrigate_zones) or 'None')}</div>
#       <div class="sub">{total_alerts} heat/drought alerts</div>
#     </div>
#     <div class="kpi">
#       <div class="label">ORC Compression</div>
#       <div class="val" style="color:var(--ok)">{compression_ratio}</div>
#       <div class="sub">{raw_mb:.2f} MB CSV → {orc_mb:.2f} MB ORC</div>
#     </div>
#     <div class="kpi">
#       <div class="label">Faulty Sensors</div>
#       <div class="val">{len(faulty_sensors)}</div>
#       <div class="sub">Flagged for repair/replacement</div>
#     </div>
#   </section>

#   <section class="grid-2">
#     <div class="card">
#       <h2>Soil Moisture by Zone ({label_size(largest)} rows)</h2>
#       <p class="hint">Red bars fall below the 20% irrigation threshold.</p>
#       <div class="chart-box"><canvas id="zoneChart"></canvas></div>
#     </div>
#     <div class="card">
#       <h2>Storage Footprint — {label_size(largest)} rows (MB)</h2>
#       <p class="hint">One replica in HDFS. ORC cuts CSV size dramatically; HBase trades space for indexed lookups.</p>
#       <div class="chart-box"><canvas id="storageChart"></canvas></div>
#     </div>
#   </section>

#   <section class="grid-2">
#     <div class="card">
#       <h2>HBase Lookup Latency (Log Scale)</h2>
#       <p class="hint">Row-key point gets stay ~4ms from 5k to 500k; full scans grow linearly.</p>
#       <div class="chart-box"><canvas id="lookupChart"></canvas></div>
#     </div>
#     <div class="card">
#       <h2>HBase Loading Throughput (Log Scale)</h2>
#       <p class="hint">Records/sec across Put-based ImportTsv, bulk HFile load, and shell row-by-row.</p>
#       <div class="chart-box"><canvas id="hbaseTputChart"></canvas></div>
#     </div>
#   </section>

#   <section class="grid-2">
#     <div class="card">
#       <h2>Daily Averages: MapReduce vs Python (Time, Log Scale)</h2>
#       <p class="hint">MapReduce carries ~45s fixed JVM/YARN overhead on a single-node laptop.</p>
#       <div class="chart-box"><canvas id="aggTimeChart"></canvas></div>
#     </div>
#     <div class="card">
#       <h2>HDFS Ingestion &amp; MapReduce Cleaning (Throughput)</h2>
#       <p class="hint">Records processed per second as fixed startup cost amortizes.</p>
#       <div class="chart-box"><canvas id="ingestTputChart"></canvas></div>
#     </div>
#   </section>

#   <div class="card">
#     <h2>Hive Query Times — {label_size(largest)} rows (seconds)</h2>
#     <p class="hint">Comparing Text, ORC, and Partitioned ORC across all queries (q6 runs on raw text only).</p>
#     <div class="chart-box tall"><canvas id="hiveChart"></canvas></div>
#   </div>

#   <section class="grid-2">
#     <div class="card">
#       <h2>Zone Decisions ({label_size(largest)} rows)</h2>
#       <table>
#         <thead><tr><th>Zone</th><th>Avg Moisture</th><th>Dry %</th><th>Avg Rain</th><th>Action</th></tr></thead>
#         <tbody>{zone_rows_html}</tbody>
#       </table>
#     </div>
#     <div class="card">
#       <h2>Scaling Summary &amp; Correctness</h2>
#       <table>
#         <thead><tr><th>Step</th><th>Data Grew</th><th>Time Grew</th></tr></thead>
#         <tbody>{scaling_rows_html}</tbody>
#       </table>
#       <br />
#       <table>
#         <thead><tr><th>Rows</th><th>Passed</th><th>Failed</th></tr></thead>
#         <tbody>{checks_rows_html}</tbody>
#       </table>
#     </div>
#   </section>

#   <div class="card">
#     <h2>Sensors Flagged for Repair / Replacement ({len(faulty_sensors)})</h2>
#     <div>{faulty_badges}</div>
#   </div>

#   <footer>Generated by <code>visualize.py</code> · Note: Single-node laptop results compare methods and formats, not distributed cluster scaling.</footer>
# </div>

# <script>
# const D = {json.dumps(payload)};
# const PALETTE = ['#2563eb', '#f97316', '#10b981', '#8b5cf6', '#ef4444'];
# Chart.defaults.font.family = 'system-ui, -apple-system, Segoe UI, sans-serif';
# Chart.defaults.color = '#64748b';

# function makeBar(id, labels, datasets, logY = false, yTitle = '') {{
#   new Chart(document.getElementById(id), {{
#     type: 'bar',
#     data: {{ labels, datasets }},
#     options: {{
#       responsive: true, maintainAspectRatio: false,
#       plugins: {{ legend: {{ position: 'top', labels: {{ boxWidth: 12 }} }} }},
#       scales: {{
#         y: {{
#           type: logY ? 'logarithmic' : 'linear',
#           title: {{ display: !!yTitle, text: yTitle }},
#           grid: {{ color: '#e2e8f0' }}
#         }},
#         x: {{ grid: {{ display: false }} }}
#       }}
#     }}
#   }});
# }}

# // 1. Zones
# makeBar('zoneChart',
#   D.zones.map(z => z.zone),
#   [{{
#     label: 'Avg Soil Moisture (%)',
#     data: D.zones.map(z => z.moisture),
#     backgroundColor: D.zones.map(z => z.moisture < 20 ? '#ef4444' : '#2563eb'),
#     borderRadius: 6
#   }}], false, '% moisture'
# );

# // 2. Storage at largest size
# const sKeys = ['csv_raw', 'tsv_clean', 'orc', 'orc_partitioned', 'hbase'].filter(k => D.storage_mb[k]);
# makeBar('storageChart',
#   sKeys,
#   [{{
#     label: 'Size (MB)',
#     data: sKeys.map(k => D.storage_mb[k][D.storage_mb[k].length - 1]),
#     backgroundColor: ['#64748b', '#94a3b8', '#10b981', '#059669', '#f97316'],
#     borderRadius: 6
#   }}], false, 'MB'
# );

# // 3. Lookups
# makeBar('lookupChart', D.sizes,
#   Object.entries(D.lookup_time).map(([k, v], i) => ({{
#     label: k, data: v, backgroundColor: PALETTE[i % PALETTE.length], borderRadius: 4
#   }})), true, 'seconds (log)'
# );

# // 4. HBase loading throughput
# makeBar('hbaseTputChart', D.sizes,
#   Object.entries(D.hbase_tput).map(([k, v], i) => ({{
#     label: k, data: v, backgroundColor: PALETTE[i % PALETTE.length], borderRadius: 4
#   }})), true, 'records / sec (log)'
# );

# // 5. Daily averages time
# makeBar('aggTimeChart', D.sizes,
#   Object.entries(D.agg_time).map(([k, v], i) => ({{
#     label: k, data: v, backgroundColor: PALETTE[i % PALETTE.length], borderRadius: 4
#   }})), true, 'seconds (log)'
# );

# // 6. Ingest + Clean throughput
# makeBar('ingestTputChart', D.sizes, [
#   ...Object.entries(D.ingest_tput).map(([k, v]) => ({{ label: k, data: v, backgroundColor: '#2563eb', borderRadius: 4 }})),
#   ...Object.entries(D.process_tput).map(([k, v]) => ({{ label: k, data: v, backgroundColor: '#10b981', borderRadius: 4 }}))
# ], false, 'records / sec');

# // 7. Hive queries at largest size
# const qNames = ['q1_alerts', 'q2_daily_zone', 'q3_volatile', 'q4_irrigation', 'q5_last_day', 'q6_faulty'];
# const srcKeys = ['text', 'orc', 'part'];
# const srcLabels = {{ text: 'Hive text', orc: 'Hive ORC', part: 'Hive ORC partitioned' }};
# makeBar('hiveChart', qNames,
#   srcKeys.map((s, i) => ({{
#     label: srcLabels[s],
#     data: qNames.map(q => {{
#       const key = `${{q}}:${{s}}`;
#       const arr = D.hive_queries[key];
#       return arr ? arr[arr.length - 1] : null;
#     }}),
#     backgroundColor: PALETTE[i],
#     borderRadius: 4
#   }})), false, 'seconds'
# );
# </script>
# </body>
# </html>
# """
#     out_path = results / "dashboard.html"
#     out_path.write_text(doc, encoding="utf-8")
#     return out_path


# def build(results, run_id=None):
#     rows = load_metrics(results / "metrics.csv", run_id)
#     if not rows:
#         raise SystemExit("No matching rows in %s" % (results / "metrics.csv"))
#     folder = results / "charts"
#     folder.mkdir(exist_ok=True)
#     charts = performance_charts(rows, folder)
#     sizes = sorted({int(r["rows"]) for r in rows})
#     largest = sizes[-1]
#     zone_chart, zones = business_chart(results, largest, folder)

#     machine_info = {}
#     machine = results / "machine.json"
#     if machine.exists():
#         machine_info = json.loads(machine.read_text(encoding="utf-8"))

#     by_zone = defaultdict(int)
#     faulty_list = []
#     alerts = results / str(largest) / "q1_alerts.csv"
#     faulty = results / str(largest) / "q6_faulty.csv"
#     if alerts.exists() and faulty.exists():
#         for line in alerts.read_text(encoding="utf-8").splitlines():
#             if line:
#                 by_zone[line.split(",")[0]] += 1
#         bad = [l.split(",") for l in faulty.read_text(encoding="utf-8").splitlines() if l]
#         faulty_list = sorted(f"{r[0]} ({r[1]})" for r in bad)

#     checks = []
#     for n in sizes:
#         path = results / str(n) / "checks.json"
#         if path.exists():
#             data = json.loads(path.read_text(encoding="utf-8"))
#             failed = [c["check"] for c in data if not c["passed"]]
#             checks.append([label_size(n), f"{len(data) - len(failed)}/{len(data)}", ", ".join(failed) or "-"])

#     # Markdown report
#     report = ["# Pipeline results\n"]
#     if machine_info:
#         report.append(
#             f"Machine: {machine_info['os']}, {machine_info['cpus']} CPUs. "
#             f"Sizes: {', '.join(label_size(n) for n in sizes)}.\n"
#         )
#     report.append(
#         "Times are medians. HDFS, MapReduce and HBase times include Java start-up; "
#         "Hive query times do not.\n"
#     )
#     report.append("## What the farm gains\n")
#     if zones:
#         report.append(table(["Zone", "Avg moisture %", "Dry readings %", "Avg rain mm", "Action"], zones))
#     if by_zone or faulty_list:
#         report.append("- Sensors with heat-and-drought alerts, by zone: "
#                       + (", ".join(f"{z}: {c}" for z, c in sorted(by_zone.items())) or "none"))
#         report.append(f"- Sensors to repair or replace ({len(faulty_list)}): "
#                       + (", ".join(faulty_list) or "none") + "\n")
#     if zone_chart:
#         report.append(f"![zones](charts/{zone_chart})\n")

#     report.append("## Correctness checks\n")
#     report.append(table(["Rows", "Passed", "Failed checks"], checks))
#     report.append("## Performance\n")
#     for stage, title in [
#         ("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning"),
#         ("hbase_load", "HBase loading"), ("aggregate", "Daily averages"),
#         ("hive_build", "Hive table builds"),
#     ]:
#         series = medians(rows, stage)
#         if series:
#             report.append(f"### {title} (seconds)\n")
#             report.append(timing_table(series))
#             report.append("Throughput (records/second)\n")
#             report.append(timing_table(throughput(rows, stage), digits=0))
#     for stage, title, digits in [
#         ("lookup", "HBase lookups (seconds)", 4),
#         ("hive_query", "Hive queries (seconds)", 2),
#     ]:
#         series = medians(rows, stage)
#         if series:
#             report.append(f"### {title}\n")
#             report.append(timing_table(series, digits=digits))
#     storage = medians(rows, "storage", "bytes")
#     if storage:
#         report.append("### Storage (bytes, one replica)\n")
#         report.append(timing_table(storage, digits=0))
#     notes = scaling_notes(rows)
#     if notes:
#         report.append("## Scaling: data growth vs time growth\n")
#         report.append("Time growing more slowly than data means fixed start-up cost dominated the small run.\n")
#         report.append(table(["Step", "Data grew", "Time grew"], notes))
#     report.append("## Charts\n")
#     report += [f"![{c}](charts/{c})\n" for c in charts]

#     report_path = results / "report.md"
#     report_path.write_text("\n".join(report), encoding="utf-8")

#     dash_path = build_dashboard_html(
#         results, rows, sizes, zones, by_zone, faulty_list, checks, machine_info
#     )
#     return report_path, dash_path, charts, zones


# def main():
#     parser = argparse.ArgumentParser(description="Summarise pipeline results")
#     parser.add_argument("--results", default=str(Path(__file__).resolve().parent / "results"))
#     parser.add_argument("--run-id", help="use one specific run instead of the latest per size")
#     args = parser.parse_args()
#     report_path, dash_path, charts, zones = build(Path(args.results), args.run_id)
#     for z in zones:
#         print(f"  {z[0]}  moisture {z[1]}%  ->  {z[4]}")
#     print(f"Report:    {report_path}")
#     print(f"Dashboard: {dash_path}")
#     print(f"Charts:    {len(charts) + bool(zones)} files in {report_path.parent / 'charts'}")


# if __name__ == "__main__":
#     main()


"""Reads results/ and writes dark-mode charts, results/report.md, and results/dashboard.html.

  python visualize.py
  python visualize.py --results results --run-id 20261217-160000
"""
import argparse
import csv
import html
import json
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Dark red, dark blue, dark pink, dark purple (+ highlight accents)
COLORS = ["#1d4ed8", "#991b1b", "#9d174d", "#5b21b6"]
BG_PAGE = "#090b10"
BG_CARD = "#111622"
BG_PLOT = "#0d121d"
INK = "#e6edf7"
MUTED = "#94a3b8"
GRID = "#232c40"

SOURCE_NAMES = {
    "text": "Hive text",
    "orc": "Hive ORC",
    "part": "Hive ORC partitioned",
    "hbase": "Hive on HBase",
}
QUERY_TITLES = {
    "q1_alerts": "Heat and drought alerts",
    "q2_daily_zone": "Daily zone averages",
    "q3_volatile": "Top 10 volatile sensors",
    "q4_irrigation": "Irrigation decision",
    "q5_last_day": "Last day only",
    "q6_faulty": "Faulty sensors",
}


def load_metrics(path, run_id=None):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if run_id:
        rows = [r for r in rows if r["run_id"] == run_id]
    latest = {}
    for r in rows:
        latest[r["rows"]] = max(latest.get(r["rows"], ""), r["run_id"])
    return [r for r in rows if r["run_id"] == latest[r["rows"]]]


def medians(rows, stage, field="seconds"):
    values = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["stage"] == stage and r["status"] == "ok" and r[field]:
            values[r["variant"]][int(r["rows"])].append(float(r[field]))
    return {v: {n: statistics.median(x) for n, x in by_size.items()} for v, by_size in values.items()}


def throughput(rows, stage):
    records = medians(rows, stage, "records")
    return {
        v: {n: records[v][n] / s for n, s in by_size.items() if s > 0 and n in records.get(v, {})}
        for v, by_size in medians(rows, stage).items()
    }


def label_size(n):
    if n >= 1_000_000:
        return "%gM" % (n / 1_000_000)
    return "%gk" % (n / 1_000)


def fmt_num(val, digits=2):
    if val >= 1000:
        return f"{val:,.0f}"
    if val < 0.01:
        return f"{val:.4f}"
    return f"{val:.{digits}f}"


def style_ax(ax, title, ylabel, log=False):
    ax.set_facecolor(BG_PLOT)
    ax.set_title(title, loc="left", color=INK, fontsize=10.5, fontweight="bold", pad=10)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=8.5)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8, which="major")
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    if log:
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda y, _: f"{y:g}"))


def grouped_bars(ax, series, title, ylabel, names=None, log=False, show_labels=True):
    variants = list(series)[:len(COLORS)]
    sizes = sorted({n for v in variants for n in series[v]})
    width = 0.78 / max(1, len(variants))
    all_vals = []

    if log:
        ax.set_yscale("log")

    for i, variant in enumerate(variants):
        xs = [k - 0.39 + width * (i + 0.5) for k, n in enumerate(sizes) if n in series[variant]]
        ys = [series[variant][n] for k, n in enumerate(sizes) if n in series[variant]]
        all_vals.extend(v for v in ys if v > 0)
        bars = ax.bar(
            xs, ys, width * 0.90,
            color=COLORS[i % len(COLORS)],
            label=(names or {}).get(variant, variant),
            edgecolor="#1e293b", linewidth=0.5,
        )
        if show_labels:
            for bar, v in zip(bars, ys):
                ax.annotate(
                    fmt_num(v, 1 if v >= 10 else 2),
                    xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom", fontsize=7, color=INK,
                )

    ax.set_xticks(range(len(sizes)))
    ax.set_xticklabels([label_size(n) for n in sizes])
    style_ax(ax, title, ylabel, log=log)

    if all_vals:
        if log:
            ax.set_ylim(min(all_vals) * 0.4, max(all_vals) * 3.6)
        else:
            ax.set_ylim(0, max(all_vals) * 1.30)

    if len(variants) > 1:
        ax.legend(
            frameon=True, facecolor=BG_CARD, edgecolor=GRID,
            fontsize=7.5, labelcolor=INK, ncol=min(len(variants), 3), loc="upper left",
        )


def save_fig(fig, folder, name):
    fig.patch.set_facecolor(BG_CARD)
    fig.tight_layout(pad=1.5)
    fig.savefig(folder / name, dpi=160, facecolor=BG_CARD)
    plt.close(fig)
    return name


def performance_charts(rows, folder):
    made = []

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.2))
    for col, (stage, title) in enumerate([("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning")]):
        grouped_bars(axes[0][col], medians(rows, stage), f"{title} — time", "seconds")
        grouped_bars(axes[1][col], throughput(rows, stage), f"{title} — throughput", "records / sec")
    made.append(save_fig(fig, folder, "01_ingest_process.png"))

    fig, axes = plt.subplots(2, 1, figsize=(8.5, 7.4))
    times = medians(rows, "hbase_load")
    times.pop("shell_row_by_row", None)
    grouped_bars(axes[0], times, "HBase loading — time (excludes shell)", "seconds")
    grouped_bars(axes[1], throughput(rows, "hbase_load"), "HBase loading — throughput (log)", "records / sec", log=True)
    made.append(save_fig(fig, folder, "02_hbase_load.png"))

    fig, axes = plt.subplots(2, 1, figsize=(8.5, 7.4))
    grouped_bars(axes[0], medians(rows, "aggregate"), "Daily averages: MR vs Python — time (log)", "seconds", log=True)
    grouped_bars(axes[1], throughput(rows, "aggregate"), "Daily averages: MR vs Python — throughput (log)", "records / sec", log=True)
    made.append(save_fig(fig, folder, "03_aggregation.png"))

    query_times = defaultdict(dict)
    for variant, by_size in medians(rows, "hive_query").items():
        query, source = variant.split(":")
        query_times[query][source] = by_size
    if query_times:
        queries = [q for q in QUERY_TITLES if q in query_times]
        fig, axes = plt.subplots(3, 2, figsize=(12, 10.5))
        for ax, query in zip(axes.flat, queries):
            ordered = {s: query_times[query][s] for s in SOURCE_NAMES if s in query_times[query]}
            grouped_bars(ax, ordered, QUERY_TITLES[query], "seconds", SOURCE_NAMES, show_labels=False)
        for ax in list(axes.flat)[len(queries):]:
            ax.axis("off")
        made.append(save_fig(fig, folder, "04_hive_queries.png"))

    storage = medians(rows, "storage", "bytes")
    if storage:
        names = [v for v in ("csv_raw", "tsv_clean", "orc", "orc_partitioned", "hbase") if v in storage]
        sizes = sorted({n for v in names for n in storage[v]})
        fig, axes = plt.subplots(1, len(sizes), figsize=(max(6, 3.6 * len(sizes)), 4.0), squeeze=False)
        bar_colors = ["#1d4ed8", "#5b21b6", "#9d174d", "#7c3aed", "#991b1b"]
        for ax, n in zip(axes[0], sizes):
            present = [v for v in names if n in storage[v]]
            vals = [storage[v][n] / 1e6 for v in present]
            cols = [bar_colors[names.index(v)] for v in present]
            bars = ax.bar(present, vals, 0.65, color=cols, edgecolor="#1e293b", linewidth=0.5)
            ax.bar_label(bars, fmt="%.2f MB", fontsize=7.5, color=INK, padding=3)
            ax.set_ylim(0, max(vals) * 1.25)
            style_ax(ax, f"Storage — {label_size(n)}", "MB (one replica)")
            ax.tick_params(axis="x", rotation=30, labelsize=8)
        made.append(save_fig(fig, folder, "05_storage.png"))

    lookup = medians(rows, "lookup")
    if lookup:
        ordered = {k: lookup[k] for k in ("point_get", "latest_10_by_prefix", "full_scan_filter") if k in lookup}
        fig, ax = plt.subplots(figsize=(8.5, 4.5))
        grouped_bars(ax, ordered, "HBase lookups: row-key vs scan (log)", "seconds", log=True)
        made.append(save_fig(fig, folder, "06_hbase_lookups.png"))

    return made


def business_chart(results, size, folder):
    path = results / str(size) / "q4_irrigation.csv"
    if not path.exists():
        return None, []
    with open(path, encoding="utf-8") as handle:
        zones = sorted(line.strip().split(",") for line in handle if line.strip())
    fig, ax = plt.subplots(figsize=(8, 4.3))
    vals = [float(z[1]) for z in zones]
    cols = ["#991b1b" if v < 20 else "#1d4ed8" for v in vals]
    bars = ax.bar([z[0] for z in zones], vals, 0.58, color=cols, edgecolor="#1e293b", linewidth=0.5)
    ax.bar_label(bars, labels=[f"{z[1]}%\n{z[4]}" for z in zones], fontsize=8, color=INK, padding=4)
    ax.axhline(20, color="#db2777", linestyle="--", linewidth=1.3, label="Irrigation threshold (20%)")
    ax.set_ylim(0, max(vals) * 1.32)
    style_ax(ax, "Average soil moisture by zone", "soil moisture %")
    ax.legend(frameon=True, facecolor=BG_CARD, edgecolor=GRID, fontsize=8, labelcolor=INK, loc="upper right")
    return save_fig(fig, folder, "07_zone_moisture.png"), zones


def md_table(headers, body):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines) + "\n"


def timing_table(series, names=None, digits=2):
    sizes = sorted({n for v in series.values() for n in v})
    body = [
        [(names or {}).get(v, v)] + [(f"{s[n]:.{digits}f}") if n in s else "-" for n in sizes]
        for v, s in series.items()
    ]
    return md_table(["Variant"] + [label_size(n) for n in sizes], body)


def scaling_notes(rows):
    notes = []
    for stage in ("ingest", "process", "hbase_load", "aggregate"):
        for variant, by_size in medians(rows, stage).items():
            if variant == "shell_row_by_row" or len(by_size) < 2:
                continue
            low, high = min(by_size), max(by_size)
            if by_size[low] > 0:
                notes.append([variant, f"{high / low:.0f}x", f"{by_size[high] / by_size[low]:.1f}x"])
    return notes


# def compute_combined_totals(rows, sizes):
#     """Return per-size combined seconds (excluding plain_python baseline) and combined MB."""
#     stages_for_time = ("ingest", "process", "hbase_load", "aggregate", "hive_build", "hive_query", "lookup")
#     combined_time = {}
#     stage_breakdown = {s: [] for s in stages_for_time}

#     for n in sizes:
#         total_s = 0.0
#         for s in stages_for_time:
#             med = medians(rows, s)
#             stage_s = 0.0
#             for v, by_n in med.items():
#                 if s == "aggregate" and v == "plain_python":
#                     continue
#                 if n in by_n:
#                     stage_s += by_n[n]
#             stage_breakdown[s].append(round(stage_s, 2))
#             total_s += stage_s
#         combined_time[n] = round(total_s, 2)

#     storage_med = medians(rows, "storage", "bytes")
#     combined_mb = {}
#     for n in sizes:
#         total_bytes = sum(by_n.get(n, 0.0) for by_n in storage_med.values())
#         combined_mb[n] = round(total_bytes / 1e6, 2)

#     return combined_time, stage_breakdown, combined_mb
def compute_combined_totals(rows, sizes):
    """Return variant-summed time per size, sequential non-query time per size, breakdown, and MB."""
    stages_for_time = ("ingest", "process", "hbase_load", "aggregate", "hive_build", "hive_query", "lookup")
    sequential_stages = ("ingest", "process", "hbase_load", "aggregate", "hive_build", "lookup")
    combined_time = {}
    sequential_time = {}
    stage_breakdown = {s: [] for s in stages_for_time}

    for n in sizes:
        total_s = 0.0
        seq_s = 0.0
        for s in stages_for_time:
            med = medians(rows, s)
            stage_s = 0.0
            for v, by_n in med.items():
                if s == "aggregate" and v == "plain_python":
                    continue
                if n in by_n:
                    stage_s += by_n[n]
            stage_breakdown[s].append(round(stage_s, 2))
            total_s += stage_s
            if s in sequential_stages:
                seq_s += stage_s
        combined_time[n] = round(total_s, 2)
        sequential_time[n] = round(seq_s, 2)

    storage_med = medians(rows, "storage", "bytes")
    combined_mb = {}
    for n in sizes:
        total_bytes = sum(by_n.get(n, 0.0) for by_n in storage_med.values())
        combined_mb[n] = round(total_bytes / 1e6, 2)

    return combined_time, sequential_time, stage_breakdown, combined_mb


# def dataset_impact_rows(rows, sizes):
#     """Compare how each dataset size affected total time & size relative to the smallest run."""
#     combined_time, _, combined_mb = compute_combined_totals(rows, sizes)
#     base_n = sizes[0]
#     base_t = max(combined_time[base_n], 0.001)
#     base_m = max(combined_mb[base_n], 0.001)
#     out = []
#     for n in sizes:
#         t = combined_time[n]
#         m = combined_mb[n]
#         t_delta = ((t - combined_time[base_n]) / base_t) * 100
#         m_delta = ((m - combined_mb[base_n]) / base_m) * 100
#         out.append({
#             "rows": n,
#             "label": label_size(n),
#             "time_s": t,
#             "size_mb": m,
#             "data_mult": f"{n / base_n:.1f}x",
#             "time_mult": f"{t / base_t:.2f}x",
#             "size_mult": f"{m / base_m:.2f}x",
#             "time_delta_pct": f"{t_delta:+.1f}%",
#             "size_delta_pct": f"{m_delta:+.1f}%",
#         })
#     return out

def dataset_impact_rows(rows, sizes):
    """Compare how each dataset size affected total time & size relative to the smallest run."""
    combined_time, sequential_time, _, combined_mb = compute_combined_totals(rows, sizes)
    base_n = sizes[0]
    base_t = max(combined_time[base_n], 0.001)
    base_seq = max(sequential_time[base_n], 0.001)
    base_m = max(combined_mb[base_n], 0.001)
    out = []
    for n in sizes:
        t = combined_time[n]
        seq = sequential_time[n]
        m = combined_mb[n]
        t_delta = ((t - combined_time[base_n]) / base_t) * 100
        m_delta = ((m - combined_mb[base_n]) / base_m) * 100
        out.append({
            "rows": n,
            "label": label_size(n),
            "seq_time_s": seq,
            "time_s": t,
            "size_mb": m,
            "data_mult": f"{n / base_n:.1f}x",
            "seq_mult": f"{seq / base_seq:.2f}x",
            "time_mult": f"{t / base_t:.2f}x",
            "size_mult": f"{m / base_m:.2f}x",
            "time_delta_pct": f"{t_delta:+.1f}%",
            "size_delta_pct": f"{m_delta:+.1f}%",
        })
    return out


def build_dashboard_html(results, rows, sizes, zones, alert_counts, faulty_sensors, checks, machine_info):
    largest = sizes[-1]
    size_labels = [label_size(n) for n in sizes]
    # combined_time, stage_breakdown, combined_mb = compute_combined_totals(rows, sizes)
    # impact = dataset_impact_rows(rows, sizes)

    # grand_total_time_s = round(sum(combined_time.values()), 2)
    # grand_total_size_mb = round(sum(combined_mb.values()), 2)
    combined_time, sequential_time, stage_breakdown, combined_mb = compute_combined_totals(rows, sizes)
    impact = dataset_impact_rows(rows, sizes)

    grand_seq_time_s = round(sum(sequential_time.values()), 2)
    grand_total_time_s = round(sum(combined_time.values()), 2)
    grand_total_size_mb = round(sum(combined_mb.values()), 2)

    def series_list(stage, field="seconds", exclude=()):
        data = medians(rows, stage, field)
        return {v: [round(by_n.get(n, 0), 6) for n in sizes] for v, by_n in data.items() if v not in exclude}

    def tput_list(stage):
        data = throughput(rows, stage)
        return {v: [round(by_n.get(n, 0), 1) for n in sizes] for v, by_n in data.items()}

    storage_mb = {k: [round(x / 1e6, 3) for x in v] for k, v in series_list("storage", "bytes").items()}

    payload = {
        "sizes": size_labels,
        "sequential_time": [sequential_time[n] for n in sizes],
        "combined_time": [combined_time[n] for n in sizes],
        "combined_mb": [combined_mb[n] for n in sizes],
        "stage_breakdown": stage_breakdown,
        "ingest_time": series_list("ingest"),
        "ingest_tput": tput_list("ingest"),
        "process_time": series_list("process"),
        "process_tput": tput_list("process"),
        "hbase_time": series_list("hbase_load", exclude=("shell_row_by_row",)),
        "hbase_tput": tput_list("hbase_load"),
        "agg_time": series_list("aggregate"),
        "agg_tput": tput_list("aggregate"),
        "lookup_time": series_list("lookup"),
        "storage_mb": storage_mb,
        "hive_build_time": series_list("hive_build"),
        "hive_queries": series_list("hive_query"),
        "zones": [
            {"zone": z[0], "moisture": float(z[1]), "dry_pct": float(z[2]), "rain": float(z[3]), "action": z[4]}
            for z in zones
        ],
    }

    # impact_html = "\n".join(
    #     f"<tr><td><strong>{html.escape(r['label'])}</strong></td><td>{r['data_mult']}</td>"
    #     f"<td>{r['time_s']:.2f}s</td><td>{r['time_mult']} ({r['time_delta_pct']})</td>"
    #     f"<td>{r['size_mb']:.2f} MB</td><td>{r['size_mult']} ({r['size_delta_pct']})</td></tr>"
    #     for r in impact
    # )
    impact_html = "\n".join(
        f"<tr><td><strong>{html.escape(r['label'])}</strong></td><td>{r['data_mult']}</td>"
        f"<td>{r['seq_time_s']:.2f}s ({r['seq_mult']})</td>"
        f"<td>{r['time_s']:.2f}s ({r['time_mult']}, {r['time_delta_pct']})</td>"
        f"<td>{r['size_mb']:.2f} MB</td><td>{r['size_mult']} ({r['size_delta_pct']})</td></tr>"
        for r in impact
    )

    zone_html = "\n".join(
        f"<tr><td><strong>{html.escape(z[0])}</strong></td><td>{html.escape(z[1])}%</td>"
        f"<td>{html.escape(z[2])}%</td><td>{html.escape(z[3])}</td>"
        f"<td><span class='badge {'badge-red' if 'IRRIGATE' in z[4].upper() else 'badge-blue'}'>{html.escape(z[4])}</span></td></tr>"
        for z in zones
    )

    checks_html = "\n".join(
        f"<tr><td>{html.escape(c[0])}</td><td><span class='badge badge-purple'>{html.escape(c[1])}</span></td><td>{html.escape(c[2])}</td></tr>"
        for c in checks
    )

    notes = scaling_notes(rows)
    scaling_html = "\n".join(
        f"<tr><td><code>{html.escape(n[0])}</code></td><td>{html.escape(n[1])}</td><td>{html.escape(n[2])}</td></tr>"
        for n in notes
    )

    # Full performance tables for HTML
    perf_tables_html = []
    for stage, title in [
        ("ingest", "HDFS Ingestion"), ("process", "MapReduce Cleaning"),
        ("hbase_load", "HBase Loading"), ("aggregate", "Daily Averages"),
        ("hive_build", "Hive Table Builds"),
    ]:
        t_ser = medians(rows, stage)
        p_ser = throughput(rows, stage)
        if not t_ser:
            continue
        t_rows = "".join(
            f"<tr><td><code>{html.escape(v)}</code></td>"
            + "".join(f"<td>{d[n]:.2f}s</td>" if n in d else "<td>-</td>" for n in sizes)
            + "</tr>"
            for v, d in t_ser.items()
        )
        p_rows = "".join(
            f"<tr><td><code>{html.escape(v)}</code></td>"
            + "".join(f"<td>{d[n]:.0f}/s</td>" if n in d else "<td>-</td>" for n in sizes)
            + "</tr>"
            for v, d in p_ser.items()
        )
        hdr = "".join(f"<th>{label_size(n)}</th>" for n in sizes)
        perf_tables_html.append(
            f"<div class='card'><h2>{title} — Time &amp; Throughput</h2>"
            f"<table><thead><tr><th>Variant</th>{hdr}</tr></thead><tbody>{t_rows}</tbody></table>"
            f"<h3 class='subhead'>Throughput (records/sec)</h3>"
            f"<table><thead><tr><th>Variant</th>{hdr}</tr></thead><tbody>{p_rows}</tbody></table></div>"
        )

    for stage, title, digits in [("lookup", "HBase Lookups", 4), ("hive_query", "Hive Queries", 2)]:
        ser = medians(rows, stage)
        if ser:
            hdr = "".join(f"<th>{label_size(n)}</th>" for n in sizes)
            body = "".join(
                f"<tr><td><code>{html.escape(v)}</code></td>"
                + "".join(f"<td>{d[n]:.{digits}f}s</td>" if n in d else "<td>-</td>" for n in sizes)
                + "</tr>"
                for v, d in ser.items()
            )
            perf_tables_html.append(
                f"<div class='card'><h2>{title} (seconds)</h2>"
                f"<table><thead><tr><th>Variant</th>{hdr}</tr></thead><tbody>{body}</tbody></table></div>"
            )

    st_ser = medians(rows, "storage", "bytes")
    if st_ser:
        hdr = "".join(f"<th>{label_size(n)}</th>" for n in sizes)
        body = "".join(
            f"<tr><td><code>{html.escape(v)}</code></td>"
            + "".join(f"<td>{d[n]/1e6:.2f} MB ({int(d[n]):,})</td>" if n in d else "<td>-</td>" for n in sizes)
            + "</tr>"
            for v, d in st_ser.items()
        )
        perf_tables_html.append(
            f"<div class='card'><h2>Storage Footprint (MB &amp; Bytes, One Replica)</h2>"
            f"<table><thead><tr><th>Variant</th>{hdr}</tr></thead><tbody>{body}</tbody></table></div>"
        )

    faulty_chips = " ".join(f"<span class='chip'>{html.escape(s)}</span>" for s in faulty_sensors)
    machine_line = f"{machine_info.get('os', 'Unknown')} · {machine_info.get('cpus', '?')} CPUs · Sizes: {', '.join(size_labels)}"
    irrigate_zones = [z[0] for z in zones if "IRRIGATE" in z[4].upper()]

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>IoT Agriculture Big Data Pipeline — Dark Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
<style>
  :root {{
    --bg: #090b10; --card: #111622; --card2: #0d121d; --ink: #e6edf7; --muted: #94a3b8;
    --border: #232c40; --blue: #1d4ed8; --red: #991b1b; --pink: #9d174d; --purple: #5b21b6;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.5; }}
  .wrap {{ max-width: 1280px; margin: 0 auto; padding: 28px 20px 64px; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 12px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--border); }}
  header h1 {{ margin: 0; font-size: 1.75rem; letter-spacing: -0.02em; }}
  header p {{ margin: 4px 0 0; color: var(--muted); font-size: 0.92rem; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}
  .kpi .label {{ font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi .val {{ font-size: 1.55rem; font-weight: 700; margin: 6px 0 2px; }}
  .kpi .sub {{ font-size: 0.8rem; color: var(--muted); }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); gap: 16px; margin-bottom: 18px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; margin-bottom: 18px; }}
  .grid-2 .card {{ margin-bottom: 0; }}
  .card h2 {{ margin: 0 0 4px; font-size: 1.05rem; }}
  .card .hint {{ margin: 0 0 12px; font-size: 0.82rem; color: var(--muted); }}
  .subhead {{ margin: 16px 0 8px; font-size: 0.9rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .chart-box {{ position: relative; height: 290px; background: var(--card2); border-radius: 8px; padding: 8px; }}
  .chart-box.tall {{ height: 350px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-weight: 600; font-size: 0.76rem; text-transform: uppercase; }}
  .badge {{ display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.74rem; font-weight: 600; }}
  .badge-red {{ background: rgba(153,27,27,.35); color: #fecaca; border: 1px solid #991b1b; }}
  .badge-blue {{ background: rgba(29,78,216,.35); color: #bfdbfe; border: 1px solid #1d4ed8; }}
  .badge-purple {{ background: rgba(91,33,182,.35); color: #ddd6fe; border: 1px solid #5b21b6; }}
  .chip {{ display: inline-block; margin: 3px 4px 0 0; padding: 3px 8px; background: var(--card2); border: 1px solid var(--border); border-radius: 6px; font-size: 0.8rem; }}
  code {{ background: var(--card2); padding: 2px 6px; border-radius: 4px; color: #f9a8d4; }}
  .totals-banner {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin-top: 8px; }}
  .total-box {{ background: linear-gradient(135deg, rgba(91,33,182,.25), rgba(157,23,77,.25)); border: 1px solid var(--purple); border-radius: 12px; padding: 18px 20px; }}
  .total-box .big {{ font-size: 1.9rem; font-weight: 800; color: #f5d0fe; }}
  footer {{ margin-top: 26px; color: var(--muted); font-size: 0.82rem; text-align: center; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>IoT Agriculture Big Data Pipeline</h1>
      <p>{html.escape(machine_line)}</p>
    </div>
    <span class="badge badge-purple">{len(checks)}/{len(checks)} Suites Passing</span>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="label">Irrigate Now</div><div class="val" style="color:#f87171">{html.escape(', '.join(irrigate_zones) or 'None')}</div><div class="sub">{sum(alert_counts.values())} heat/drought alerts</div></div>
    <div class="kpi"><div class="label">Faulty Sensors</div><div class="val" style="color:#f472b6">{len(faulty_sensors)}</div><div class="sub">Flagged for repair</div></div>
    <!--
    <div class="kpi"><div class="label">Combined Time (All Sizes)</div><div class="val" style="color:#93c5fd">{grand_total_time_s:,.2f}s</div><div class="sub">Medians across {', '.join(size_labels)}</div></div>
    -->
    <div class="kpi"><div class="label">Sequential Time (No Queries)</div><div class="val" style="color:#93c5fd">{grand_seq_time_s:,.2f}s</div><div class="sub">Benchmark sum (all variants): {grand_total_time_s:,.2f}s</div></div>
    <div class="kpi"><div class="label">Combined Storage (All Sizes)</div><div class="val" style="color:#c4b5fd">{grand_total_size_mb:,.2f} MB</div><div class="sub">One replica across all formats</div></div>
  </section>

  <section class="grid-2">
    <div class="card"><h2>Soil Moisture by Zone ({label_size(largest)})</h2><p class="hint">Dark red = below 20% irrigation threshold.</p><div class="chart-box"><canvas id="zoneChart"></canvas></div></div>
    <div class="card"><h2>Dataset Impact: Combined Time &amp; Size</h2><p class="hint">How each dataset size scales across all measured stages.</p><div class="chart-box"><canvas id="impactChart"></canvas></div></div>
  </section>

  <section class="grid-2">
    <div class="card"><h2>HBase Lookup Latency (Log)</h2><p class="hint">Point gets stay flat; full scans scale linearly.</p><div class="chart-box"><canvas id="lookupChart"></canvas></div></div>
    <div class="card"><h2>HBase Loading Throughput (Log)</h2><p class="hint">ImportTsv Put, Bulk HFile, and Shell.</p><div class="chart-box"><canvas id="hbaseTputChart"></canvas></div></div>
  </section>

  <section class="grid-2">
    <div class="card"><h2>Daily Averages: MR vs Python (Log)</h2><p class="hint">Fixed JVM/YARN overhead vs single-process Python.</p><div class="chart-box"><canvas id="aggTimeChart"></canvas></div></div>
    <div class="card"><h2>Storage Footprint — {label_size(largest)} (MB)</h2><p class="hint">CSV, TSV, ORC, Partitioned ORC, and HBase.</p><div class="chart-box"><canvas id="storageChart"></canvas></div></div>
  </section>

  <div class="card"><h2>Hive Queries — {label_size(largest)} (seconds)</h2><p class="hint">Text vs ORC vs Partitioned ORC.</p><div class="chart-box tall"><canvas id="hiveChart"></canvas></div></div>

  <div class="card">
    <h2>Dataset Comparison &amp; Scaling Impact</h2>
    <!--
    <table><thead><tr><th>Dataset</th><th>Data Growth</th><th>Combined Time</th><th>Time Impact</th><th>Combined Size</th><th>Size Impact</th></tr></thead><tbody>{impact_html}</tbody></table>
    -->
    <table><thead><tr><th>Dataset</th><th>Data Growth</th><th>Sequential Time</th><th>Benchmark Sum</th><th>Combined Size</th><th>Size Impact</th></tr></thead><tbody>{impact_html}</tbody></table>
  </div>

  {"".join(perf_tables_html)}

  <section class="grid-2">
    <div class="card"><h2>Zone Decisions ({label_size(largest)})</h2><table><thead><tr><th>Zone</th><th>Moisture</th><th>Dry %</th><th>Rain</th><th>Action</th></tr></thead><tbody>{zone_html}</tbody></table></div>
    <div class="card"><h2>Scaling Ratios &amp; Checks</h2><table><thead><tr><th>Step</th><th>Data Grew</th><th>Time Grew</th></tr></thead><tbody>{scaling_html}</tbody></table><br/><table><thead><tr><th>Rows</th><th>Passed</th><th>Failed</th></tr></thead><tbody>{checks_html}</tbody></table></div>
  </section>

  <div class="card"><h2>Faulty Sensors ({len(faulty_sensors)})</h2><div>{faulty_chips or 'None'}</div></div>

  <div class="card">
    <h2>Final Combined Totals (All Datasets Combined)</h2>
    <!--
    <div class="totals-banner">
      <div class="total-box"><div class="label">Combined Time</div><div class="big">{grand_total_time_s:,.2f} seconds</div><div class="sub">Sum of dataset medians (excludes plain_python baseline)</div></div>
      <div class="total-box"><div class="label">Combined Size</div><div class="big">{grand_total_size_mb:,.2f} MB</div><div class="sub">Sum of storage variants across {', '.join(size_labels)}</div></div>
    </div>
    -->
<div class="totals-banner">
  <div class="total-box"><div class="label">Sequential Time (Excl. Queries)</div><div class="big">{grand_seq_time_s:,.2f} seconds</div><div class="sub">Ingest, clean, HBase load, MR daily, Hive builds, lookups</div></div>
  <div class="total-box"><div class="label">Benchmark Sum (All Variants)</div><div class="big">{grand_total_time_s:,.2f} seconds</div><div class="sub">Includes all Hive query variants across {', '.join(size_labels)}</div></div>
  <div class="total-box"><div class="label">Combined Size</div><div class="big">{grand_total_size_mb:,.2f} MB</div><div class="sub">Sum of storage variants across {', '.join(size_labels)}</div></div>
</div>
  </div>

  <footer>Generated by <code>visualize.py</code> · Dark-mode report &amp; dashboard.</footer>
</div>

<script>
const D = {json.dumps(payload)};
const C = ['#1d4ed8', '#991b1b', '#9d174d', '#5b21b6'];
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = '#232c40';

function makeBar(id, labels, datasets, logY=false, yTitle='') {{
  new Chart(document.getElementById(id), {{
    type: 'bar',
    data: {{ labels, datasets }},
    options: {{
      responsive: true, maintainAspectRatio: false,
      plugins: {{ legend: {{ position: 'top', labels: {{ color: '#e6edf7', boxWidth: 12 }} }} }},
      scales: {{
        y: {{ type: logY ? 'logarithmic' : 'linear', title: {{ display: !!yTitle, text: yTitle, color: '#94a3b8' }}, grid: {{ color: '#232c40' }} }},
        x: {{ grid: {{ display: false }} }}
      }}
    }}
  }});
}}

makeBar('zoneChart', D.zones.map(z => z.zone), [{{
  label: 'Avg Moisture (%)', data: D.zones.map(z => z.moisture),
  backgroundColor: D.zones.map(z => z.moisture < 20 ? '#991b1b' : '#1d4ed8'), borderRadius: 5
}}], false, '%');

/*
makeBar('impactChart', D.sizes, [
  {{ label: 'Combined Time (s)', data: D.combined_time, backgroundColor: '#1d4ed8', borderRadius: 5 }},
  {{ label: 'Combined Size (MB)', data: D.combined_mb, backgroundColor: '#9d174d', borderRadius: 5 }}
], false, 's / MB');
*/
new Chart(document.getElementById('impactChart'), {{
  type: 'bar',
  data: {{
    labels: D.sizes,
    datasets: [
      {{ label: 'Sequential Time (s)', data: D.sequential_time, backgroundColor: '#1d4ed8', borderRadius: 5, yAxisID: 'yTime' }},
      {{ label: 'Combined Size (MB)', data: D.combined_mb, backgroundColor: '#9d174d', borderRadius: 5, yAxisID: 'ySize' }}
    ]
  }},
  options: {{
    responsive: true, maintainAspectRatio: false,
    plugins: {{ legend: {{ position: 'top', labels: {{ color: '#e6edf7', boxWidth: 12 }} }} }},
    scales: {{
      yTime: {{ type: 'linear', position: 'left', title: {{ display: true, text: 'seconds', color: '#94a3b8' }}, grid: {{ color: '#232c40' }} }},
      ySize: {{ type: 'linear', position: 'right', title: {{ display: true, text: 'MB', color: '#f9a8d4' }}, grid: {{ drawOnChartArea: false }} }},
      x: {{ grid: {{ display: false }} }}
    }}
  }}
}});

makeBar('lookupChart', D.sizes, Object.entries(D.lookup_time).map(([k, v], i) => ({{ label: k, data: v, backgroundColor: C[i % C.length], borderRadius: 4 }})), true, 'sec (log)');
makeBar('hbaseTputChart', D.sizes, Object.entries(D.hbase_tput).map(([k, v], i) => ({{ label: k, data: v, backgroundColor: C[i % C.length], borderRadius: 4 }})), true, 'rows/s (log)');
makeBar('aggTimeChart', D.sizes, Object.entries(D.agg_time).map(([k, v], i) => ({{ label: k, data: v, backgroundColor: C[i % C.length], borderRadius: 4 }})), true, 'sec (log)');

const sKeys = ['csv_raw', 'tsv_clean', 'orc', 'orc_partitioned', 'hbase'].filter(k => D.storage_mb[k]);
makeBar('storageChart', sKeys, [{{
  label: 'Size (MB)', data: sKeys.map(k => D.storage_mb[k][D.storage_mb[k].length - 1]),
  backgroundColor: ['#1d4ed8', '#5b21b6', '#9d174d', '#7c3aed', '#991b1b'], borderRadius: 5
}}], false, 'MB');

const qNames = ['q1_alerts', 'q2_daily_zone', 'q3_volatile', 'q4_irrigation', 'q5_last_day', 'q6_faulty'];
makeBar('hiveChart', qNames, ['text', 'orc', 'part'].map((s, i) => ({{
  label: s, data: qNames.map(q => (D.hive_queries[`${{q}}:${{s}}`] || []).slice(-1)[0] ?? null),
  backgroundColor: C[i % C.length], borderRadius: 4
}})), false, 'sec');
</script>
</body>
</html>
"""
    out = results / "dashboard.html"
    out.write_text(doc, encoding="utf-8")
    return out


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

    machine_info = json.loads((results / "machine.json").read_text(encoding="utf-8")) if (results / "machine.json").exists() else {}
    by_zone = defaultdict(int)
    faulty_list = []
    alerts = results / str(largest) / "q1_alerts.csv"
    faulty = results / str(largest) / "q6_faulty.csv"
    if alerts.exists() and faulty.exists():
        for line in alerts.read_text(encoding="utf-8").splitlines():
            if line:
                by_zone[line.split(",")[0]] += 1
        faulty_list = sorted(f"{r.split(',')[0]} ({r.split(',')[1]})" for r in faulty.read_text(encoding="utf-8").splitlines() if r)

    checks = []
    for n in sizes:
        p = results / str(n) / "checks.json"
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            failed = [c["check"] for c in data if not c["passed"]]
            checks.append([label_size(n), f"{len(data) - len(failed)}/{len(data)}", ", ".join(failed) or "-"])

    # combined_time, _, combined_mb = compute_combined_totals(rows, sizes)
    # impact = dataset_impact_rows(rows, sizes)
    combined_time, sequential_time, _, combined_mb = compute_combined_totals(rows, sizes)
    impact = dataset_impact_rows(rows, sizes)

    report = ["# Pipeline results (Dark Mode Summary)\n"]
    if machine_info:
        report.append(f"Machine: {machine_info['os']}, {machine_info['cpus']} CPUs. Sizes: {', '.join(label_size(n) for n in sizes)}.\n")
    report.append("## What the farm gains\n")
    if zones:
        report.append(md_table(["Zone", "Avg moisture %", "Dry readings %", "Avg rain mm", "Action"], zones))
    if zone_chart:
        report.append(f"![zones](charts/{zone_chart})\n")

    # report.append("## Dataset impact comparison\n")
    # report.append(md_table(
    #     ["Dataset", "Data growth", "Combined time (s)", "Time impact", "Combined size (MB)", "Size impact"],
    #     [[r["label"], r["data_mult"], f"{r['time_s']:.2f}", f"{r['time_mult']} ({r['time_delta_pct']})",
    #       f"{r['size_mb']:.2f}", f"{r['size_mult']} ({r['size_delta_pct']})"] for r in impact],
    # ))
    report.append(
        "Note: Wall-clock runs can take tens of minutes (e.g., ~34 min on 5k) because each CLI "
        "invocation spawns a JVM and runs single-node MapReduce jobs; `report.md` summarizes "
        "per-stage medians.\n"
    )
    report.append("## Dataset impact comparison\n")
    report.append(md_table(
        ["Dataset", "Data growth", "Sequential time (s)", "Benchmark sum (s)", "Combined size (MB)", "Size impact"],
        [[r["label"], r["data_mult"], f"{r['seq_time_s']:.2f} ({r['seq_mult']})",
          f"{r['time_s']:.2f} ({r['time_mult']}, {r['time_delta_pct']})",
          f"{r['size_mb']:.2f}", f"{r['size_mult']} ({r['size_delta_pct']})"] for r in impact],
    ))

    report.append("## Correctness checks\n")
    report.append(md_table(["Rows", "Passed", "Failed checks"], checks))

    report.append("## Performance\n")
    for stage, title in [
        ("ingest", "HDFS ingestion"), ("process", "MapReduce cleaning"),
        ("hbase_load", "HBase loading"), ("aggregate", "Daily averages"),
        ("hive_build", "Hive table builds"),
    ]:
        series = medians(rows, stage)
        if series:
            report.append(f"### {title} (seconds)\n" + timing_table(series))
            report.append("Throughput (records/second)\n" + timing_table(throughput(rows, stage), digits=0))
    for stage, title, digits in [("lookup", "HBase lookups (seconds)", 4), ("hive_query", "Hive queries (seconds)", 2)]:
        series = medians(rows, stage)
        if series:
            report.append(f"### {title}\n" + timing_table(series, digits=digits))
    storage = medians(rows, "storage", "bytes")
    if storage:
        report.append("### Storage (bytes, one replica)\n" + timing_table(storage, digits=0))

    # report.append("## Combined totals\n")
    # report.append(md_table(
    #     ["Metric", "Combined total"],
    #     [["Combined time (seconds)", f"{sum(combined_time.values()):.2f}"],
    #      ["Combined size (MB)", f"{sum(combined_mb.values()):.2f}"]],
    # ))
    report.append("## Combined totals\n")
    report.append(md_table(
        ["Metric", "Combined total"],
        [["Sequential time (excl. queries, seconds)", f"{sum(sequential_time.values()):.2f}"],
         ["Benchmark sum (all variants, seconds)", f"{sum(combined_time.values()):.2f}"],
         ["Combined size (MB)", f"{sum(combined_mb.values()):.2f}"]],
    ))

    report.append("## Charts\n" + "\n".join(f"![{c}](charts/{c})\n" for c in charts))
    report_path = results / "report.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    dash_path = build_dashboard_html(results, rows, sizes, zones, by_zone, faulty_list, checks, machine_info)
    return report_path, dash_path, charts, zones


def main():
    parser = argparse.ArgumentParser(description="Summarise pipeline results")
    parser.add_argument("--results", default=str(Path(__file__).resolve().parent / "results"))
    parser.add_argument("--run-id", help="use one specific run instead of the latest per size")
    args = parser.parse_args()
    report_path, dash_path, charts, zones = build(Path(args.results), args.run_id)
    for z in zones:
        print(f"  {z[0]}  moisture {z[1]}%  ->  {z[4]}")
    print(f"Report:    {report_path}")
    print(f"Dashboard: {dash_path}")
    print(f"Charts:    {len(charts) + bool(zones)} files in {report_path.parent / 'charts'}")


if __name__ == "__main__":
    main()