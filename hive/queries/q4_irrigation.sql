SELECT farm_zone,
       ROUND(AVG(soil_moisture), 2) AS avg_moisture,
       ROUND(100 * AVG(CASE WHEN soil_moisture < 20 THEN 1 ELSE 0 END), 2) AS pct_dry_readings,
       ROUND(AVG(rainfall_mm), 4) AS avg_rain_mm,
       CASE WHEN AVG(soil_moisture) < 20 THEN 'IRRIGATE NOW'
            WHEN AVG(soil_moisture) < 28 THEN 'MONITOR'
            ELSE 'NO ACTION' END AS irrigation_action
FROM ${source}
GROUP BY farm_zone
