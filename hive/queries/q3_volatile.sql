SELECT sensor_id, farm_zone, ROUND(stddev_pop(soil_moisture), 3) AS moisture_stddev
FROM ${source}
GROUP BY sensor_id, farm_zone
ORDER BY moisture_stddev DESC, sensor_id
LIMIT 10
