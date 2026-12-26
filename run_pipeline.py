"""Command line entry point.

  python run_pipeline.py check
  python run_pipeline.py run --rows 5000
  python run_pipeline.py run --rows 10000 100000 1000000 --repeats 3
  python run_pipeline.py clean --rows 5000
"""
import argparse
import json
import os
import platform
import sys
from datetime import datetime
from pathlib import Path

from agri import hbase_stage
from agri.cluster import ROOT, Cluster, CommandError
from agri.pipeline import run_size


def preflight(cluster):
    """Check each tool actually answers. Returns True if all do."""
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    cluster.log_file = work / "check.log"
    cluster.log_file.write_text("", encoding="utf-8")
    ping_hql, ping_rb = work / "ping.hql", work / "ping.rb"
    ping_hql.write_text("set agri.mark.start;\nSHOW DATABASES;\n", encoding="utf-8")
    ping_rb.write_text("status\nexit\n", encoding="ascii")

    def paths():
        for label, value in (("project folder", str(ROOT)), ("task python", cluster.python)):
            if " " in value:
                raise CommandError("%s path contains spaces: %s" % (label, value))

    tests = [("paths", paths),
             ("HDFS", lambda: cluster.dfs("-ls", cluster.uri("/"))),
             ("HDFS write", lambda: cluster.dfs("-mkdir", "-p", cluster.uri(cluster.base))),
             ("streaming jar", cluster.streaming_jar),
             ("HBase", lambda: cluster.hbase_shell(ping_rb)),
             ("HBase MapReduce jar", cluster.hbase_extra_jars),
             ("Hive", lambda: cluster.hive_file(ping_hql))]
    good = True
    for name, test in tests:
        try:
            test()
            print("  OK    " + name)
        except (CommandError, OSError) as error:
            good = False
            print("  FAIL  %s\n        %s" % (name, str(error).replace("\n", "\n        ")))
    return good


def main():
    parser = argparse.ArgumentParser(description="IoT agriculture pipeline on Hadoop, HBase and Hive")
    parser.add_argument("command", choices=["check", "run", "clean"])
    parser.add_argument("--rows", type=int, nargs="+", default=[5000], help="dataset sizes (default 5000)")
    parser.add_argument("--repeats", type=int, default=1, help="repeat queries and aggregations N times")
    parser.add_argument("--skip", nargs="+", default=[], choices=["bulk", "hive-hbase"])
    parser.add_argument("--config", default=str(ROOT / "config.ini"))
    parser.add_argument("--results", default=str(ROOT / "results"))
    args = parser.parse_args()
    if any(r < 1000 for r in args.rows):
        parser.error("--rows must be at least 1000")
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    try:
        cluster = Cluster(args.config)
    except CommandError as error:
        sys.exit(str(error))

    if args.command == "check":
        sys.exit(0 if preflight(cluster) else 1)

    if args.command == "clean":
        work = ROOT / "work"
        work.mkdir(exist_ok=True)
        cluster.log_file = work / "clean.log"
        for rows in args.rows:
            cluster.dfs("-rm", "-r", "-f", cluster.uri("%s/%d" % (cluster.base, rows)))
            script = work / "drop.hql"
            script.write_text("".join("DROP TABLE IF EXISTS agri.%s_%d;\n" % (t, rows)
                                      for t in ("raw", "text", "orc", "part")), encoding="utf-8")
            cluster.hive_file(script)
            # The HBase-backed Hive table may not exist, or its handler may not load.
            script.write_text("DROP TABLE IF EXISTS agri.hbase_%d;\n" % rows, encoding="utf-8")
            cluster.hive_file(script, check=False)
            hbase_stage.drop_tables(cluster, work, ["agri_%d" % rows, "agri_%d_bulk" % rows])
            print("Removed HDFS data and tables for %d rows" % rows)
        return

    if not preflight(cluster):
        sys.exit("Preflight failed. Fix the items above before running.")
    results = Path(args.results)
    results.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    machine = {"os": platform.platform(), "processor": platform.processor(),
               "cpus": os.cpu_count(), "python": platform.python_version()}
    (results / "machine.json").write_text(json.dumps(machine, indent=2), encoding="utf-8")

    all_passed = True
    for rows in args.rows:
        print("\n=== Dataset: %d rows ===" % rows)
        try:
            all_passed = run_size(cluster, rows, results, run_id, args.repeats, set(args.skip)) and all_passed
        except CommandError as error:
            sys.exit("\nPipeline stopped:\n%s" % error)
    print("\nFinished. %s" % ("All checks passed." if all_passed else "SOME CHECKS FAILED, see checks.json."))
    print("Next: python visualize.py")
    sys.exit(0 if all_passed else 2)


if __name__ == "__main__":
    main()
