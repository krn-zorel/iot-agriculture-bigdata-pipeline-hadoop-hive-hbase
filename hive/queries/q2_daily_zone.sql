SELECT farm_zone, substr(ts, 1, 10) AS reading_day, COUNT(*) AS readings,
       ROUND(AVG(soil_moisture), 3) AS avg_moisture,
       ROUND(AVG(air_temp), 3) AS avg_air_temp
FROM ${source}
GROUP BY farm_zone, substr(ts, 1, 10)
