set hive.exec.dynamic.partition=true;
set hive.exec.dynamic.partition.mode=nonstrict;
set hive.compute.query.using.stats=false;
set hive.fetch.task.conversion=none;
set hive.auto.convert.join=false;

USE agri;
set agri.mark.start;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q1_alerts'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, sensor_id, COUNT(*) AS alert_readings,
       ROUND(MIN(soil_moisture), 2) AS min_moisture,
       ROUND(MAX(air_temp), 2) AS max_air_temp
FROM text_500000
WHERE soil_moisture < 20 AND air_temp > 32
GROUP BY farm_zone, sensor_id;
set agri.mark.q1_alerts-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q2_daily_zone'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, substr(ts, 1, 10) AS reading_day, COUNT(*) AS readings,
       ROUND(AVG(soil_moisture), 3) AS avg_moisture,
       ROUND(AVG(air_temp), 3) AS avg_air_temp
FROM text_500000
GROUP BY farm_zone, substr(ts, 1, 10);
set agri.mark.q2_daily_zone-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q3_volatile'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT sensor_id, farm_zone, ROUND(stddev_pop(soil_moisture), 3) AS moisture_stddev
FROM text_500000
GROUP BY sensor_id, farm_zone
ORDER BY moisture_stddev DESC, sensor_id
LIMIT 10;
set agri.mark.q3_volatile-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q4_irrigation'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone,
       ROUND(AVG(soil_moisture), 2) AS avg_moisture,
       ROUND(100 * AVG(CASE WHEN soil_moisture < 20 THEN 1 ELSE 0 END), 2) AS pct_dry_readings,
       ROUND(AVG(rainfall_mm), 4) AS avg_rain_mm,
       CASE WHEN AVG(soil_moisture) < 20 THEN 'IRRIGATE NOW'
            WHEN AVG(soil_moisture) < 28 THEN 'MONITOR'
            ELSE 'NO ACTION' END AS irrigation_action
FROM text_500000
GROUP BY farm_zone;
set agri.mark.q4_irrigation-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q5_last_day'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, COUNT(*) AS readings, ROUND(AVG(soil_moisture), 3) AS avg_moisture
FROM text_500000
WHERE substr(ts, 1, 10) = '2026-01-11'
GROUP BY farm_zone;
set agri.mark.q5_last_day-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/text/q6_faulty'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT sensor_id, farm_zone, COUNT(*) AS bad_readings
FROM raw_500000
WHERE soil_moisture < 0 OR soil_moisture > 100
GROUP BY sensor_id, farm_zone;
set agri.mark.q6_faulty-text-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/orc/q1_alerts'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, sensor_id, COUNT(*) AS alert_readings,
       ROUND(MIN(soil_moisture), 2) AS min_moisture,
       ROUND(MAX(air_temp), 2) AS max_air_temp
FROM orc_500000
WHERE soil_moisture < 20 AND air_temp > 32
GROUP BY farm_zone, sensor_id;
set agri.mark.q1_alerts-orc-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/orc/q2_daily_zone'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, substr(ts, 1, 10) AS reading_day, COUNT(*) AS readings,
       ROUND(AVG(soil_moisture), 3) AS avg_moisture,
       ROUND(AVG(air_temp), 3) AS avg_air_temp
FROM orc_500000
GROUP BY farm_zone, substr(ts, 1, 10);
set agri.mark.q2_daily_zone-orc-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/orc/q3_volatile'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT sensor_id, farm_zone, ROUND(stddev_pop(soil_moisture), 3) AS moisture_stddev
FROM orc_500000
GROUP BY sensor_id, farm_zone
ORDER BY moisture_stddev DESC, sensor_id
LIMIT 10;
set agri.mark.q3_volatile-orc-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/orc/q4_irrigation'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone,
       ROUND(AVG(soil_moisture), 2) AS avg_moisture,
       ROUND(100 * AVG(CASE WHEN soil_moisture < 20 THEN 1 ELSE 0 END), 2) AS pct_dry_readings,
       ROUND(AVG(rainfall_mm), 4) AS avg_rain_mm,
       CASE WHEN AVG(soil_moisture) < 20 THEN 'IRRIGATE NOW'
            WHEN AVG(soil_moisture) < 28 THEN 'MONITOR'
            ELSE 'NO ACTION' END AS irrigation_action
FROM orc_500000
GROUP BY farm_zone;
set agri.mark.q4_irrigation-orc-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/orc/q5_last_day'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, COUNT(*) AS readings, ROUND(AVG(soil_moisture), 3) AS avg_moisture
FROM orc_500000
WHERE substr(ts, 1, 10) = '2026-01-11'
GROUP BY farm_zone;
set agri.mark.q5_last_day-orc-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/part/q1_alerts'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, sensor_id, COUNT(*) AS alert_readings,
       ROUND(MIN(soil_moisture), 2) AS min_moisture,
       ROUND(MAX(air_temp), 2) AS max_air_temp
FROM part_500000
WHERE soil_moisture < 20 AND air_temp > 32
GROUP BY farm_zone, sensor_id;
set agri.mark.q1_alerts-part-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/part/q2_daily_zone'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, substr(ts, 1, 10) AS reading_day, COUNT(*) AS readings,
       ROUND(AVG(soil_moisture), 3) AS avg_moisture,
       ROUND(AVG(air_temp), 3) AS avg_air_temp
FROM part_500000
GROUP BY farm_zone, substr(ts, 1, 10);
set agri.mark.q2_daily_zone-part-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/part/q3_volatile'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT sensor_id, farm_zone, ROUND(stddev_pop(soil_moisture), 3) AS moisture_stddev
FROM part_500000
GROUP BY sensor_id, farm_zone
ORDER BY moisture_stddev DESC, sensor_id
LIMIT 10;
set agri.mark.q3_volatile-part-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/part/q4_irrigation'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone,
       ROUND(AVG(soil_moisture), 2) AS avg_moisture,
       ROUND(100 * AVG(CASE WHEN soil_moisture < 20 THEN 1 ELSE 0 END), 2) AS pct_dry_readings,
       ROUND(AVG(rainfall_mm), 4) AS avg_rain_mm,
       CASE WHEN AVG(soil_moisture) < 20 THEN 'IRRIGATE NOW'
            WHEN AVG(soil_moisture) < 28 THEN 'MONITOR'
            ELSE 'NO ACTION' END AS irrigation_action
FROM part_500000
GROUP BY farm_zone;
set agri.mark.q4_irrigation-part-1;
INSERT OVERWRITE DIRECTORY 'hdfs://localhost:9820/agri/500000/query_output/part/q5_last_day'
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
SELECT farm_zone, COUNT(*) AS readings, ROUND(AVG(soil_moisture), 3) AS avg_moisture
FROM part_500000
WHERE ds = '2026-01-11'
GROUP BY farm_zone;
set agri.mark.q5_last_day-part-1;
