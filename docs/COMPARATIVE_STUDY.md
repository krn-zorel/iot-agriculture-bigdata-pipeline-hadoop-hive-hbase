# Comparative study and industry use cases

Measured numbers come from your own run and appear in `results/report.md`. This document
explains what is compared, what to look for, and how companies have used these tools.

## 1. What the pipeline measures

| Comparison | Alternatives | Question | What theory suggests (verify with your numbers) |
|---|---|---|---|
| Scale | 10k, 100k, 1M | Does time grow as fast as data? | Not at small sizes, because start-up cost is fixed |
| Processing | MapReduce, plain Python | When is a distributed tool worth it? | Python wins easily at this size |
| HBase loading | row-by-row, ImportTsv Puts, HFile bulk load | Cost of the write path | Row-by-row is slowest per record; bulk load skips the write-ahead log and memstore |
| Lookup | get, prefix scan, filtered full scan | Value of row key design | Key-based access stays flat; full scan can grow with data |
| Hive format | text, ORC | Value of a columnar format | ORC is smaller and reads only needed columns |
| Partitioning | ORC, ORC by day (query q5) | Value of skipping data | Helps date filters; many tiny partitions can hurt |
| Serving layer | Hive on HBase vs Hive on files | Cost of scanning HBase for analytics | Usually slower than ORC; only if the handler works |

If a result disagrees with the last column, report it and explain it. With small files and
one machine that is common and is itself a finding.

## 2. Roles of the three tools

| | HDFS + MapReduce | HBase | Hive |
|---|---|---|---|
| Good at | Storing and batch-processing large files | Reading and writing single rows by key | SQL over large tables |
| Poor at | Low-latency access, many small files | Joins and ad-hoc aggregation | Quick single-record lookups |
| On the farm | Keep all raw history, clean it | "Latest readings of sensor S0042" | "Which zone needs water?" |

## 3. Industry use cases

**Facebook: Hive for the data warehouse.** Facebook built Hive because its relational
warehouse could not keep up and writing MapReduce by hand was hard. In 2009 it reported over
2 PB of uncompressed data and 15 TB loaded daily.
[Source](https://engineering.fb.com/2009/06/10/web/hive-a-petabyte-scale-data-warehouse-using-hadoop/)
*Same idea here: SQL on files in HDFS instead of hand-written MapReduce.*

**Facebook: HBase for Messages, then away from it.** In 2010 it chose HBase for scalability
and a simpler consistency model than Cassandra.
[Source](https://engineering.fb.com/2010/11/15/production-engineering/the-underlying-technology-of-messages/)
In 2018 it described moving Messenger to MyRocks, reporting about 90% less storage and much
lower read latency, helped by flash hardware, a new schema and fewer replicas.
[Source](https://engineering.fb.com/2018/06/26/core-infra/migrating-messenger-storage-to-optimize-performance/)

**Pinterest: HBase at large scale, then deprecated.** Its HBase estate peaked at about 50
clusters, 9,000 servers and 6 PB. It decided at the end of 2021 to retire it, citing
maintenance cost, missing features such as distributed transactions, system complexity and
infrastructure cost.
[Source](https://medium.com/pinterest-engineering/hbase-deprecation-at-pinterest-8a99e6c8e6b7)

**Lesson.** These tools solve real problems of scale, and operating them has real costs.
A good design picks them for the access pattern, not because the data is called "big".
The examples are web companies; the link to agriculture is the shared pattern of many small,
time-stamped writes, key lookups and periodic analytics.

## 4. Business value in this project
- **Irrigate where needed:** zone-level moisture decides which field gets water.
- **Catch stress early:** combined heat and drought alerts per sensor.
- **Maintain less blindly:** broken probes are listed by ID and zone.

To claim water or money saved you would need field data: irrigation volume per zone, a
baseline schedule and water price. This project does not have them, so it claims none.

## 5. Limitations
Single machine, simulated data with deliberately clear faults, batch processing only
(no streaming), and replication factor as configured on your machine.
