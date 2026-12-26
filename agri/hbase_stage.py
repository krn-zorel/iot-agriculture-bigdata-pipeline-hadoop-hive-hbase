"""Creates, loads and queries the HBase table using only tools shipped with HBase."""
import random
import re

from .cluster import CommandError
from pathlib import Path
from xml.sax.saxutils import escape

COLUMNS = ["HBASE_ROW_KEY", "env:farm_zone", "env:sensor_id", "env:ts",
           "soil:soil_moisture", "soil:soil_temp", "env:air_temp", "env:humidity",
           "soil:ph_level", "env:rainfall_mm"]
IMPORT = "org.apache.hadoop.hbase.mapreduce.ImportTsv"
COMPLETE = "org.apache.hadoop.hbase.mapreduce.LoadIncrementalHFiles"
COUNTER = "org.apache.hadoop.hbase.mapreduce.RowCounter"
SPLITS = "['Z02', 'Z03', 'Z04', 'Z05']"   # one region per farm zone


def create_statement(table):
    return "create '%s', 'env', 'soil', SPLITS => %s\n" % (table, SPLITS)


def shell(cluster, work, name, body):
    script = work / name
    script.write_text(body + "exit\n", encoding="ascii")
    return cluster.hbase_shell(script)


def drop_tables(cluster, work, tables):
    """Drop tables if present. Errors for tables that do not exist are ignored."""
    for table in tables:
        for command in ("disable", "drop"):
            script = work / "drop.rb"
            script.write_text("%s '%s'\nexit\n" % (command, table), encoding="ascii")
            cluster.hbase_shell(script, check=False)


def create_table(cluster, work, table):
    drop_tables(cluster, work, [table])
    shell(cluster, work, "create.rb", create_statement(table))


def write_conf(path, properties):
    """Job settings go in an XML file so Windows never has to parse -Dkey=value."""
    rows = "".join("<property><name>%s</name><value>%s</value></property>\n"
                   % (escape(k), escape(v)) for k, v in properties.items())
    path.write_text('<?xml version="1.0"?>\n<configuration>\n%s</configuration>\n' % rows,
                    encoding="utf-8")


def import_tsv(cluster, work, table, source, hfile_dir=None):
    """Load the cleaned TSV. With hfile_dir it writes HFiles instead of using Puts."""
    props = {"fs.defaultFS": cluster.fs, "importtsv.columns": ",".join(COLUMNS)}
    if hfile_dir:
        cluster.dfs("-rm", "-r", "-f", cluster.uri(hfile_dir))
        props["importtsv.bulk.output"] = cluster.uri(hfile_dir)
    conf = work / ("import_bulk.xml" if hfile_dir else "import_put.xml")
    write_conf(conf, props)
    libjars = ",".join(cluster.hbase_extra_jars())
    seconds = cluster.run("hbase", [IMPORT, "-conf", conf.as_posix(), "-libjars", libjars,
                                    table, cluster.uri(source)])[2]
    if hfile_dir:
        seconds += cluster.run("hbase", [COMPLETE, "-conf", conf.as_posix(),
                                         cluster.uri(hfile_dir), table])[2]
    return seconds


def row_count(cluster, table):
    out = cluster.run("hbase", [COUNTER, "-libjars", ",".join(cluster.hbase_extra_jars()), table])[1]
    found = re.findall(r"ROWS=(\d+)", out)
    if not found:
        raise CommandError("RowCounter finished but printed no ROWS= line for table %s. See %s"
                           % (table, cluster.log_file))
    return int(found[-1])


def sample_records(clean_file, limit, seed):
    """Reservoir sample of cleaned records."""
    rng, sample = random.Random(seed), []
    with open(clean_file, encoding="ascii") as handle:
        for i, line in enumerate(handle):
            record = line.rstrip("\r\n").split("\t")
            if i < limit:
                sample.append(record)
            else:
                j = rng.randint(0, i)
                if j < limit:
                    sample[j] = record
    return sample


def shell_put(cluster, work, table, records):
    """Time row-at-a-time writes inside one shell session."""
    create_table(cluster, work, table)
    body = ["t = java.lang.System.nanoTime"]
    for r in records:
        for column, value in zip(COLUMNS[1:], r[1:]):
            body.append("put '%s', '%s', '%s', '%s'" % (table, r[0], column, value))
    body.append('puts "TIMING|shell_put|#{(java.lang.System.nanoTime - t) / 1e9}"')
    out = shell(cluster, work, "shell_put.rb", "\n".join(body) + "\n")[1]
    drop_tables(cluster, work, [table])
    return timings(out)["shell_put"][0]


def timings(output):
    result = {}
    for name, value in re.findall(r"^TIMING\|(\w+)\|([\d.Ee+-]+)\s*$", output, re.M):
        result.setdefault(name, []).append(float(value))
    return result


def lookups(cluster, work, table, records, out_file):
    """Time three access patterns. Returns {pattern: [seconds, ...]}."""
    body = []

    def timed(name, command):
        body.append("t = java.lang.System.nanoTime")
        body.append(command)
        body.append('puts "TIMING|%s|#{(java.lang.System.nanoTime - t) / 1e9}"' % name)

    for r in records:
        rowkey, sensor = r[0], r[2]
        prefix = rowkey.rsplit("#", 1)[0] + "#"
        timed("point_get", "get '%s', '%s'" % (table, rowkey))
        timed("latest_10_by_prefix",
              "scan '%s', {ROWPREFIXFILTER => '%s', LIMIT => 10}" % (table, prefix))
    # The same question without using the row key forces a full table scan.
    for r in records[:3]:
        timed("full_scan_filter",
              "scan '%s', {FILTER => \"SingleColumnValueFilter('env','sensor_id',=,'binary:%s',true,true)\", LIMIT => 10}"
              % (table, r[2]))
    out = shell(cluster, work, "lookups.rb", "\n".join(body) + "\n")[1]
    Path(out_file).write_text(out, encoding="utf-8")
    return timings(out)
