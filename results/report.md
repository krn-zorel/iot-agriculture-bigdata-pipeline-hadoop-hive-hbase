# Pipeline results (Dark Mode Summary)

Machine: Windows-11-10.0.26300-SP0, 16 CPUs. Sizes: 5k, 10k, 100k, 500k.

## What the farm gains

| Zone | Avg moisture % | Dry readings % | Avg rain mm | Action |
|---|---|---|---|---|
| Z01 | 34.13 | 0.0 | 0.1225 | NO ACTION |
| Z02 | 34.21 | 0.0 | 0.1247 | NO ACTION |
| Z03 | 15.86 | 94.72 | 0.0 | IRRIGATE NOW |
| Z04 | 34.11 | 0.0 | 0.1228 | NO ACTION |
| Z05 | 33.87 | 0.0 | 0.1236 | NO ACTION |

![zones](charts/07_zone_moisture.png)

Note: Wall-clock runs can take tens of minutes (e.g., ~34 min on 5k) because each CLI invocation spawns a JVM and runs single-node MapReduce jobs; `report.md` summarizes per-stage medians.

## Dataset impact comparison

| Dataset | Data growth | Sequential time (s) | Benchmark sum (s) | Combined size (MB) | Size impact |
|---|---|---|---|---|---|
| 5k | 1.0x | 373.57 (1.00x) | 1387.16 (1.00x, +0.0%) | 3.50 | 1.00x (+0.0%) |
| 10k | 2.0x | 382.42 (1.02x) | 1365.34 (0.98x, -1.6%) | 6.94 | 1.98x (+98.3%) |
| 100k | 20.0x | 386.22 (1.03x) | 1394.33 (1.01x, +0.5%) | 68.69 | 19.63x (+1862.6%) |
| 500k | 100.0x | 426.42 (1.14x) | 1412.02 (1.02x, +1.8%) | 346.57 | 99.02x (+9802.0%) |

## Correctness checks

| Rows | Passed | Failed checks |
|---|---|---|
| 5k | 18/18 | - |
| 10k | 18/18 | - |
| 100k | 18/18 | - |
| 500k | 18/18 | - |

## Performance

### HDFS ingestion (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| hdfs_put | 3.68 | 3.62 | 3.65 | 3.96 |

Throughput (records/second)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| hdfs_put | 1357 | 2766 | 27424 | 126298 |

### MapReduce cleaning (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| mapreduce_clean | 39.36 | 42.79 | 40.72 | 53.69 |

Throughput (records/second)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| mapreduce_clean | 122 | 225 | 2358 | 8941 |

### HBase loading (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| importtsv_put | 69.23 | 70.70 | 72.19 | 81.46 |
| bulk_hfile | 111.52 | 111.38 | 114.55 | 121.51 |
| shell_row_by_row | 10.68 | 11.62 | 10.76 | 10.85 |

Throughput (records/second)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| importtsv_put | 69 | 136 | 1330 | 5894 |
| bulk_hfile | 43 | 86 | 838 | 3951 |
| shell_row_by_row | 47 | 43 | 46 | 46 |

### Daily averages (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| mapreduce | 46.46 | 47.52 | 47.50 | 49.35 |
| plain_python | 0.01 | 0.02 | 0.14 | 0.80 |

Throughput (records/second)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| mapreduce | 103 | 202 | 2021 | 9728 |
| plain_python | 648678 | 607332 | 663809 | 603006 |

### Hive table builds (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| external_tables | 2.23 | 0.78 | 0.53 | 1.00 |
| build_orc | 39.13 | 41.01 | 39.93 | 42.98 |
| build_orc_partitioned | 51.24 | 52.93 | 56.08 | 59.84 |

Throughput (records/second)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| external_tables | 2156 | 12322 | 179802 | 481253 |
| build_orc | 123 | 234 | 2405 | 11169 |
| build_orc_partitioned | 94 | 182 | 1712 | 8022 |

### HBase lookups (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| point_get | 0.0045 | 0.0043 | 0.0045 | 0.0042 |
| latest_10_by_prefix | 0.0171 | 0.0155 | 0.0170 | 0.0175 |
| full_scan_filter | 0.0166 | 0.0446 | 0.2853 | 1.7454 |

### Hive queries (seconds)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| q1_alerts:text | 51.75 | 51.78 | 59.66 | 52.82 |
| q2_daily_zone:text | 54.97 | 52.11 | 59.20 | 51.64 |
| q3_volatile:text | 113.68 | 102.33 | 113.36 | 103.44 |
| q4_irrigation:text | 57.95 | 51.98 | 52.66 | 51.61 |
| q5_last_day:text | 59.97 | 53.00 | 53.05 | 53.64 |
| q6_faulty:text | 57.93 | 51.59 | 51.46 | 52.51 |
| q1_alerts:orc | 54.09 | 52.40 | 52.35 | 52.58 |
| q2_daily_zone:orc | 51.44 | 51.58 | 50.81 | 50.24 |
| q3_volatile:orc | 100.81 | 101.72 | 101.50 | 101.72 |
| q4_irrigation:orc | 51.83 | 51.54 | 52.34 | 51.44 |
| q5_last_day:orc | 52.46 | 52.51 | 51.47 | 52.44 |
| q1_alerts:part | 51.65 | 53.67 | 53.77 | 52.71 |
| q2_daily_zone:part | 51.57 | 50.98 | 51.53 | 52.58 |
| q3_volatile:part | 101.69 | 102.66 | 101.90 | 101.05 |
| q4_irrigation:part | 51.24 | 50.97 | 52.03 | 53.60 |
| q5_last_day:part | 50.56 | 52.11 | 51.02 | 51.59 |

### Storage (bytes, one replica)
| Variant | 5k | 10k | 100k | 500k |
|---|---|---|---|---|
| csv_raw | 315469 | 630859 | 6307771 | 31539015 |
| tsv_clean | 403864 | 807054 | 8065054 | 40325802 |
| orc | 77674 | 151405 | 1472348 | 7457294 |
| orc_partitioned | 80247 | 157819 | 1503345 | 7471960 |
| hbase | 2622413 | 5190723 | 51344323 | 259772902 |

## Combined totals

| Metric | Combined total |
|---|---|
| Sequential time (excl. queries, seconds) | 1568.63 |
| Benchmark sum (all variants, seconds) | 5558.85 |
| Combined size (MB) | 425.70 |

## Charts
![01_ingest_process.png](charts/01_ingest_process.png)

![02_hbase_load.png](charts/02_hbase_load.png)

![03_aggregation.png](charts/03_aggregation.png)

![04_hive_queries.png](charts/04_hive_queries.png)

![05_storage.png](charts/05_storage.png)

![06_hbase_lookups.png](charts/06_hbase_lookups.png)
