SELECT farm_zone, sensor_id, COUNT(*) AS alert_readings,
       ROUND(MIN(soil_moisture), 2) AS min_moisture,
       ROUND(MAX(air_temp), 2) AS max_air_temp
FROM ${source}
WHERE soil_moisture < 20 AND air_temp > 32
GROUP BY farm_zone, sensor_id
