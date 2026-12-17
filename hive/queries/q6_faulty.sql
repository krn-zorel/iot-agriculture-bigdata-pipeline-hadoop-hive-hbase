SELECT sensor_id, farm_zone, COUNT(*) AS bad_readings
FROM ${source}
WHERE soil_moisture < 0 OR soil_moisture > 100
GROUP BY sensor_id, farm_zone
