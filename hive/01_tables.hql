CREATE DATABASE IF NOT EXISTS agri;
USE agri;
set agri.mark.start;

DROP TABLE IF EXISTS raw_${n};
CREATE EXTERNAL TABLE raw_${n} (
  sensor_id STRING, farm_zone STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '${raw_dir}'
TBLPROPERTIES ('skip.header.line.count'='1');

DROP TABLE IF EXISTS text_${n};
CREATE EXTERNAL TABLE text_${n} (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
ROW FORMAT DELIMITED FIELDS TERMINATED BY '\t'
STORED AS TEXTFILE
LOCATION '${clean_dir}';
set agri.mark.external_tables;

DROP TABLE IF EXISTS orc_${n};
CREATE TABLE orc_${n} STORED AS ORC AS SELECT * FROM text_${n};
set agri.mark.build_orc;

DROP TABLE IF EXISTS part_${n};
CREATE TABLE part_${n} (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
PARTITIONED BY (ds STRING)
STORED AS ORC;
INSERT OVERWRITE TABLE part_${n} PARTITION (ds)
SELECT rowkey, farm_zone, sensor_id, ts, soil_moisture, soil_temp, air_temp,
       humidity, ph_level, rainfall_mm, substr(ts, 1, 10) AS ds
FROM orc_${n}
DISTRIBUTE BY ds;
set agri.mark.build_orc_partitioned;
