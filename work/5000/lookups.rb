t = java.lang.System.nanoTime
get 'agri_5000', 'Z04#S0048#8232710499'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z04#S0048#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z02#S0001#8232729399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z02#S0001#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z02#S0021#8232701499'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z02#S0021#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0025#8232710499'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0025#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z05#S0004#8232729399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z05#S0004#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z02#S0046#8232734799'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z02#S0046#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z05#S0019#8232774399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z05#S0019#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0020#8232716799'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0020#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0035#8232741999'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0035#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z05#S0044#8232713199'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z05#S0044#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0010#8232732999'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0010#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z05#S0049#8232738399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z05#S0049#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0000#8232760899'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0000#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z05#S0014#8232729399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z05#S0014#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z03#S0032#8232733899'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z03#S0032#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z02#S0031#8232715899'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z02#S0031#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z03#S0012#8232696999'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z03#S0012#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z04#S0018#8232729399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z04#S0018#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z04#S0048#8232747399'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z04#S0048#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
get 'agri_5000', 'Z01#S0025#8232697899'
puts "TIMING|point_get|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {ROWPREFIXFILTER => 'Z01#S0025#', LIMIT => 10}
puts "TIMING|latest_10_by_prefix|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {FILTER => "SingleColumnValueFilter('env','sensor_id',=,'binary:S0048',true,true)", LIMIT => 10}
puts "TIMING|full_scan_filter|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {FILTER => "SingleColumnValueFilter('env','sensor_id',=,'binary:S0001',true,true)", LIMIT => 10}
puts "TIMING|full_scan_filter|#{(java.lang.System.nanoTime - t) / 1e9}"
t = java.lang.System.nanoTime
scan 'agri_5000', {FILTER => "SingleColumnValueFilter('env','sensor_id',=,'binary:S0021',true,true)", LIMIT => 10}
puts "TIMING|full_scan_filter|#{(java.lang.System.nanoTime - t) / 1e9}"
exit
