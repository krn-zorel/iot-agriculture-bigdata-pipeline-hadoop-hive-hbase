set hive.exec.dynamic.partition=true;
set hive.exec.dynamic.partition.mode=nonstrict;
set hive.compute.query.using.stats=false;
set hive.fetch.task.conversion=none;
set hive.auto.convert.join=false;
set mapreduce.map.memory.mb=3072;
set mapreduce.map.java.opts=-Xmx2456m;
set mapreduce.reduce.memory.mb=3072;
set mapreduce.reduce.java.opts=-Xmx2456m;
set hive.exec.max.dynamic.partitions=2000;
set hive.exec.max.dynamic.partitions.pernode=1000;
set hive.exec.max.created.files=100000;
CREATE DATABASE IF NOT EXISTS agri;
USE agri;
set agri.mark.start;

DROP TABLE IF EXISTS raw_500000;
CREATE EXTERNAL TABLE raw_500000 (
  sensor_id STRING, farm_zone STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://localhost:9820/agri/500000/raw'
TBLPROPERTIES ('skip.header.line.count'='1');

DROP TABLE IF EXISTS text_500000;
CREATE EXTERNAL TABLE text_500000 (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION 'hdfs://localhost:9820/agri/500000/clean';
set agri.mark.external_tables;

DROP TABLE IF EXISTS orc_500000;
CREATE TABLE orc_500000 STORED AS ORC AS SELECT * FROM text_500000;
set agri.mark.build_orc;

DROP TABLE IF EXISTS part_500000;
CREATE TABLE part_500000 (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
PARTITIONED BY (ds STRING)
STORED AS ORC;
INSERT OVERWRITE TABLE part_500000 PARTITION (ds)
SELECT rowkey, farm_zone, sensor_id, ts, soil_moisture, soil_temp, air_temp,
       humidity, ph_level, rainfall_mm, substr(ts, 1, 10) AS ds
FROM orc_500000
DISTRIBUTE BY ds;
set agri.mark.build_orc_partitioned;
