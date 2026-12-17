SELECT farm_zone, COUNT(*) AS readings, ROUND(AVG(soil_moisture), 3) AS avg_moisture
FROM ${source}
WHERE ${date_filter}
GROUP BY farm_zone
