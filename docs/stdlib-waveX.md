# موجة X — مكتبة قياسية: اثنا عشر مجالاً جديداً

اثنتا عشرة وحدة جديدة مكتوبة بسهل نفسها في `stdlib/`، بتفتح مجالات
مكنتش موجودة في المكتبة قبل كده. كل وحدة 42 دالة عربية حقيقية
وبديل إنجليزي لكل دالة بنفس النتيجة (504 دوال عربية + 504
بدائل إنجليزية + 48 مساعدة داخلية = 1056 تعريف دالة). كل دالة
عربية وإنجليزية متمرنة فعلياً في درايفرات
`tests/test_waveX_stdlib.py` بنواتج محسوبة مستقلاً ببايثون،
والوحدات الاثنتا عشرة كلها بتتولد Java وبيترجموا فعلياً بـ javac مع
الـ runtime ضد android.jar في نفس الاختبار — نفس الدلالات في
APK. الاستيراد بالمسار زي باقي وحدات `stdlib/`.

فحص الاختبار بيأكد مفيش أي تصادم أسماء بين وحدات المكتبة
كلها، وإن المكتبة عدت 130 وحدة و9441 تعريف دالة بعد الموجة
دي (أعداد دنيا، عشان موجات متوازية ممكن تزود فوقها).
التحقق مفسر وjavac وبناء APK لاستوديو موجة X؛ التشغيل على
Galaxy A72 لسه تجربة صاحبه ومش متأكد هنا.

## سدود وخزانات — `stdlib/سدود_وخزانات.sahl` (42 عربية + 42 إنجليزية)

النطاق: سعة خزان وتوليد كهرومائي وري وتبخر ورسوبيات ومفيض وتكلفة تشغيل سد. مميزة عن: مياه وصرف عامة وبيئة وطاقة عامة وإنشاءات عامة.

```sahl
استورد "stdlib/سدود_وخزانات.sahl"
اطبع حجم_خزان_سد_مليون_متر(50،20)    # 1000
اطبع سعة_حية_سد_مليون_متر(1000،80)    # 800
اطبع سعة_ميتة_سد_مليون_متر(1000،80)    # 200
اطبع تصريف_توربين_سد_متر_ثانية(100،50،90)    # 226.53
اطبع قدرة_سد_ميجاواط(200،50،90)    # 88.29
اطبع طاقة_سد_يوم_ميجاواط_ساعة(100،24،50)    # 1200
```

**حد صريح:** حسابات تخطيط وتشغيل تقديرية على أعداد بتدخلها؛ مش تصميم سد ولا تحليل سلامة إنشائية ولا تنبؤ فيضان، والسلامة والتشغيل للجهة المالكة والمختصين.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_خزان_سد_مليون_متر` / `dam_reservoir_volume_million_m3`
- `سعة_حية_سد_مليون_متر` / `dam_live_storage_million_m3`
- `سعة_ميتة_سد_مليون_متر` / `dam_dead_storage_million_m3`
- `تصريف_توربين_سد_متر_ثانية` / `dam_turbine_flow_m3s`
- `قدرة_سد_ميجاواط` / `dam_dam_power_mw`
- `طاقة_سد_يوم_ميجاواط_ساعة` / `dam_daily_energy_mwh`
- `طاقة_سد_سنة_جيجاواط_ساعة` / `dam_annual_energy_gwh`
- `إيراد_كهرباء_سد_سنة` / `dam_annual_electricity_revenue`
- `ماء_ري_سد_مليون_سنة` / `dam_annual_irrigation_million_m3`
- `مساحة_ترويها_سد_فدان` / `dam_irrigated_area_feddan`
- `زمن_ملء_خزان_سد_يوم` / `dam_reservoir_fill_days`
- `زمن_تفريغ_خزان_سد_يوم` / `dam_reservoir_empty_days`
- `ارتفاع_سد_كلي_متر` / `dam_total_dam_height_m`
- `عرض_قاعدة_سد_متر` / `dam_dam_base_width_m`
- `حجم_خرسانة_سد_تقريبي_متر` / `dam_approx_concrete_volume_m3`
- `كتلة_خرسانة_سد_طن` / `dam_concrete_mass_tonnes`
- `تكلفة_خرسانة_سد` / `dam_concrete_cost`
- `طول_مفيض_سد_متر` / `dam_spillway_length_m`
- `بوابات_مفيض_سد` / `dam_spillway_gates`
- `تصريف_بوابة_سد_متر_ثانية` / `dam_gate_flow_m3s`
- `تبخر_خزان_سد_مليون_سنة` / `dam_annual_evaporation_million_m3`
- `نسبة_تبخر_سد` / `dam_evaporation_percent`
- `رسوبيات_خزان_سد_مليون_سنة` / `dam_annual_sediment_million_m3`
- `عمر_سعة_ميتة_سد_سنة` / `dam_dead_storage_life_years`
- `نسبة_امتلاء_خزان_سد` / `dam_reservoir_fill_percent`
- `ماء_شرب_سد_مليون_يوم` / `dam_drinking_water_million_m3_day`
- `أيام_ماء_شرب_سد` / `dam_drinking_water_days`
- `فيضان_تصميم_سد_متر_ثانية` / `dam_design_flood_m3s`
- `حجم_موجة_فيضان_سد_مليون` / `dam_flood_wave_volume_million_m3`
- `خلوص_أمان_سد_متر` / `dam_freeboard_m`
- `ضغط_ماء_قاعدة_سد_كيلوباسكال` / `dam_base_water_pressure_kpa`
- `قوة_دفع_ماء_سد_كيلونيوتن_متر` / `dam_hydrostatic_force_kn_per_m`
- `عزم_انقلاب_سد_تقريبي` / `dam_approx_overturning_moment`
- `توربينات_سد_لازمة` / `dam_turbines_needed`
- `قدرة_وحدة_سد_ميجاواط` / `dam_unit_capacity_mw`
- `توافر_توربينات_سد_نسبة` / `dam_turbine_availability_percent`
- `صيانة_سد_سنة` / `dam_annual_maintenance_cost`
- `زيارات_تفتيش_سد_سنة` / `dam_inspection_visits_year`
- `نقطة_تعادل_كهرباء_سد_ميجاواط_ساعة` / `dam_break_even_mwh`
- `متوسط_وارد_يوم_قائمة_سد` / `dam_average_daily_inflow_list`
- `وصف_امتلاء_سد` / `dam_describe_reservoir_fill`
- `هل_تبخر_سد_مرتفع` / `dam_evaporation_high`

## جسور وأنفاق — `stdlib/جسور_وأنفاق.sahl` (42 عربية + 42 إنجليزية)

النطاق: بحور وسطح وخرسانة وحديد وكوابل ودعامات وخازوق وحفر نفق وتهوية وإضاءة ورسوم عبور. مميزة عن: إنشاءات عامة وطرق وأسفلت وسكك حديدية ولوجستيات.

```sahl
استورد "stdlib/جسور_وأنفاق.sahl"
اطبع طول_جسر_كلي_متر(8،40)    # 320
اطبع بحور_جسر_لازمة(320،40)    # 8
اطبع مساحة_سطح_جسر_متر(320،12)    # 3840
اطبع خرسانة_سطح_جسر_متر_مكعب(3840،0.25)    # 960
اطبع حديد_تسليح_جسر_طن(960،120)    # 115.2
اطبع كوابل_شد_جسر_عدد(320،8)    # 80
```

**حد صريح:** تقديرات كميات وتشغيل على مقاسات بتدخلها؛ مش تصميم إنشائي ولا اعتماد أحمال ولا سلامة نفق، والتصميم والفحص للمهندس والجهة المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طول_جسر_كلي_متر` / `bridge_total_length_m`
- `بحور_جسر_لازمة` / `bridge_spans_needed`
- `مساحة_سطح_جسر_متر` / `bridge_deck_area_m2`
- `خرسانة_سطح_جسر_متر_مكعب` / `bridge_deck_concrete_m3`
- `حديد_تسليح_جسر_طن` / `bridge_reinforcement_tonnes`
- `كوابل_شد_جسر_عدد` / `bridge_stay_cables_count`
- `قوة_كابل_جسر_كيلونيوتن` / `bridge_cable_force_kn`
- `حمل_حي_جسر_كيلونيوتن_متر` / `bridge_live_load_kn_per_m`
- `حمل_كلي_جسر_طن` / `bridge_total_load_tonnes`
- `انحراف_مسموح_جسر_مم` / `bridge_allowable_deflection_mm`
- `تكلفة_متر_جسر` / `bridge_cost_per_meter`
- `تكلفة_جسر_كلية` / `bridge_total_cost`
- `دعامات_جسر_عدد` / `bridge_supports_count`
- `خوازيق_دعامة_جسر` / `bridge_piles_per_support`
- `خوازيق_جسر_كلية` / `bridge_total_piles`
- `عمق_خازوق_جسر_متر` / `bridge_pile_depth_m`
- `طول_نفق_كلي_متر` / `bridge_tunnel_total_length_m`
- `مقطع_حفر_نفق_جسر_متر` / `bridge_tunnel_excavation_section_m2`
- `حجم_حفر_نفق_جسر_متر_مكعب` / `bridge_tunnel_excavation_volume_m3`
- `زمن_حفر_نفق_جسر_يوم` / `bridge_tunnel_excavation_days`
- `تقدم_نفق_جسر_يوم_متر` / `bridge_tunnel_advance_m_day`
- `بطانة_نفق_جسر_خرسانة_متر` / `bridge_tunnel_lining_concrete_m3`
- `تهوية_نفق_جسر_متر_مكعب_ثانية` / `bridge_tunnel_ventilation_m3s`
- `مراوح_نفق_جسر_لازمة` / `bridge_tunnel_fans_needed`
- `إضاءة_نفق_جسر_وحدات` / `bridge_tunnel_lighting_units`
- `طاقة_إضاءة_نفق_جسر_كيلوواط` / `bridge_tunnel_lighting_kw`
- `مخارج_طوارئ_نفق_جسر` / `bridge_tunnel_emergency_exits`
- `سعة_مرور_جسر_سيارة_ساعة` / `bridge_traffic_capacity_vehicles_hour`
- `زمن_عبور_جسر_دقيقة` / `bridge_crossing_minutes`
- `رسوم_عبور_جسر_يوم` / `bridge_daily_toll_revenue`
- `إيراد_رسوم_جسر_سنة` / `bridge_annual_toll_revenue`
- `صيانة_جسر_سنة` / `bridge_annual_maintenance_cost`
- `فحوص_جسر_سنة` / `bridge_inspections_per_year`
- `نسبة_إغلاق_جسر` / `bridge_closure_percent`
- `توافر_جسر_نسبة` / `bridge_availability_percent`
- `دهان_حديد_جسر_لتر` / `bridge_steel_paint_liters`
- `أسفلت_سطح_جسر_طن` / `bridge_deck_asphalt_tonnes`
- `حواجز_جسر_متر` / `bridge_barrier_length_m`
- `نقطة_تعادل_رسوم_جسر_سيارة_يوم` / `bridge_break_even_vehicles_day`
- `متوسط_مرور_يوم_قائمة_جسر` / `bridge_average_daily_traffic_list`
- `وصف_حالة_جسر` / `bridge_describe_bridge_condition`
- `هل_إغلاق_جسر_مرتفع` / `bridge_closure_high`

## مطاحن وحبوب — `stdlib/مطاحن_وحبوب.sahl` (42 عربية + 42 إنجليزية)

النطاق: قمح ودقيق ونخالة واستخراج وصوامع ورطوبة وطاقة طحن وتعبئة وتكلفة مطحنة. مميزة عن: زراعة محاصيل وطبخ وألبان وتعبئة وتغليف عامة.

```sahl
استورد "stdlib/مطاحن_وحبوب.sahl"
اطبع قمح_يوم_مطحنة_طن(10،20)    # 200
اطبع قمح_شهر_مطحنة_طن(200،26)    # 5200
اطبع دقيق_مطحنة_طن(200،78)    # 156
اطبع نخالة_مطحنة_طن(200،20)    # 40
اطبع فقد_طحن_مطحنة_طن(200،156،40)    # 4
اطبع نسبة_استخراج_مطحنة(156،200)    # 78
```

**حد صريح:** حسابات تشغيل مطحنة على معاملات بتدخلها؛ مش مواصفة سلامة غذاء ولا جودة دقيق، والرطوبة والشوائب بقياس معمل ومختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `قمح_يوم_مطحنة_طن` / `mill_wheat_per_day_tonnes`
- `قمح_شهر_مطحنة_طن` / `mill_wheat_per_month_tonnes`
- `دقيق_مطحنة_طن` / `mill_flour_tonnes`
- `نخالة_مطحنة_طن` / `mill_bran_tonnes`
- `فقد_طحن_مطحنة_طن` / `mill_milling_loss_tonnes`
- `نسبة_استخراج_مطحنة` / `mill_extraction_percent`
- `أكياس_دقيق_مطحنة` / `mill_flour_bags`
- `صوامع_قمح_مطحنة` / `mill_wheat_silos_needed`
- `أيام_مخزون_قمح_مطحنة` / `mill_wheat_stock_days`
- `رطوبة_مفقودة_مطحنة_طن` / `mill_moisture_loss_tonnes`
- `ماء_ترطيب_قمح_مطحنة_لتر` / `mill_tempering_water_liters`
- `طاقة_طحن_مطحنة_كيلوواط_طن` / `mill_energy_kwh_per_tonne`
- `تكلفة_طاقة_مطحنة_طن` / `mill_energy_cost_per_tonne`
- `تكلفة_قمح_مطحنة_طن_دقيق` / `mill_wheat_cost_per_flour_tonne`
- `إيراد_دقيق_مطحنة_يوم` / `mill_daily_flour_revenue`
- `إيراد_نخالة_مطحنة_يوم` / `mill_daily_bran_revenue`
- `ربح_مطحنة_يوم` / `mill_daily_profit`
- `هامش_ربح_مطحنة` / `mill_profit_margin_percent`
- `عمال_وردية_مطحنة` / `mill_workers_per_shift`
- `إنتاجية_عامل_مطحنة_طن` / `mill_flour_per_worker_tonnes`
- `شاحنات_قمح_مطحنة_يوم` / `mill_wheat_trucks_day`
- `زمن_تفريغ_شاحنة_مطحنة_دقيقة` / `mill_truck_unload_minutes`
- `مساحة_مخزن_دقيق_مطحنة_متر` / `mill_flour_store_area_m2`
- `منصات_دقيق_مطحنة` / `mill_flour_pallets`
- `قمح_نظيف_مطحنة_طن_ساعة` / `mill_clean_wheat_tonnes_hour`
- `شوائب_مطحنة_طن_يوم` / `mill_impurities_tonnes_day`
- `أسطوانات_طحن_مطحنة` / `mill_roller_count`
- `صيانة_أسطوانات_مطحنة_سنة` / `mill_roller_maintenance_year`
- `توقف_مطحنة_نسبة` / `mill_downtime_percent`
- `تشغيل_فعلي_مطحنة_نسبة` / `mill_uptime_percent`
- `دقيق_فاخر_مطحنة_طن` / `mill_premium_flour_tonnes`
- `دقيق_بلدي_مطحنة_طن` / `mill_standard_flour_tonnes`
- `سميد_مطحنة_طن` / `mill_semolina_tonnes`
- `جنين_قمح_مطحنة_طن` / `mill_wheat_germ_tonnes`
- `تكلفة_تعبئة_مطحنة_كيس` / `mill_packing_cost_per_bag`
- `أكياس_تالفة_مطحنة_نسبة` / `mill_damaged_bags_percent`
- `نقطة_تعادل_مطحنة_طن_دقيق` / `mill_break_even_flour_tonnes`
- `مخزون_أكياس_فارغة_مطحنة_أيام` / `mill_empty_bags_stock_days`
- `سعة_مطحنة_سنة_طن` / `mill_annual_capacity_tonnes`
- `متوسط_قمح_يوم_قائمة_مطحنة` / `mill_average_daily_wheat_list`
- `وصف_استخراج_مطحنة` / `mill_describe_extraction`
- `هل_توقف_مطحنة_مرتفع` / `mill_downtime_high`

## تبريد صناعي ومخازن مبردة — `stdlib/تبريد_صناعي.sahl` (42 عربية + 42 إنجليزية)

النطاق: حمل تبريد وضاغط ومبخر ومكثف وفريون وعزل وإشغال منصات وطاقة وتكلفة مخزن مبرد. مميزة عن: سباكة وتدفئة وتكييف منزلي وألبان وأجبان ولوجستيات عامة.

```sahl
استورد "stdlib/تبريد_صناعي.sahl"
اطبع حمل_تبريد_صناعي_كيلوواط(1000،35)    # 35
اطبع طن_تبريد_صناعي(35)    # 9.95
اطبع كيلوواط_من_طن_تبريد_صناعي(10)    # 35.17
اطبع قدرة_ضاغط_تبريد_صناعي_كيلوواط(35،2.5)    # 14
اطبع طاقة_تبريد_صناعي_يوم_كيلوواط(14،24،70)    # 235.2
اطبع تكلفة_طاقة_تبريد_صناعي_شهر(235.2،2)    # 14112
```

**حد صريح:** تقديرات حمل وتشغيل على معاملات بتدخلها؛ مش تصميم دورة تبريد ولا اختيار فريون ولا سلامة غذاء، والشحنة والتسرب والضغوط للفني المختص واللوائح.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حمل_تبريد_صناعي_كيلوواط` / `cold_cooling_load_kw`
- `طن_تبريد_صناعي` / `cold_refrigeration_tons`
- `كيلوواط_من_طن_تبريد_صناعي` / `cold_kw_from_tons`
- `قدرة_ضاغط_تبريد_صناعي_كيلوواط` / `cold_compressor_power_kw`
- `طاقة_تبريد_صناعي_يوم_كيلوواط` / `cold_daily_energy_kwh`
- `تكلفة_طاقة_تبريد_صناعي_شهر` / `cold_monthly_energy_cost`
- `حرارة_منتج_تبريد_صناعي_كيلوواط_ساعة` / `cold_product_heat_kwh`
- `زمن_تجميد_تبريد_صناعي_ساعة` / `cold_freezing_hours`
- `تسرب_حرارة_جدار_تبريد_صناعي_واط` / `cold_wall_heat_leak_w`
- `عزل_لوح_تبريد_صناعي_متر` / `cold_insulation_panels_m2`
- `حجم_غرفة_تبريد_صناعي_متر_مكعب` / `cold_room_volume_m3`
- `مساحة_أرضية_تبريد_صناعي_متر` / `cold_floor_area_m2`
- `منصات_غرفة_تبريد_صناعي` / `cold_room_pallets`
- `سعة_تخزين_تبريد_صناعي_طن` / `cold_storage_capacity_tonnes`
- `نسبة_إشغال_تبريد_صناعي` / `cold_occupancy_percent`
- `مبخرات_تبريد_صناعي_لازمة` / `cold_evaporators_needed`
- `مكثفات_تبريد_صناعي_لازمة` / `cold_condensers_needed`
- `حرارة_مرفوضة_تبريد_صناعي_كيلوواط` / `cold_rejected_heat_kw`
- `ماء_مكثف_تبريد_صناعي_لتر_ساعة` / `cold_condenser_water_liters_hour`
- `فريون_تبريد_صناعي_كجم` / `cold_refrigerant_charge_kg`
- `تسرب_فريون_تبريد_صناعي_سنة_كجم` / `cold_annual_refrigerant_leak_kg`
- `تكلفة_فريون_تبريد_صناعي_سنة` / `cold_annual_refrigerant_cost`
- `أبواب_غرفة_تبريد_صناعي` / `cold_cold_room_doors`
- `فتحات_باب_تبريد_صناعي_يوم` / `cold_door_openings_day`
- `حمل_إضاءة_تبريد_صناعي_كيلوواط` / `cold_lighting_load_kw`
- `حمل_أشخاص_تبريد_صناعي_كيلوواط` / `cold_people_load_kw`
- `حمل_رافعات_تبريد_صناعي_كيلوواط` / `cold_forklift_load_kw`
- `حمل_كلي_تبريد_صناعي_كيلوواط` / `cold_total_load_kw`
- `معامل_أداء_تبريد_صناعي` / `cold_cop`
- `كيلوواط_لكل_طن_تبريد_صناعي` / `cold_kw_per_ton`
- `صيانة_تبريد_صناعي_سنة` / `cold_annual_maintenance_cost`
- `زيارات_صيانة_تبريد_صناعي_سنة` / `cold_maintenance_visits_year`
- `إنذارات_حرارة_تبريد_صناعي_شهر` / `cold_temperature_alarms_month`
- `نسبة_زمن_داخل_نطاق_تبريد_صناعي` / `cold_in_range_time_percent`
- `إيراد_تخزين_تبريد_صناعي_شهر` / `cold_monthly_storage_revenue`
- `ربح_تبريد_صناعي_شهر` / `cold_monthly_profit`
- `نقطة_تعادل_منصات_تبريد_صناعي` / `cold_break_even_pallets`
- `مولد_احتياطي_تبريد_صناعي_كيلوفولت_أمبير` / `cold_backup_generator_kva`
- `وقود_مولد_تبريد_صناعي_لتر_ساعة` / `cold_generator_fuel_liters_hour`
- `متوسط_حمل_يوم_قائمة_تبريد_صناعي` / `cold_average_daily_load_list`
- `وصف_إشغال_تبريد_صناعي` / `cold_describe_occupancy`
- `هل_تسرب_فريون_تبريد_صناعي_مرتفع` / `cold_refrigerant_leak_high`

## موانئ وحاويات — `stdlib/موانئ_وحاويات.sahl` (42 عربية + 42 إنجليزية)

النطاق: مناولة حاويات ورصيف وساحة وبوابات وقاطرات ومبردات وفحص وإيراد ميناء. مميزة عن: بحرية عامة ولوجستيات عامة وسكك حديدية وتجارة إلكترونية.

```sahl
استورد "stdlib/موانئ_وحاويات.sahl"
اطبع حاويات_رصيف_ميناء_يوم(4،25،20)    # 2000
اطبع حاويات_ميناء_سنة(2000،350)    # 700000
اطبع زمن_سفينة_ميناء_ساعة(3000،100)    # 30
اطبع سفن_رصيف_ميناء_شهر(30،1.5)    # 20
اطبع إشغال_رصيف_ميناء_نسبة(600،720)    # 83.33
اطبع طول_رصيف_ميناء_متر(3،200،20)    # 660
```

**حد صريح:** حسابات تشغيل ميناء تقديرية على معدلات بتدخلها؛ مش ملاحة ولا إرشاد سفن ولا تخليص جمركي، والسلامة والجمارك والبيئة للجهات المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حاويات_رصيف_ميناء_يوم` / `port_containers_per_day`
- `حاويات_ميناء_سنة` / `port_containers_per_year`
- `زمن_سفينة_ميناء_ساعة` / `port_ship_turnaround_hours`
- `سفن_رصيف_ميناء_شهر` / `port_ships_per_berth_month`
- `إشغال_رصيف_ميناء_نسبة` / `port_berth_occupancy_percent`
- `طول_رصيف_ميناء_متر` / `port_berth_length_m`
- `عمق_قناة_ميناء_متر` / `port_channel_depth_m`
- `خانات_حاويات_ساحة_ميناء` / `port_yard_slots`
- `طبقات_حاويات_ميناء` / `port_container_tiers`
- `زمن_بقاء_حاوية_ميناء_يوم` / `port_container_dwell_days`
- `شاحنات_بوابة_ميناء_يوم` / `port_gate_trucks_day`
- `بوابات_ميناء_لازمة` / `port_gates_needed`
- `زمن_بوابة_ميناء_دقيقة` / `port_gate_wait_minutes`
- `إيراد_مناولة_ميناء_يوم` / `port_daily_handling_revenue`
- `إيراد_تخزين_ميناء_يوم` / `port_daily_storage_revenue`
- `تكلفة_رافعة_ميناء_حركة` / `port_crane_cost_per_move`
- `كهرباء_رافعات_ميناء_يوم_كيلوواط` / `port_crane_energy_kwh_day`
- `وقود_قاطرات_ميناء_يوم_لتر` / `port_tug_fuel_liters_day`
- `قاطرات_سفينة_ميناء` / `port_tugs_per_ship`
- `سرعة_قناة_ميناء_عقدة` / `port_channel_speed_knots`
- `زمن_قناة_ميناء_ساعة` / `port_channel_transit_hours`
- `حاويات_مبردة_ميناء` / `port_reefer_containers`
- `مقابس_مبردة_ميناء` / `port_reefer_plugs_needed`
- `طاقة_حاويات_مبردة_ميناء_كيلوواط` / `port_reefer_power_kw`
- `حاويات_خطرة_ميناء` / `port_hazardous_containers`
- `فحص_جمركي_ميناء_حاوية_يوم` / `port_customs_inspections_day`
- `مفتشون_ميناء_لازمون` / `port_inspectors_needed`
- `وزن_حاويات_ميناء_طن` / `port_containers_weight_tonnes`
- `حمولة_سفينة_ميناء_طن` / `port_ship_cargo_tonnes`
- `نسبة_فارغ_رصيف_ميناء` / `port_empty_ratio_percent`
- `نسبة_مناولة_زائدة_ميناء` / `port_rehandle_percent`
- `إنتاجية_رصيف_ميناء_حاوية_متر_سنة` / `port_berth_productivity_per_meter_year`
- `عمال_وردية_ميناء` / `port_workers_per_shift`
- `حوادث_ميناء_لكل_مليون_حركة` / `port_incidents_per_million_moves`
- `صيانة_رافعات_ميناء_سنة` / `port_crane_maintenance_year`
- `نقطة_تعادل_حاويات_ميناء_يوم` / `port_break_even_containers_day`
- `ربح_ميناء_يوم` / `port_daily_profit`
- `هامش_ربح_ميناء` / `port_profit_margin_percent`
- `متوسط_انتظار_سفينة_ميناء_ساعة` / `port_average_ship_wait_hours`
- `متوسط_حاويات_يوم_قائمة_ميناء` / `port_average_daily_containers_list`
- `وصف_إشغال_رصيف_ميناء` / `port_describe_berth_occupancy`
- `هل_انتظار_سفن_ميناء_مرتفع` / `port_ship_wait_high`

## ملاهي وترفيه — `stdlib/ملاهي_وترفيه.sahl` (42 عربية + 42 إنجليزية)

النطاق: زوار وسعة ألعاب وانتظار وتذاكر وطعام وكهرباء ومواقف وصيانة وفحوص مدينة ملاهي. مميزة عن: ضيافة وسفر ورياضة عامة وسينما ومونتاج.

```sahl
استورد "stdlib/ملاهي_وترفيه.sahl"
اطبع زوار_ملاهي_يوم(6،300،10)    # 18000
اطبع زوار_ملاهي_شهر(18000،26)    # 468000
اطبع سعة_لعبة_ملاهي_ساعة(24،20)    # 480
اطبع ركاب_لعبة_ملاهي_يوم(480،10،75)    # 3600
اطبع زمن_دورة_لعبة_ملاهي_دقيقة(2،1،0.5)    # 3.5
اطبع دورات_لعبة_ملاهي_ساعة(3)    # 20
```

**حد صريح:** حسابات تشغيل تقديرية على أعداد بتدخلها؛ مش اعتماد سلامة ألعاب ولا سعة إخلاء، والفحص والترخيص والتشغيل للمختص والجهة المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `زوار_ملاهي_يوم` / `park_visitors_per_day`
- `زوار_ملاهي_شهر` / `park_visitors_per_month`
- `سعة_لعبة_ملاهي_ساعة` / `park_ride_capacity_hour`
- `ركاب_لعبة_ملاهي_يوم` / `park_ride_riders_day`
- `زمن_دورة_لعبة_ملاهي_دقيقة` / `park_ride_cycle_minutes`
- `دورات_لعبة_ملاهي_ساعة` / `park_ride_cycles_hour`
- `انتظار_لعبة_ملاهي_دقيقة` / `park_ride_wait_minutes`
- `ألعاب_ملاهي_لازمة` / `park_rides_needed`
- `إيراد_تذاكر_ملاهي_يوم` / `park_daily_ticket_revenue`
- `إيراد_طعام_ملاهي_يوم` / `park_daily_food_revenue`
- `إيراد_ألعاب_مهارة_ملاهي_يوم` / `park_daily_games_revenue`
- `إيراد_كلي_ملاهي_يوم` / `park_total_daily_revenue`
- `إنفاق_زائر_ملاهي` / `park_spend_per_visitor`
- `عمال_ملاهي_وردية` / `park_workers_per_shift`
- `كهرباء_ألعاب_ملاهي_يوم_كيلوواط` / `park_rides_energy_kwh_day`
- `تكلفة_كهرباء_ملاهي_يوم` / `park_daily_electricity_cost`
- `ماء_ألعاب_مائية_ملاهي_متر_مكعب` / `park_water_rides_volume_m3`
- `تبخر_ملاهي_مائية_لتر_يوم` / `park_water_evaporation_liters_day`
- `مساحة_ملاهي_متر` / `park_park_area_m2`
- `مساحة_زائر_ملاهي_متر` / `park_area_per_visitor_m2`
- `مواقف_ملاهي_لازمة` / `park_parking_spaces_needed`
- `حمامات_ملاهي_لازمة` / `park_restrooms_needed`
- `أكشاك_طعام_ملاهي` / `park_food_stalls_needed`
- `صيانة_ألعاب_ملاهي_شهر` / `park_monthly_rides_maintenance`
- `فحوص_سلامة_ملاهي_شهر` / `park_safety_inspections_month`
- `توقف_لعبة_ملاهي_نسبة` / `park_ride_downtime_percent`
- `توافر_ألعاب_ملاهي_نسبة` / `park_rides_availability_percent`
- `إيراد_تذاكر_موسمية_ملاهي` / `park_season_pass_revenue`
- `متوسط_زيارات_مشترك_ملاهي` / `park_average_pass_visits`
- `خصم_مجموعات_ملاهي` / `park_group_discount_amount`
- `إيراد_مجموعات_ملاهي_بعد_خصم` / `park_group_revenue_after_discount`
- `نقطة_تعادل_زوار_ملاهي_يوم` / `park_break_even_visitors_day`
- `ربح_ملاهي_يوم` / `park_daily_profit`
- `هامش_ربح_ملاهي` / `park_profit_margin_percent`
- `نسبة_ألعاب_أطفال_ملاهي` / `park_kids_rides_percent`
- `طول_طابور_ملاهي_متر` / `park_queue_length_m`
- `لافتات_إرشاد_ملاهي` / `park_wayfinding_signs`
- `نقاط_إسعاف_ملاهي` / `park_first_aid_points`
- `أمن_ملاهي_وردية` / `park_security_per_shift`
- `متوسط_زوار_يوم_قائمة_ملاهي` / `park_average_daily_visitors_list`
- `وصف_ازدحام_ملاهي` / `park_describe_crowding`
- `هل_انتظار_ملاهي_طويل` / `park_wait_long`

## حدائق حيوان — `stdlib/حدائق_حيوان.sahl` (42 عربية + 42 إنجليزية)

النطاق: حظائر وعلف وماء وحراس وبيطري وزوار وإثراء وسياج وظل وبرامج تعليمية حديقة حيوان. مميزة عن: حيوانات أليفة ومواشي ودواجن وحدائق وتنسيق مواقع.

```sahl
استورد "stdlib/حدائق_حيوان.sahl"
اطبع مساحة_حظيرة_حديقة_حيوان_متر(40،25)    # 1000
اطبع مساحة_حيوان_حديقة_حيوان_متر(1000،5)    # 200
اطبع علف_يوم_حديقة_حيوان_كجم(50،12)    # 600
اطبع علف_شهر_حديقة_حيوان_طن(600،30)    # 18
اطبع لحوم_يوم_حديقة_حيوان_كجم(12،8)    # 96
اطبع خضار_يوم_حديقة_حيوان_كجم(80،15)    # 1200
```

**حد صريح:** حسابات تشغيل حديقة على أعداد بتدخلها؛ مش وصفات تغذية أو علاج أو معايير رفاهية حيوان، والغذاء والدواء والمساحات للمختص واللوائح.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_حظيرة_حديقة_حيوان_متر` / `zoo_enclosure_area_m2`
- `مساحة_حيوان_حديقة_حيوان_متر` / `zoo_area_per_animal_m2`
- `علف_يوم_حديقة_حيوان_كجم` / `zoo_daily_feed_kg`
- `علف_شهر_حديقة_حيوان_طن` / `zoo_monthly_feed_tonnes`
- `لحوم_يوم_حديقة_حيوان_كجم` / `zoo_daily_meat_kg`
- `خضار_يوم_حديقة_حيوان_كجم` / `zoo_daily_vegetables_kg`
- `ماء_شرب_حديقة_حيوان_لتر_يوم` / `zoo_drinking_water_liters_day`
- `ماء_أحواض_حديقة_حيوان_متر_مكعب` / `zoo_pool_water_m3`
- `تنظيف_حظائر_حديقة_حيوان_ساعة_يوم` / `zoo_enclosure_cleaning_hours_day`
- `حراس_حديقة_حيوان_وردية` / `zoo_keepers_per_shift`
- `أطباء_بيطريون_حديقة_حيوان` / `zoo_veterinarians_needed`
- `فحوص_بيطرية_حديقة_حيوان_شهر` / `zoo_vet_checks_month`
- `تطعيمات_حديقة_حيوان_سنة` / `zoo_vaccinations_year`
- `زوار_حديقة_حيوان_يوم` / `zoo_visitors_per_day`
- `إيراد_تذاكر_حديقة_حيوان_يوم` / `zoo_daily_ticket_revenue`
- `إيراد_جولات_حديقة_حيوان_يوم` / `zoo_daily_tours_revenue`
- `تكلفة_علف_حديقة_حيوان_يوم` / `zoo_daily_feed_cost`
- `تكلفة_تشغيل_حديقة_حيوان_يوم` / `zoo_daily_operating_cost`
- `ربح_حديقة_حيوان_يوم` / `zoo_daily_profit`
- `نقطة_تعادل_زوار_حديقة_حيوان` / `zoo_break_even_visitors`
- `نسبة_أنواع_مهددة_حديقة_حيوان` / `zoo_endangered_species_percent`
- `مواليد_حديقة_حيوان_سنة` / `zoo_births_per_year`
- `نسبة_بقاء_صغار_حديقة_حيوان` / `zoo_juvenile_survival_percent`
- `إثراء_بيئي_حديقة_حيوان_جلسات_أسبوع` / `zoo_enrichment_sessions_week`
- `ألعاب_إثراء_حديقة_حيوان_شهر` / `zoo_enrichment_items_month`
- `سياج_حظيرة_حديقة_حيوان_متر` / `zoo_enclosure_fence_m`
- `تكلفة_سياج_حديقة_حيوان` / `zoo_fence_cost`
- `ظل_حظيرة_حديقة_حيوان_متر` / `zoo_enclosure_shade_m2`
- `أشجار_حديقة_حيوان_لازمة` / `zoo_shade_trees_needed`
- `نفايات_حيوانات_حديقة_حيوان_كجم_يوم` / `zoo_animal_waste_kg_day`
- `سماد_حديقة_حيوان_طن_شهر` / `zoo_compost_tonnes_month`
- `كهرباء_حديقة_حيوان_يوم_كيلوواط` / `zoo_daily_energy_kwh`
- `تدفئة_بيوت_حديقة_حيوان_كيلوواط` / `zoo_house_heating_kw`
- `تبريد_بيوت_حديقة_حيوان_طن` / `zoo_house_cooling_tons`
- `أكشاك_طعام_حديقة_حيوان` / `zoo_food_stalls_needed`
- `مواقف_حديقة_حيوان` / `zoo_parking_spaces_needed`
- `برامج_تعليمية_حديقة_حيوان_شهر` / `zoo_education_programs_month`
- `طلاب_برامج_حديقة_حيوان_شهر` / `zoo_program_students_month`
- `تبرعات_حديقة_حيوان_شهر` / `zoo_monthly_donations`
- `متوسط_زوار_يوم_قائمة_حديقة_حيوان` / `zoo_average_daily_visitors_list`
- `وصف_إقبال_حديقة_حيوان` / `zoo_describe_attendance`
- `هل_مساحة_حيوان_حديقة_حيوان_ضيقة` / `zoo_animal_area_tight`

## مجوهرات وأحجار كريمة — `stdlib/مجوهرات_وأحجار_كريمة.sahl` (42 عربية + 42 إنجليزية)

النطاق: ذهب وعيار وفضة وألماس وقيراط ومصنعية ومخزون وتقسيط ومقاسات خواتم وسلاسل. مميزة عن: مال واستثمار عام وتجارة إلكترونية وحلاقة وتجميل.

```sahl
استورد "stdlib/مجوهرات_وأحجار_كريمة.sahl"
اطبع وزن_ذهب_مجوهرات_جرام(20،5)    # 100
اطبع ذهب_صافي_مجوهرات_جرام(100،18)    # 75
اطبع نسبة_نقاء_ذهب_مجوهرات(18)    # 75
اطبع قيمة_ذهب_مجوهرات(75،4000)    # 300000
اطبع مصنعية_مجوهرات(100،350)    # 35000
اطبع سعر_قطعة_مجوهرات(15000،1750،5000)    # 21750
```

**حد صريح:** حسابات وزن وسعر على أسعار بتدخلها لحظتها؛ مش تقييم أحجار ولا نصيحة استثمار، والعيار والأصالة بشهادة وفحص مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `وزن_ذهب_مجوهرات_جرام` / `jewel_gold_weight_grams`
- `ذهب_صافي_مجوهرات_جرام` / `jewel_pure_gold_grams`
- `نسبة_نقاء_ذهب_مجوهرات` / `jewel_gold_purity_percent`
- `قيمة_ذهب_مجوهرات` / `jewel_gold_value`
- `مصنعية_مجوهرات` / `jewel_making_charge`
- `سعر_قطعة_مجوهرات` / `jewel_piece_price`
- `هامش_مجوهرات_نسبة` / `jewel_margin_percent`
- `قيراط_ألماس_مجوهرات_جرام` / `jewel_diamond_carat_to_grams`
- `جرام_ألماس_مجوهرات_قيراط` / `jewel_diamond_grams_to_carat`
- `قيمة_ألماس_مجوهرات` / `jewel_diamond_value`
- `أحجار_خاتم_مجوهرات_قيراط` / `jewel_ring_stones_carat`
- `وزن_فضة_مجوهرات_جرام` / `jewel_silver_weight_grams`
- `فضة_صافية_مجوهرات_جرام` / `jewel_pure_silver_grams`
- `قيمة_فضة_مجوهرات` / `jewel_silver_value`
- `قيمة_سبيكة_مجوهرات` / `jewel_bar_value_with_premium`
- `إعادة_شراء_مجوهرات` / `jewel_buyback_value`
- `فقد_صهر_مجوهرات_جرام` / `jewel_melting_loss_grams`
- `ذهب_مسترد_مجوهرات_جرام` / `jewel_recovered_gold_grams`
- `أجور_صياغة_مجوهرات_ساعة` / `jewel_goldsmith_wages`
- `زمن_صنع_قطعة_مجوهرات_ساعة` / `jewel_piece_making_hours`
- `قطع_ورشة_مجوهرات_شهر` / `jewel_workshop_pieces_month`
- `مخزون_ذهب_مجوهرات_أيام` / `jewel_gold_stock_days`
- `رأس_مال_مخزون_مجوهرات` / `jewel_stock_capital`
- `تأمين_مجوهرات_سنة` / `jewel_annual_insurance_cost`
- `خزائن_مجوهرات_لازمة` / `jewel_safes_needed`
- `نقاط_عرض_مجوهرات` / `jewel_display_points`
- `إضاءة_عرض_مجوهرات_واط` / `jewel_display_lighting_w`
- `مبيعات_مجوهرات_شهر` / `jewel_monthly_sales`
- `ربح_مجوهرات_شهر` / `jewel_monthly_profit`
- `نقطة_تعادل_قطع_مجوهرات` / `jewel_break_even_pieces`
- `قسط_مجوهرات_شهر` / `jewel_monthly_installment`
- `فائدة_تقسيط_مجوهرات` / `jewel_installment_interest`
- `قطر_خاتم_مجوهرات_مم` / `jewel_ring_diameter_mm`
- `محيط_خاتم_مجوهرات_مم` / `jewel_ring_circumference_mm`
- `طول_سلسلة_مجوهرات_سم` / `jewel_chain_length_cm`
- `وزن_سلسلة_مجوهرات_جرام` / `jewel_chain_weight_grams`
- `حبات_لؤلؤ_عقد_مجوهرات` / `jewel_pearl_necklace_beads`
- `شهادات_أحجار_مجوهرات_تكلفة` / `jewel_stone_certificates_cost`
- `نسبة_مرتجعات_مجوهرات` / `jewel_returns_percent`
- `متوسط_سعر_قطعة_قائمة_مجوهرات` / `jewel_average_piece_price_list`
- `وصف_عيار_مجوهرات` / `jewel_describe_karat`
- `هل_هامش_مجوهرات_منخفض` / `jewel_margin_low`

## رخام وجرانيت — `stdlib/رخام_وجرانيت.sahl` (42 عربية + 42 إنجليزية)

النطاق: أرضيات وبلاطات وألواح وقص ولاصق وتلميع وسلالم وكاونتر وواجهات وتركيب رخام وجرانيت. مميزة عن: إنشاءات عامة وأثاث ونجارة وفخار وخزف ودهانات وعزل.

```sahl
استورد "stdlib/رخام_وجرانيت.sahl"
اطبع مساحة_أرضية_رخام_متر(12،8)    # 96
اطبع بلاطات_رخام_لازمة(96،0.36،10)    # 294
اطبع مساحة_بلاطة_رخام_متر(0.6،0.6)    # 0.36
اطبع ألواح_رخام_لازمة(96،6)    # 16
اطبع وزن_رخام_كجم(2،2700)    # 5400
اطبع حجم_لوح_رخام_متر_مكعب(3،2،0.02)    # 0.12
```

**حد صريح:** تقديرات كميات وتركيب على مقاسات بتدخلها؛ مش اعتماد تثبيت واجهات ولا أحمال، والقص والتثبيت والمواد الكيميائية بتعليمات المصنع والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_أرضية_رخام_متر` / `marble_floor_area_m2`
- `بلاطات_رخام_لازمة` / `marble_tiles_needed`
- `مساحة_بلاطة_رخام_متر` / `marble_tile_area_m2`
- `ألواح_رخام_لازمة` / `marble_slabs_needed`
- `وزن_رخام_كجم` / `marble_stone_weight_kg`
- `حجم_لوح_رخام_متر_مكعب` / `marble_slab_volume_m3`
- `وزن_لوح_رخام_كجم` / `marble_slab_weight_kg`
- `سمك_رخام_مم` / `marble_thickness_mm`
- `تكلفة_رخام_متر` / `marble_cost_per_m2`
- `تكلفة_أرضية_رخام` / `marble_floor_total_cost`
- `قصات_رخام_متر_طولي` / `marble_cutting_length_m`
- `شفرات_قص_رخام` / `marble_cutting_blades_needed`
- `هالك_قص_رخام_متر` / `marble_cutting_waste_m2`
- `نسبة_هالك_رخام` / `marble_waste_percent`
- `لاصق_رخام_كجم` / `marble_adhesive_kg`
- `أكياس_لاصق_رخام` / `marble_adhesive_bags`
- `روبة_رخام_كجم` / `marble_grout_kg`
- `تلميع_رخام_ساعة` / `marble_polishing_hours`
- `تكلفة_جلي_رخام` / `marble_grinding_cost`
- `مساحة_درجات_سلم_رخام` / `marble_stair_treads_area_m2`
- `مساحة_قوائم_سلم_رخام` / `marble_stair_risers_area_m2`
- `مساحة_كاونتر_رخام` / `marble_countertop_area_m2`
- `حافة_كاونتر_رخام_متر` / `marble_countertop_edge_m`
- `تكلفة_فتحات_حوض_رخام` / `marble_sink_cutouts_cost`
- `مساحة_واجهة_رخام` / `marble_facade_area_m2`
- `مثبتات_واجهة_رخام` / `marble_facade_fixings`
- `حمل_رفع_لوح_رخام_كجم` / `marble_slab_lifting_load_kg`
- `شاحنات_رخام_لازمة` / `marble_trucks_needed`
- `منصات_رخام_لازمة` / `marble_pallets_needed`
- `أيام_عامل_تركيب_رخام` / `marble_installation_worker_days`
- `زمن_تركيب_رخام_يوم` / `marble_installation_days`
- `إيراد_ورشة_رخام_شهر` / `marble_monthly_workshop_revenue`
- `ربح_ورشة_رخام_شهر` / `marble_monthly_workshop_profit`
- `نقطة_تعادل_مشاريع_رخام` / `marble_break_even_projects`
- `صيانة_أرضية_رخام_سنة` / `marble_annual_floor_maintenance`
- `مانع_تسرب_رخام_لتر` / `marble_sealer_liters`
- `منظف_رخام_لتر_شهر` / `marble_cleaner_liters_month`
- `نسبة_رخام_مكسور` / `marble_broken_percent`
- `مخزون_ألواح_رخام_أيام` / `marble_slab_stock_days`
- `متوسط_مساحة_مشروع_قائمة_رخام` / `marble_average_project_area_list`
- `وصف_هالك_رخام` / `marble_describe_waste`
- `هل_هالك_رخام_مرتفع` / `marble_waste_high`

## ألمنيوم وشبابيك — `stdlib/ألمنيوم_وشبابيك.sahl` (42 عربية + 42 إنجليزية)

النطاق: شبابيك وقطاعات وزجاج وشيش وواجهات وكلادينج وتصنيع وتركيب ودهان ألمنيوم. مميزة عن: إنشاءات عامة وبصريات وعدسات ودهانات وعزل وأثاث ونجارة.

```sahl
استورد "stdlib/ألمنيوم_وشبابيك.sahl"
اطبع مساحة_شباك_ألمنيوم_متر(1.5،1.2)    # 1.8
اطبع محيط_شباك_ألمنيوم_متر(1.5،1.2)    # 5.4
اطبع قطاعات_إطار_ألمنيوم_متر(5.4،10)    # 54
اطبع قضبان_قطاع_ألمنيوم_لازمة(54،6،8)    # 10
اطبع وزن_قطاع_ألمنيوم_كجم(54،1.1)    # 59.4
اطبع مساحة_زجاج_شباك_ألمنيوم(1.5،1.2،0.1)    # 1.54
```

**حد صريح:** تقديرات تصنيع وتركيب على مقاسات بتدخلها؛ مش حساب أحمال رياح أو زجاج أمان أو واجهات، والمواصفات والتركيب للمختص والكود.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_شباك_ألمنيوم_متر` / `alu_window_area_m2`
- `محيط_شباك_ألمنيوم_متر` / `alu_window_perimeter_m`
- `قطاعات_إطار_ألمنيوم_متر` / `alu_frame_profiles_m`
- `قضبان_قطاع_ألمنيوم_لازمة` / `alu_profile_bars_needed`
- `وزن_قطاع_ألمنيوم_كجم` / `alu_profile_weight_kg`
- `مساحة_زجاج_شباك_ألمنيوم` / `alu_window_glass_area_m2`
- `وزن_زجاج_ألمنيوم_كجم` / `alu_glass_weight_kg`
- `وزن_زجاج_مزدوج_ألمنيوم_كجم` / `alu_double_glass_weight_kg`
- `تكلفة_شباك_ألمنيوم` / `alu_window_cost`
- `تكلفة_شبابيك_ألمنيوم_مشروع` / `alu_project_windows_cost`
- `مفصلات_ألمنيوم_عدد` / `alu_hinges_count`
- `مقابض_ألمنيوم_لازمة` / `alu_handles_needed`
- `عجلات_سحاب_ألمنيوم` / `alu_sliding_rollers_count`
- `جوان_ألمنيوم_متر` / `alu_gasket_length_m`
- `أنابيب_سيليكون_ألمنيوم` / `alu_silicone_tubes_needed`
- `مسامير_تركيب_ألمنيوم` / `alu_installation_screws`
- `مساحة_شبك_ناموس_ألمنيوم` / `alu_mosquito_screen_area_m2`
- `مساحة_شيش_ألمنيوم` / `alu_shutter_area_m2`
- `شرائح_شيش_ألمنيوم` / `alu_shutter_slats_count`
- `عزم_موتور_شيش_ألمنيوم_نيوتن_متر` / `alu_shutter_motor_torque_nm`
- `مساحة_واجهة_ألمنيوم_متر` / `alu_facade_area_m2`
- `ألواح_كلادينج_ألمنيوم` / `alu_cladding_panels_needed`
- `هيكل_واجهة_ألمنيوم_متر` / `alu_facade_frame_length_m`
- `توفير_عزل_حراري_ألمنيوم_نسبة` / `alu_thermal_saving_percent`
- `تسرب_هواء_ألمنيوم_متر_مكعب_ساعة` / `alu_air_leakage_m3_hour`
- `خفض_صوت_تقريبي_ألمنيوم_ديسيبل` / `alu_approx_sound_reduction_db`
- `إنتاج_ورشة_ألمنيوم_يوم` / `alu_workshop_output_day`
- `زمن_تصنيع_شبابيك_ألمنيوم_يوم` / `alu_manufacturing_days`
- `فرق_تركيب_ألمنيوم_لازمة` / `alu_installation_teams_needed`
- `إيراد_ورشة_ألمنيوم_شهر` / `alu_monthly_workshop_revenue`
- `ربح_ورشة_ألمنيوم_شهر` / `alu_monthly_workshop_profit`
- `نقطة_تعادل_مشاريع_ألمنيوم` / `alu_break_even_projects`
- `مخزون_قطاعات_ألمنيوم_أيام` / `alu_profile_stock_days`
- `نسبة_هالك_قص_ألمنيوم` / `alu_cutting_waste_percent`
- `قيمة_هالك_ألمنيوم_معاد_تدويره` / `alu_recycled_waste_value`
- `مساحة_دهان_قطاعات_ألمنيوم` / `alu_profile_paint_area_m2`
- `بودرة_دهان_ألمنيوم_كجم` / `alu_powder_coating_kg`
- `تكلفة_ضمان_ألمنيوم_متوقعة` / `alu_expected_warranty_cost`
- `صيانة_شبابيك_ألمنيوم_سنة` / `alu_annual_windows_maintenance`
- `متوسط_مساحة_شباك_قائمة_ألمنيوم` / `alu_average_window_area_list`
- `وصف_هالك_ألمنيوم` / `alu_describe_waste`
- `هل_هالك_ألمنيوم_مرتفع` / `alu_waste_high`

## جراجات ومواقف — `stdlib/جراجات_ومواقف.sahl` (42 عربية + 42 إنجليزية)

النطاق: أماكن وإشغال وبوابات ومنحدرات وإضاءة وتهوية واشتراكات وإيراد وتكلفة جراج. مميزة عن: سيارات عامة وإنشاءات عامة وبلديات وتخطيط مدن.

```sahl
استورد "stdlib/جراجات_ومواقف.sahl"
اطبع أماكن_موقف_طابق(3000،25)    # 120
اطبع أماكن_موقف_كلية(120،4)    # 480
اطبع مساحة_مكان_موقف_متر(5،2.5)    # 12.5
اطبع مساحة_موقف_كلية_متر(480،25)    # 12000
اطبع نسبة_إشغال_موقف(384،480)    # 80
اطبع أماكن_فارغة_موقف(480،384)    # 96
```

**حد صريح:** حسابات تشغيل وسعة تقديرية على مقاسات بتدخلها؛ مش تصميم إنشائي أو حريق أو تهوية معتمد، والسلامة والترخيص للمختص والجهة المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `أماكن_موقف_طابق` / `parking_spaces_per_floor`
- `أماكن_موقف_كلية` / `parking_total_spaces`
- `مساحة_مكان_موقف_متر` / `parking_space_area_m2`
- `مساحة_موقف_كلية_متر` / `parking_total_area_m2`
- `نسبة_إشغال_موقف` / `parking_occupancy_percent`
- `أماكن_فارغة_موقف` / `parking_free_spaces`
- `سيارات_موقف_يوم` / `parking_cars_per_day`
- `إيراد_موقف_يوم` / `parking_daily_revenue`
- `إيراد_اشتراكات_موقف_شهر` / `parking_monthly_subscriptions_revenue`
- `إيراد_موقف_شهر` / `parking_monthly_revenue`
- `بوابات_موقف_لازمة` / `parking_gates_needed`
- `زمن_دخول_موقف_دقيقة` / `parking_entry_wait_minutes`
- `طول_منحدر_موقف_متر` / `parking_ramp_length_m`
- `نسبة_ميل_منحدر_موقف` / `parking_ramp_slope_percent`
- `إضاءة_موقف_واط` / `parking_lighting_watts`
- `كهرباء_موقف_يوم_كيلوواط` / `parking_daily_energy_kwh`
- `تهوية_موقف_متر_مكعب_ساعة` / `parking_ventilation_m3_hour`
- `مراوح_موقف_لازمة` / `parking_fans_needed`
- `كاميرات_موقف_لازمة` / `parking_cameras_needed`
- `عمال_موقف_وردية` / `parking_workers_per_shift`
- `أماكن_ذوي_احتياجات_موقف` / `parking_accessible_spaces`
- `أماكن_شحن_كهربائي_موقف` / `parking_ev_spaces`
- `أماكن_دراجات_موقف` / `parking_bicycle_spaces`
- `تنظيف_موقف_ساعة_أسبوع` / `parking_cleaning_hours_week`
- `دهان_خطوط_موقف_متر` / `parking_line_painting_length_m`
- `دهان_خطوط_موقف_لتر` / `parking_line_paint_liters`
- `صيانة_موقف_شهر` / `parking_monthly_maintenance_cost`
- `تأمين_موقف_سنة` / `parking_annual_insurance_cost`
- `نقطة_تعادل_سيارات_موقف_يوم` / `parking_break_even_cars_day`
- `ربح_موقف_شهر` / `parking_monthly_profit`
- `هامش_ربح_موقف` / `parking_profit_margin_percent`
- `متوسط_بقاء_سيارة_موقف_ساعة` / `parking_average_stay_hours`
- `دوران_مكان_موقف_يوم` / `parking_space_turnover_day`
- `نسبة_مخالفات_موقف` / `parking_violations_percent`
- `متوسط_حوادث_موقف_شهر` / `parking_average_incidents_month`
- `إيراد_مكان_موقف_شهر` / `parking_revenue_per_space_month`
- `تكلفة_إنشاء_مكان_موقف` / `parking_construction_cost_per_space`
- `استرداد_إنشاء_موقف_سنة` / `parking_payback_years`
- `طاقة_شحن_سيارات_موقف_يوم` / `parking_ev_charging_energy_kwh_day`
- `متوسط_إشغال_قائمة_موقف` / `parking_average_occupancy_list`
- `وصف_إشغال_موقف` / `parking_describe_occupancy`
- `هل_موقف_شبه_ممتلئ` / `parking_almost_full`

## محطات شحن كهربائي — `stdlib/محطات_شحن_كهربائي.sahl` (42 عربية + 42 إنجليزية)

النطاق: شواحن وجلسات وطاقة وحمل ذروة ومحول ومدى وتكلفة رحلة وانبعاثات وتشغيل محطة شحن. مميزة عن: سيارات عامة وكهرباء عامة وطاقة شمسية وجراجات ومواقف.

```sahl
استورد "stdlib/محطات_شحن_كهربائي.sahl"
اطبع طاقة_جلسة_شحن_كهربائي_كيلوواط_ساعة(50،2)    # 100
اطبع زمن_شحن_كهربائي_ساعة(60،50)    # 1.2
اطبع طاقة_بطارية_شحن_كهربائي_كيلوواط(75،20،80)    # 45
اطبع نسبة_شحن_كهربائي_بعد_طاقة(20،45،75)    # 80
اطبع قدرة_محطة_شحن_كهربائي_كيلوواط(10،50)    # 500
اطبع حمل_ذروة_شحن_كهربائي_كيلوواط(500،70)    # 350
```

**حد صريح:** حسابات طاقة وتشغيل تقديرية على قدرات وأسعار بتدخلها؛ مش تصميم كهربائي ولا اختيار كابلات وحماية، والتركيب والاعتماد للمهندس والجهة المختصة. التيار أحادي/ثلاثي تقريب بمعامل قدرة مفترض واحد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طاقة_جلسة_شحن_كهربائي_كيلوواط_ساعة` / `evcharge_session_energy_kwh`
- `زمن_شحن_كهربائي_ساعة` / `evcharge_charging_hours`
- `طاقة_بطارية_شحن_كهربائي_كيلوواط` / `evcharge_battery_energy_needed_kwh`
- `نسبة_شحن_كهربائي_بعد_طاقة` / `evcharge_charge_percent_after_energy`
- `قدرة_محطة_شحن_كهربائي_كيلوواط` / `evcharge_station_power_kw`
- `حمل_ذروة_شحن_كهربائي_كيلوواط` / `evcharge_peak_load_kw`
- `محول_شحن_كهربائي_كيلوفولت_أمبير` / `evcharge_transformer_kva`
- `تيار_أحادي_شحن_كهربائي_أمبير` / `evcharge_single_phase_current_a`
- `تيار_ثلاثي_شحن_كهربائي_أمبير` / `evcharge_three_phase_current_a`
- `كابلات_محطة_شحن_كهربائي_متر` / `evcharge_station_cables_m`
- `جلسات_شحن_كهربائي_يوم` / `evcharge_sessions_per_day`
- `طاقة_محطة_شحن_كهربائي_يوم` / `evcharge_station_energy_kwh_day`
- `طاقة_محطة_شحن_كهربائي_شهر` / `evcharge_station_energy_kwh_month`
- `إيراد_طاقة_شحن_كهربائي_يوم` / `evcharge_daily_energy_revenue`
- `تكلفة_كهرباء_شحن_كهربائي_يوم` / `evcharge_daily_electricity_cost`
- `ربح_طاقة_شحن_كهربائي_يوم` / `evcharge_daily_energy_profit`
- `إيراد_رسوم_جلسات_شحن_كهربائي_يوم` / `evcharge_daily_session_fees_revenue`
- `إشغال_شاحن_كهربائي_نسبة` / `evcharge_charger_occupancy_percent`
- `انتظار_شحن_كهربائي_دقيقة` / `evcharge_queue_wait_minutes`
- `شواحن_شحن_كهربائي_لازمة` / `evcharge_chargers_needed`
- `شواحن_سريعة_شحن_كهربائي` / `evcharge_fast_chargers_count`
- `شواحن_بطيئة_شحن_كهربائي` / `evcharge_slow_chargers_count`
- `مدى_طاقة_شحن_كهربائي_كم` / `evcharge_range_from_energy_km`
- `طاقة_رحلة_شحن_كهربائي_كيلوواط` / `evcharge_trip_energy_kwh`
- `تكلفة_رحلة_شحن_كهربائي` / `evcharge_trip_charging_cost`
- `توفير_شحن_كهربائي_مقارنة_وقود` / `evcharge_saving_vs_fuel`
- `انبعاثات_طاقة_شحن_كهربائي_كجم` / `evcharge_energy_emissions_kg`
- `خفض_انبعاثات_شحن_كهربائي_كجم` / `evcharge_emissions_reduction_kg`
- `قدرة_ألواح_شمسية_شحن_كهربائي_كيلوواط` / `evcharge_solar_capacity_kw_for_daily_energy`
- `بطارية_تخزين_شحن_كهربائي_كيلوواط_ساعة` / `evcharge_storage_battery_kwh`
- `صيانة_شواحن_شحن_كهربائي_سنة` / `evcharge_annual_chargers_maintenance`
- `متوسط_أعطال_شحن_كهربائي_شهر` / `evcharge_average_faults_month`
- `توافر_شواحن_شحن_كهربائي_نسبة` / `evcharge_chargers_availability_percent`
- `نقطة_تعادل_جلسات_شحن_كهربائي_يوم` / `evcharge_break_even_sessions_day`
- `استرداد_محطة_شحن_كهربائي_سنة` / `evcharge_station_payback_years`
- `مساحة_محطة_شحن_كهربائي_متر` / `evcharge_station_area_m2`
- `إضاءة_محطة_شحن_كهربائي_واط` / `evcharge_station_lighting_w`
- `كاميرات_محطة_شحن_كهربائي` / `evcharge_station_cameras_needed`
- `نسبة_دفع_بطاقة_شحن_كهربائي` / `evcharge_card_payment_percent`
- `متوسط_جلسات_يوم_قائمة_شحن_كهربائي` / `evcharge_average_daily_sessions_list`
- `وصف_إشغال_شحن_كهربائي` / `evcharge_describe_occupancy`
- `هل_توافر_شحن_كهربائي_منخفض` / `evcharge_availability_low`
