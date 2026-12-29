set hive.exec.dynamic.partition=true;
set hive.exec.dynamic.partition.mode=nonstrict;
set hive.compute.query.using.stats=false;
set hive.fetch.task.conversion=none;
set hive.auto.convert.join=false;
CREATE DATABASE IF NOT EXISTS agri;
USE agri;
set agri.mark.start;

DROP TABLE IF EXISTS raw_10000;
CREATE EXTERNAL TABLE raw_10000 (
  sensor_id STRING, farm_zone STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 'hdfs://localhost:9820/agri/10000/raw'
TBLPROPERTIES ('skip.header.line.count'='1');

DROP TABLE IF EXISTS text_10000;
CREATE EXTERNAL TABLE text_10000 (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION 'hdfs://localhost:9820/agri/10000/clean';
set agri.mark.external_tables;

DROP TABLE IF EXISTS orc_10000;
CREATE TABLE orc_10000 STORED AS ORC AS SELECT * FROM text_10000;
set agri.mark.build_orc;

DROP TABLE IF EXISTS part_10000;
CREATE TABLE part_10000 (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
PARTITIONED BY (ds STRING)
STORED AS ORC;
INSERT OVERWRITE TABLE part_10000 PARTITION (ds)
SELECT rowkey, farm_zone, sensor_id, ts, soil_moisture, soil_temp, air_temp,
       humidity, ph_level, rainfall_mm, substr(ts, 1, 10) AS ds
FROM text_10000;
set agri.mark.build_orc_partitioned;
