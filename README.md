# AgriTech IoT Big Data Pipeline with Comparative Performance Study

Simulated farm sensors -> HDFS -> MapReduce cleaning -> HBase and Hive -> analytics,
benchmarks, irrigation decisions and charts. Runs offline from one command.

Target: Windows, Hadoop 3.2.4, HBase 1.4.9, Hive 3.1.3.

## What has and has not been tested
- Tested: the Python code, both MapReduce scripts, and the Hive SQL (run on Spark's HiveQL
  engine), end to end up to 100,000 rows, with stand-ins for `hdfs`, `hadoop` and `hbase`.
- A first run on a real Windows install confirmed steps 1 to 4 and the Hive queries. It also exposed
  two problems, now fixed but **not yet re-run on a real install**: HBase MapReduce jobs lacked
  commons-lang, and hive/hbase can exit with code 0 after failing (the script now reads the output).

## 1. Pipeline

| Step | Tool | What happens |
|---|---|---|
| 1 Generate | Python | Readings with planted problems, plus an answer key |
| 2 Ingest | HDFS | `hdfs dfs -put` |
| 3 Clean | Hadoop Streaming | Drops broken readings, builds the row key |
| 4 Aggregate | MapReduce, Python | Same daily averages two ways |
| 5 Load | HBase | `ImportTsv` (Puts), HFile bulk load, row-by-row shell puts |
| 6 Lookup | HBase shell | Get by key, prefix scan, full scan |
| 7 Model | Hive | Text, ORC, partitioned ORC, and HBase-backed tables |
| 8 Analyse | Hive | Six queries on each table type, checked against each other |

Row key: `zone#sensor#(9999999999 - epoch seconds)`, so a sensor's newest reading comes first.
Column families: `env` (zone, sensor, time, air, humidity, rain) and `soil` (moisture,
temperature, pH). The table is pre-split into one region per zone.

## 2. Requirements
- Your existing Hadoop, HBase and Hive
- Python 3.8+ and `pip install -r requirements.txt` (matplotlib; needs internet once)
- Unzip to a folder **without spaces**, for example `C:\agri`
- Python itself must be at a path without spaces (not `C:\Program Files\...`), or set
  `task_python` in `config.ini` to one that is

## 3. Start the services
In an Administrator Command Prompt:

    start-dfs.cmd
    start-yarn.cmd
    start-hbase.cmd
    jps

`jps` should list NameNode, DataNode, ResourceManager, NodeManager and HMaster.
Start Hive the way you normally do (only HiveServer2 mode needs a running server).

## 4. Configure `config.ini`
1. `[commands]`: if `where hdfs`, `where hadoop`, `where hbase` or `where hive` finds nothing,
   put the full path, e.g. `hbase = C:/hbase-1.4.9/bin/hbase.cmd`.
2. `hive_workdir`: **set this if you use the default Derby metastore.** Use the folder you
   normally start Hive from (the one containing `metastore_db`).
3. If you use Beeline: `hive_mode = beeline`, and check `beeline_url` and `beeline_user`.
4. `hbase_hdfs_dir`: the path part of `hbase.rootdir` in `hbase-site.xml`. If HBase stores
   data on the local disk, leave it; HBase table size is then reported as unmeasured.

Then check everything answers:

    python run_pipeline.py check

Every line must say OK.

## 5. Run
Smoke test first:

    python run_pipeline.py run --rows 5000
    python visualize.py

Full study (expect it to take a long time; close other programs):

    python run_pipeline.py run --rows 10000 100000 1000000 --repeats 3
    python visualize.py

`run_pipeline.bat run --rows 5000` does the same as the Python command.

| Option | Meaning |
|---|---|
| `--rows N [N ...]` | Dataset sizes, minimum 1000 |
| `--repeats N` | Repeat queries and aggregations; the report uses the median |
| `--skip bulk` | Skip the HFile bulk load if it fails on your machine |
| `--skip hive-hbase` | Do not try the Hive-on-HBase table |

Remove data and tables: `python run_pipeline.py clean --rows 5000 10000`

## 6. Outputs (`results/`)

| File | Contents |
|---|---|
| `report.md` | Business actions, checks, all timing and storage tables |
| `charts/` | PNG charts |
| `metrics.csv` | Every measurement from every run (appended) |
| `<rows>/q*.csv` | Query answers; suffix `_orc`, `_part`, `_hbase` per table type |
| `<rows>/mr_daily.csv` | MapReduce output |
| `<rows>/hbase_lookups.txt` | Raw HBase shell output |
| `<rows>/checks.json` | Pass/fail results |
| `<rows>/answer_key.json` | Problems planted in the data |
| `<rows>/commands.log` | Every command run and its full output |

## 7. Testing

    python -m unittest discover tests

The pipeline also checks itself: cleaned and loaded row counts, MapReduce vs Python vs Hive
answers, every table type vs the text table, and whether the planted dry zone and faulty
sensors were found. Exit code: 0 all passed, 2 a check failed, 1 stopped.

## 8. Three-minute demo
Do the full study beforehand. Then:
1. `jps` to show the services (15 s).
2. Run `python run_pipeline.py run --rows 5000 --results demo_results`. If it takes longer
   than your slot on your laptop (time it beforehand), show a finished `commands.log`.
3. While it runs, explain the pipeline table and the row key.
4. Open `results/report.md`: which zone to irrigate, which sensors to replace, then the
   format and lookup charts.

`--results demo_results` keeps the demo from mixing with your study.
To view it: `python visualize.py --results demo_results`

## 9. Troubleshooting
Always read the end of `results/<rows>/commands.log` first.

| Symptom | Fix |
|---|---|
| `Hive cannot read HBase ... skipping`, log shows `NoSuchColumnFamilyException: Column family table does not exist in region hbase:meta` | Confirmed incompatibility: Hive 3.1.3's HBase client is for HBase 2.x and cannot talk to HBase 1.4.9. The rest still runs. Say so in your report. Fixing it needs HBase 2.x (2.5.x supports Hadoop 3.2.3+) |
| `ClassNotFoundException: org.apache.commons.lang.ArrayUtils` in HBase jobs | Hadoop 3 does not ship commons-lang 2. The pipeline passes it from `HBASE_HOME/lib`; if not found, set `hbase_extra_jars` in `config.ini`. A different missing class can be added to the same list |
| Hive: metastore or `SessionHiveMetaStoreClient` error | Set `hive_workdir` |
| Streaming: `Cannot run program` | Set `task_python` to a full path without spaces |
| MapReduce stuck at `ACCEPTED` | Not enough YARN memory, or NodeManager is not running |
| `NoClassDefFoundError` during ImportTsv | HBase MapReduce classpath: add the output of `hbase mapredcp` to `HADOOP_CLASSPATH` |
| Bulk load fails on permissions | `--skip bulk` |
| `timing marks were not seen` | The Hive script did not finish; see the log. With Beeline, check HiveServer2 is up |
| `Name node is in safe mode` | Wait, or `hdfs dfsadmin -safemode leave` |

## 10. Reading the numbers honestly
- One laptop is not a cluster: these results compare methods, not distributed scaling.
- HDFS, MapReduce and HBase times include JVM start-up, which dominates small datasets.
- Lookup times are measured inside one HBase shell; the first call is slower (cold cache).
- The row-by-row method loads only `shell_put_rows` rows, so compare its rate, not its time.
- The data is simulated. The irrigation thresholds are illustrative, not agronomic advice.

## Project layout
    run_pipeline.py      command line entry point
    visualize.py         report and charts
    config.ini           machine settings
    agri/                generator, command wrappers, HBase and Hive stages
    mapreduce/           Hadoop Streaming scripts
    hive/                table definitions and queries
    docs/                comparative study and industry use cases
    tests/               tests that need no cluster
