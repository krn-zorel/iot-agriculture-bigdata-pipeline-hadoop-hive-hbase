"""Builds Hive scripts, runs them in one session and times each statement."""
import time
from string import Template

from .cluster import ROOT, CommandError

SETTINGS = """set hive.exec.dynamic.partition=true;
set hive.exec.dynamic.partition.mode=nonstrict;
set hive.compute.query.using.stats=false;
set hive.fetch.task.conversion=none;
set hive.auto.convert.join=false;
"""

BUILD_SETTINGS = SETTINGS + """set mapreduce.map.memory.mb=3072;
set mapreduce.map.java.opts=-Xmx2456m;
set mapreduce.reduce.memory.mb=3072;
set mapreduce.reduce.java.opts=-Xmx2456m;
set hive.exec.max.dynamic.partitions=2000;
set hive.exec.max.dynamic.partitions.pernode=1000;
set hive.exec.max.created.files=100000;
"""

QUERY_NAMES = ["q1_alerts", "q2_daily_zone", "q3_volatile", "q4_irrigation",
               "q5_last_day", "q6_faulty"]


def render(name, **values):
    text = (ROOT / "hive" / name).read_text(encoding="utf-8")
    return Template(text).substitute(**values)


def run_timed(cluster, script_path, labels):
    """Run a script containing `set agri.mark.<label>;` lines.

    Hive prints a line for each of these as it reaches them, so the gap between
    two lines is the time taken by the statements in between. JVM start-up is
    excluded because timing begins at the first mark.
    """
    seen = {}

    def watch(line):
        if "agri.mark." in line:
            label = line.split("agri.mark.", 1)[1].split()[0].strip("|;")
            seen.setdefault(label, time.perf_counter())

    cluster.hive_file(script_path, on_line=watch)
    missing = [l for l in ["start"] + labels if l not in seen]
    if missing:
        raise CommandError("Hive finished but these timing marks were not seen: %s. "
                           "See %s" % (missing, cluster.log_file))
    durations, previous = {}, seen["start"]
    for label in labels:
        durations[label] = seen[label] - previous
        previous = seen[label]
    return durations


def build_tables(cluster, work, n, raw_dir, clean_dir):
    script = work / "hive_tables.hql"
    script.write_text(BUILD_SETTINGS + render("01_tables.hql", n=n, raw_dir=cluster.uri(raw_dir),
                                        clean_dir=cluster.uri(clean_dir)), encoding="utf-8")
    return run_timed(cluster, script, ["external_tables", "build_orc", "build_orc_partitioned"])


def try_hbase_table(cluster, work, n, hbase_table):
    """Return (True, '') if Hive can read the HBase table, else (False, reason)."""
    script = work / "hive_hbase.hql"
    script.write_text(render("02_hbase_table.hql", n=n, hbase_table=hbase_table), encoding="utf-8")
    code, out, _ = cluster.hive_file(script, check=False)
    if code == 0 and not cluster.failure_in(out):
        return True, ""
    wanted = ("FAILED", "Error", "Exception")
    reason = cluster.failure_in(out) or next(
        (l.strip() for l in out.splitlines() if any(w in l for w in wanted)), "see log")
    return False, reason[:200]


def run_queries(cluster, work, n, sources, last_day, out_dir, repeats):
    """Run every query on every source. Returns {(query, source, run): seconds}."""
    body, labels, keys = [SETTINGS, "USE agri;", "set agri.mark.start;"], [], {}
    for run in range(1, repeats + 1):
        for source in sources:
            table = "%s_%s" % (source, n)
            for query in QUERY_NAMES:
                date_filter = ("ds = '%s'" % last_day if source == "part"
                               else "substr(ts, 1, 10) = '%s'" % last_day)
                # Fault detection needs the unfiltered readings.
                target = "raw_%s" % n if query == "q6_faulty" else table
                if query == "q6_faulty" and source != "text":
                    continue
                sql = render("queries/%s.sql" % query, source=target, date_filter=date_filter).strip()
                label = "%s-%s-%d" % (query, source, run)
                body.append("INSERT OVERWRITE DIRECTORY '%s'\nROW FORMAT DELIMITED FIELDS TERMINATED BY ','\n%s;"
                            % (cluster.uri("%s/%s/%s" % (out_dir, source, query)), sql))
                body.append("set agri.mark.%s;" % label)
                labels.append(label)
                keys[label] = (query, source, run)
    script = work / "hive_queries.hql"
    script.write_text("\n".join(body) + "\n", encoding="utf-8")
    return {keys[l]: s for l, s in run_timed(cluster, script, labels).items()}
