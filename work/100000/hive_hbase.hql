-- Hive table that reads straight from HBase. Needs a compatible hive-hbase-handler.
CREATE DATABASE IF NOT EXISTS agri;
USE agri;
DROP TABLE IF EXISTS hbase_100000;
CREATE EXTERNAL TABLE hbase_100000 (
  rowkey STRING, farm_zone STRING, sensor_id STRING, ts STRING,
  soil_moisture DOUBLE, soil_temp DOUBLE, air_temp DOUBLE,
  humidity DOUBLE, ph_level DOUBLE, rainfall_mm DOUBLE)
STORED BY 'org.apache.hadoop.hive.hbase.HBaseStorageHandler'
WITH SERDEPROPERTIES ('hbase.columns.mapping' =
  ':key,env:farm_zone,env:sensor_id,env:ts,soil:soil_moisture,soil:soil_temp,env:air_temp,env:humidity,soil:ph_level,env:rainfall_mm')
TBLPROPERTIES ('hbase.table.name' = 'agri_100000');
SELECT * FROM hbase_100000 LIMIT 1;
