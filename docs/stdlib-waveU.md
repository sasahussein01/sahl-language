# موجة U — مكتبة قياسية: اثنا عشر مجالاً جديداً

اثنتا عشرة وحدة جديدة مكتوبة بسهل نفسها في `stdlib/`، بتفتح مجالات
مكنتش موجودة في المكتبة قبل كده. كل وحدة 42 دالة عربية حقيقية
وبديل إنجليزي لكل دالة بنفس النتيجة (504 دوال عربية + 504
بدائل إنجليزية + 48 مساعدة داخلية = 1056 تعريف دالة). كل دالة
عربية وإنجليزية متمرنة فعلياً في درايفرات
`tests/test_waveU_stdlib.py` بنواتج محسوبة مستقلاً ببايثون،
والوحدات الاثنتا عشرة كلها بتتولد Java وبيترجموا فعلياً بـ javac مع
الـ runtime ضد android.jar في نفس الاختبار — نفس الدلالات في
APK. الاستيراد بالمسار زي باقي وحدات `stdlib/`.

فحص الاختبار بيأكد مفيش أي تصادم أسماء بين وحدات المكتبة
كلها، وإن المكتبة عدت 118 وحدة و8385 تعريف دالة بعد الموجة
دي (أعداد دنيا، عشان موجات متوازية ممكن تزود فوقها).
التحقق مفسر وjavac وبناء APK لاستوديو موجة U؛ التشغيل على
Galaxy A72 لسه تجربة صاحبه ومش متأكد هنا.

## مصاعد وسلالم متحركة — `stdlib/مصاعد_وسلالم_متحركة.sahl` (42 عربية + 42 إنجليزية)

النطاق: حمولة وسرعة وزمن رحلة وطاقة وصيانة وسعة مبنى وسلالم متحركة وتكلفة تشغيل. مميزة عن: إنشاءات عامة وكهرباء عامة وإدارة مشاريع.

```sahl
استورد "stdlib/مصاعد_وسلالم_متحركة.sahl"
اطبع حمولة_مصاعد_كجم(10،75)    # 750
اطبع أشخاص_من_حمولة_مصاعد(750،75)    # 10
اطبع زمن_رحلة_مصاعد_ثانية(30،1.5)    # 20
اطبع رحلات_ساعة_مصاعد(20،10)    # 120
اطبع ركاب_ساعة_مصاعد(120،8)    # 960
اطبع ركاب_يوم_مصاعد(960،12)    # 11520
```

**حد صريح:** تقديرات تشغيل وصيانة على أعداد بتدخلها؛ مش تصميم مصعد ولا اعتماد سلامة ولا اختيار حبال أو فرامل، والفحص والترخيص للمختص والجهة المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حمولة_مصاعد_كجم` / `elev_capacity_kg`
- `أشخاص_من_حمولة_مصاعد` / `elev_persons_from_load`
- `زمن_رحلة_مصاعد_ثانية` / `elev_trip_seconds`
- `رحلات_ساعة_مصاعد` / `elev_trips_per_hour`
- `ركاب_ساعة_مصاعد` / `elev_passengers_per_hour`
- `ركاب_يوم_مصاعد` / `elev_passengers_per_day`
- `طاقة_رحلة_مصاعد_كيلوواط_ساعة` / `elev_trip_energy_kwh`
- `طاقة_يوم_مصاعد_كيلوواط_ساعة` / `elev_daily_energy_kwh`
- `تكلفة_طاقة_مصاعد_شهر` / `elev_monthly_energy_cost`
- `مساحة_كابينة_مصاعد_متر` / `elev_cabin_area_m2`
- `حجم_كابينة_مصاعد_متر_مكعب` / `elev_cabin_volume_m3`
- `ارتفاع_بئر_مصاعد_متر` / `elev_shaft_height_m`
- `محيط_بئر_مصاعد_متر` / `elev_shaft_perimeter_m`
- `سرعة_مصاعد_متر_دقيقة` / `elev_speed_m_per_min`
- `مسافة_يوم_مصاعد_كم` / `elev_daily_distance_km`
- `مسافة_شهر_مصاعد_كم` / `elev_monthly_distance_km`
- `زيارات_صيانة_مصاعد_سنة` / `elev_maintenance_visits_year`
- `تكلفة_صيانة_مصاعد_سنة` / `elev_maintenance_cost_year`
- `تكلفة_صيانة_مصاعد_شهر_وحدة` / `elev_maintenance_cost_unit_month`
- `نسبة_توقف_مصاعد` / `elev_downtime_percent`
- `نسبة_جاهزية_مصاعد` / `elev_availability_percent`
- `أعطال_شهر_مصاعد_متوسط` / `elev_faults_per_month`
- `زمن_إصلاح_مصاعد_متوسط_ساعة` / `elev_mean_repair_hours`
- `انتظار_متوسط_مصاعد_ثانية` / `elev_average_wait_seconds`
- `مصاعد_لازمة_مبنى` / `elev_elevators_needed`
- `حمل_حبل_مصاعد_تقريبي_كجم` / `elev_rope_load_kg`
- `وزن_ثقل_موازن_مصاعد_كجم` / `elev_counterweight_kg`
- `قدرة_محرك_مصاعد_تقريبية_كيلوواط` / `elev_motor_power_kw`
- `تيار_محرك_مصاعد_تقريبي_أمبير` / `elev_motor_current_a`
- `سعة_سلم_متحرك_مصاعد_ساعة` / `elev_escalator_capacity_hour`
- `زمن_سلم_متحرك_مصاعد_ثانية` / `elev_escalator_ride_seconds`
- `طاقة_سلم_متحرك_مصاعد_يوم` / `elev_escalator_daily_kwh`
- `درجات_سلم_متحرك_مصاعد` / `elev_escalator_steps`
- `تكلفة_تركيب_مصاعد_طابق` / `elev_install_cost_per_floor`
- `إهلاك_مصاعد_سنة` / `elev_depreciation_year`
- `احتياطي_استبدال_مصاعد_شهر` / `elev_replacement_reserve_month`
- `نقطة_تعادل_صيانة_مصاعد_وحدة` / `elev_maintenance_break_even_units`
- `مخزون_قطع_مصاعد_أيام` / `elev_spare_parts_days`
- `إيراد_خدمة_مصاعد_شهر` / `elev_service_revenue_month`
- `متوسط_رحلات_يوم_قائمة_مصاعد` / `elev_average_daily_trips_list`
- `وصف_سرعة_مصاعد` / `elev_describe_speed`
- `هل_توقف_مصاعد_مرتفع` / `elev_downtime_high`

## تعبئة وتغليف — `stdlib/تعبئة_وتغليف.sahl` (42 عربية + 42 إنجليزية)

النطاق: علب وكرتون وأفلام وملصقات ومنصات وتعبئة خطوط وهالك وتكلفة وحدة وشحن. مميزة عن: تجارة إلكترونية ولوجستيات عامة وطباعة ونشر.

```sahl
استورد "stdlib/تعبئة_وتغليف.sahl"
اطبع حجم_علبة_تغليف_لتر(40،30،20)    # 24
اطبع مساحة_كرتون_علبة_تغليف_متر(40،30،20)    # 0.52
اطبع وزن_كرتون_علبة_تغليف_جرام(0.52،600)    # 312
اطبع علب_في_كرتونة_تغليف(120،2)    # 60
اطبع كرتونات_لازمة_تغليف(10000،24)    # 417
اطبع تكلفة_كرتونات_تغليف(417،18)    # 7506
```

**حد صريح:** حسابات تعبئة على مقاسات وأعداد بتدخلها؛ مش مواصفة مواد ملامسة غذاء ولا اختبار سقوط أو ضغط، والخامة والسمك بمواصفة المورد والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_علبة_تغليف_لتر` / `pack_box_volume_liters`
- `مساحة_كرتون_علبة_تغليف_متر` / `pack_box_cardboard_m2`
- `وزن_كرتون_علبة_تغليف_جرام` / `pack_box_cardboard_grams`
- `علب_في_كرتونة_تغليف` / `pack_units_per_carton`
- `كرتونات_لازمة_تغليف` / `pack_cartons_needed`
- `تكلفة_كرتونات_تغليف` / `pack_cartons_cost`
- `تكلفة_تغليف_وحدة` / `pack_cost_per_unit`
- `ملصقات_لازمة_تغليف` / `pack_labels_needed`
- `لفات_ملصقات_تغليف` / `pack_label_rolls`
- `طول_شريط_لاصق_تغليف_متر` / `pack_tape_length_m`
- `لفات_شريط_تغليف` / `pack_tape_rolls`
- `فيلم_استرتش_منصة_تغليف_متر` / `pack_stretch_film_m`
- `وزن_فيلم_تغليف_كجم` / `pack_film_weight_kg`
- `منصات_لازمة_تغليف` / `pack_pallets_needed`
- `كرتونات_طبقة_منصة_تغليف` / `pack_cartons_per_layer`
- `طبقات_منصة_تغليف` / `pack_pallet_layers`
- `وزن_منصة_محملة_تغليف_كجم` / `pack_loaded_pallet_kg`
- `حجم_شحن_تغليف_متر_مكعب` / `pack_shipment_volume_m3`
- `وزن_حجمي_تغليف_كجم` / `pack_volumetric_weight_kg`
- `سرعة_خط_تعبئة_تغليف_ساعة` / `pack_line_units_per_hour`
- `إنتاج_وردية_تغليف` / `pack_shift_output`
- `إنتاج_شهر_تغليف` / `pack_monthly_output`
- `هالك_تغليف_نسبة` / `pack_waste_percent`
- `وحدات_سليمة_تغليف` / `pack_good_units`
- `خامة_لازمة_مع_هالك_تغليف_كجم` / `pack_material_with_waste_kg`
- `تكلفة_خامة_تغليف` / `pack_material_cost`
- `عمال_خط_تغليف` / `pack_line_workers`
- `تكلفة_عمالة_وحدة_تغليف` / `pack_labor_cost_per_unit`
- `كفاءة_خط_تغليف_نسبة` / `pack_line_efficiency_percent`
- `زمن_توقف_خط_تغليف_دقيقة` / `pack_line_downtime_minutes`
- `مخزون_كرتون_تغليف_أيام` / `pack_cardboard_stock_days`
- `نقطة_طلب_تغليف` / `pack_reorder_point`
- `مساحة_مخزن_تغليف_متر` / `pack_storage_area_m2`
- `إيراد_تعبئة_للغير_تغليف` / `pack_contract_packing_revenue`
- `ربح_تغليف` / `pack_profit`
- `هامش_ربح_تغليف` / `pack_profit_margin`
- `نقطة_تعادل_تغليف_وحدة` / `pack_break_even_units`
- `نسبة_كرتون_معاد_تدويره_تغليف` / `pack_recycled_cardboard_percent`
- `وزن_بلاستيك_وحدة_تغليف_جرام` / `pack_plastic_per_unit_grams`
- `متوسط_وزن_كرتونة_قائمة_تغليف` / `pack_average_carton_weight_list`
- `وصف_هالك_تغليف` / `pack_describe_waste`
- `هل_هالك_تغليف_مرتفع` / `pack_waste_high`

## أحواض سباحة — `stdlib/أحواض_سباحة.sahl` (42 عربية + 42 إنجليزية)

النطاق: حجم ماء وفلترة وكلور وpH وتسخين وتبخر وسعة سباحين وصيانة وتشغيل. مميزة عن: مياه وصرف عامة وضيافة ورياضة عامة.

```sahl
استورد "stdlib/أحواض_سباحة.sahl"
اطبع حجم_مسبح_متر_مكعب(25،12.5،1.8)    # 562.5
اطبع حجم_مسبح_لتر(562.5)    # 562500
اطبع مساحة_سطح_مسبح_متر(25،12.5)    # 312.5
اطبع محيط_مسبح_متر(25،12.5)    # 75
اطبع عمق_متوسط_مسبح_متر(1.2،2.4)    # 1.8
اطبع معدل_تدفق_فلترة_مسبح_متر_ساعة(562.5،6)    # 93.75
```

**حد صريح:** حسابات تشغيل تقديرية على أعداد بتدخلها؛ مش جرعات كيماويات معتمدة ولا سلامة سباحة، والكلور والحمض بتعليمات المنتج والمختص وما يتخلطوش أبداً.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_مسبح_متر_مكعب` / `pool_volume_m3`
- `حجم_مسبح_لتر` / `pool_volume_liters`
- `مساحة_سطح_مسبح_متر` / `pool_surface_area_m2`
- `محيط_مسبح_متر` / `pool_perimeter_m`
- `عمق_متوسط_مسبح_متر` / `pool_average_depth_m`
- `معدل_تدفق_فلترة_مسبح_متر_ساعة` / `pool_filtration_flow_m3h`
- `دورات_فلترة_مسبح_يوم` / `pool_turnovers_per_day`
- `طاقة_مضخة_مسبح_يوم_كيلوواط` / `pool_pump_daily_kwh`
- `تكلفة_كهرباء_مسبح_شهر` / `pool_monthly_electricity_cost`
- `كلور_لازم_مسبح_جرام` / `pool_chlorine_grams`
- `كلور_لازم_مسبح_كجم` / `pool_chlorine_kg`
- `رفع_كلور_مسبح_مجم` / `pool_chlorine_raise_mg_l`
- `مخزون_كلور_مسبح_أيام` / `pool_chlorine_stock_days`
- `ماء_تعويض_تبخر_مسبح_لتر_يوم` / `pool_evaporation_liters_day`
- `ماء_تعويض_مسبح_شهر_متر` / `pool_makeup_water_month_m3`
- `تكلفة_ماء_تعويض_مسبح` / `pool_makeup_water_cost`
- `طاقة_تسخين_مسبح_كيلوواط_ساعة` / `pool_heating_energy_kwh`
- `زمن_تسخين_مسبح_ساعة` / `pool_heating_hours`
- `فقد_حرارة_سطح_مسبح_كيلوواط` / `pool_surface_heat_loss_kw`
- `سعة_سباحين_مسبح` / `pool_swimmer_capacity`
- `حارات_سباحة_مسبح` / `pool_lanes`
- `مسافة_تمرين_مسبح_متر` / `pool_training_distance_m`
- `زمن_تمرين_مسبح_دقيقة` / `pool_training_minutes`
- `سعرات_سباحة_مسبح_تقريبية` / `pool_swim_calories`
- `زوار_يوم_مسبح` / `pool_daily_visitors`
- `إيراد_تذاكر_مسبح_يوم` / `pool_daily_ticket_revenue`
- `إيراد_مسبح_شهر` / `pool_monthly_revenue`
- `تكلفة_تشغيل_مسبح_شهر` / `pool_monthly_operating_cost`
- `ربح_مسبح_شهر` / `pool_monthly_profit`
- `نقطة_تعادل_زوار_مسبح_يوم` / `pool_break_even_visitors_day`
- `منقذين_لازمين_مسبح` / `pool_lifeguards_needed`
- `فحوص_ماء_مسبح_يوم` / `pool_water_tests_day`
- `رمل_فلتر_مسبح_كجم` / `pool_filter_sand_kg`
- `غسيل_عكسي_مسبح_ماء_لتر` / `pool_backwash_water_liters`
- `بلاط_حوض_مسبح_متر` / `pool_tile_area_m2`
- `تكلفة_بلاط_مسبح` / `pool_tile_cost`
- `غطاء_مسبح_مساحة_متر` / `pool_cover_area_m2`
- `توفير_غطاء_مسبح_نسبة` / `pool_cover_saving_percent`
- `نسبة_إشغال_مسبح` / `pool_occupancy_percent`
- `متوسط_زوار_يوم_قائمة_مسبح` / `pool_average_visitors_list`
- `وصف_إشغال_مسبح` / `pool_describe_occupancy`
- `هل_إشغال_مسبح_مرتفع` / `pool_occupancy_high`

## تربية أسماك — `stdlib/تربية_أسماك.sahl` (42 عربية + 42 إنجليزية)

النطاق: أحواض وكثافة وعلف ونمو وأكسجين وماء وحصاد وتكلفة وإيراد مزرعة سمكية. مميزة عن: مصايد صيد وزراعة مائية نباتية ومواشي ودواجن.

```sahl
استورد "stdlib/تربية_أسماك.sahl"
اطبع حجم_حوض_أسماك_متر_مكعب(50،20،1.5)    # 1500
اطبع مساحة_حوض_أسماك_فدان(50،84)    # 1
اطبع أسماك_مخزنة_أسماك(1500،20)    # 30000
اطبع كثافة_أسماك_متر_مكعب(30000،1500)    # 20
اطبع كتلة_حيوية_أسماك_كجم(30000،250)    # 7500
اطبع كتلة_حيوية_متر_أسماك_كجم(7500،1500)    # 5
```

**حد صريح:** حسابات مزرعة تقديرية على معاملات بتدخلها؛ مش وصفة تغذية أو علاج أو جودة ماء، والأكسجين والأمونيا والدواء بقياس ومختص استزراع.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_حوض_أسماك_متر_مكعب` / `fish_pond_volume_m3`
- `مساحة_حوض_أسماك_فدان` / `fish_pond_area_feddan`
- `أسماك_مخزنة_أسماك` / `fish_stocked_count`
- `كثافة_أسماك_متر_مكعب` / `fish_density_per_m3`
- `كتلة_حيوية_أسماك_كجم` / `fish_biomass_kg`
- `كتلة_حيوية_متر_أسماك_كجم` / `fish_biomass_per_m3_kg`
- `علف_يوم_أسماك_كجم` / `fish_daily_feed_kg`
- `علف_شهر_أسماك_كجم` / `fish_monthly_feed_kg`
- `علف_دورة_أسماك_طن` / `fish_cycle_feed_tons`
- `معامل_تحويل_علف_أسماك` / `fish_aquaculture_fcr`
- `زيادة_وزن_سمكة_أسماك_جرام` / `fish_weight_gain_grams`
- `نمو_يوم_أسماك_جرام` / `fish_daily_growth_grams`
- `وزن_متوقع_أسماك_جرام` / `fish_expected_weight_grams`
- `أيام_لوزن_هدف_أسماك` / `fish_days_to_target_weight`
- `نسبة_بقاء_أسماك` / `fish_survival_percent`
- `أسماك_نافقة_أسماك` / `fish_mortality_count`
- `حصاد_أسماك_كجم` / `fish_harvest_kg`
- `حصاد_أسماك_طن` / `fish_harvest_tons`
- `إنتاجية_فدان_أسماك_طن` / `fish_yield_per_feddan_tons`
- `إيراد_حصاد_أسماك` / `fish_harvest_revenue`
- `تكلفة_علف_أسماك` / `fish_feed_cost`
- `تكلفة_زريعة_أسماك` / `fish_fry_cost`
- `تكلفة_كجم_أسماك_منتج` / `fish_cost_per_kg`
- `ربح_دورة_أسماك` / `fish_cycle_profit`
- `هامش_ربح_أسماك` / `fish_profit_margin`
- `نقطة_تعادل_سعر_كجم_أسماك` / `fish_break_even_price_kg`
- `ماء_تبديل_يوم_أسماك_متر` / `fish_daily_exchange_m3`
- `تدفق_ماء_أسماك_لتر_ثانية` / `fish_flow_liters_second`
- `طاقة_تهوية_أسماك_يوم_كيلوواط` / `fish_aeration_daily_kwh`
- `بدالات_لازمة_أسماك` / `fish_aerators_needed`
- `أكسجين_مذاب_كلي_أسماك_كجم` / `fish_dissolved_oxygen_kg`
- `بروتين_علف_أسماك_كجم` / `fish_feed_protein_kg`
- `أكياس_علف_أسماك` / `fish_feed_bags`
- `مخزون_علف_أسماك_أيام` / `fish_feed_stock_days`
- `عمال_مزرعة_أسماك` / `fish_farm_workers`
- `شباك_حصاد_أسماك_متر` / `fish_harvest_net_m`
- `ثلج_نقل_أسماك_كجم` / `fish_transport_ice_kg`
- `صناديق_نقل_أسماك` / `fish_transport_boxes`
- `نسبة_فرز_أسماك_كبيرة` / `fish_large_grade_percent`
- `متوسط_وزن_سمكة_قائمة_أسماك` / `fish_average_weight_list`
- `وصف_بقاء_أسماك` / `fish_describe_survival`
- `هل_نفوق_أسماك_مرتفع` / `fish_mortality_high`

## دهانات وعزل — `stdlib/دهانات_وعزل.sahl` (42 عربية + 42 إنجليزية)

النطاق: مساحات وطبقات وتغطية ومعجون وبرايمر وعزل حراري ومائي وتكلفة مقاول. مميزة عن: إنشاءات عامة وأثاث ونجارة وطاقة شمسية.

```sahl
استورد "stdlib/دهانات_وعزل.sahl"
اطبع مساحة_حائط_دهان_متر(6،3)    # 18
اطبع مساحة_صافية_دهان_متر(18،3)    # 15
اطبع مساحة_غرفة_دهان_متر(5،4،3)    # 74
اطبع دهان_لازم_دهان_لتر(66،2،10)    # 13.2
اطبع دهان_مع_هالك_دهان_لتر(13.2،10)    # 14.52
اطبع عبوات_دهان_لازمة(14.52،9)    # 2
```

**حد صريح:** تقديرات دهان وعزل على تغطية بتدخلها؛ مش مواصفة منتج ولا ضمان عزل، والتجهيز والسمك بتعليمات المصنع والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_حائط_دهان_متر` / `paint_wall_area_m2`
- `مساحة_صافية_دهان_متر` / `paint_net_area_m2`
- `مساحة_غرفة_دهان_متر` / `paint_room_area_m2`
- `دهان_لازم_دهان_لتر` / `paint_needed_liters`
- `دهان_مع_هالك_دهان_لتر` / `paint_with_waste_liters`
- `عبوات_دهان_لازمة` / `paint_coating_cans_needed`
- `تكلفة_عبوات_دهان` / `paint_cans_cost`
- `برايمر_لازم_دهان_لتر` / `paint_primer_liters`
- `معجون_لازم_دهان_كجم` / `paint_putty_kg`
- `أكياس_معجون_دهان` / `paint_putty_bags`
- `سنفرة_لازمة_دهان_ورقة` / `paint_sandpaper_sheets`
- `شريط_لاصق_دهان_متر` / `paint_masking_tape_m`
- `أغطية_حماية_دهان_متر` / `paint_drop_cloth_m2`
- `تكلفة_مصنعية_دهان` / `paint_labor_cost`
- `تكلفة_متر_دهان_شاملة` / `paint_total_cost_per_m2`
- `زمن_دهان_دهان_يوم` / `paint_job_days`
- `عمال_دهان_لازمين` / `paint_workers_needed`
- `تخفيف_دهان_لازم_لتر` / `paint_thinner_liters`
- `سمك_فيلم_جاف_دهان_ميكرون` / `paint_dry_film_microns`
- `تغطية_نظرية_دهان_متر_لتر` / `paint_theoretical_coverage`
- `عزل_مائي_لازم_دهان_كجم` / `paint_waterproofing_kg`
- `لفات_عزل_دهان` / `paint_membrane_rolls`
- `ألواح_عزل_حراري_دهان` / `paint_insulation_boards`
- `حجم_عزل_دهان_متر_مكعب` / `paint_insulation_volume_m3`
- `مقاومة_حرارية_دهان` / `paint_thermal_resistance`
- `انتقال_حرارة_دهان` / `paint_heat_transfer_coefficient`
- `فقد_حرارة_حائط_دهان_واط` / `paint_wall_heat_loss_w`
- `توفير_عزل_دهان_كيلوواط_شهر` / `paint_insulation_saving_kwh_month`
- `استرداد_تكلفة_عزل_دهان_شهر` / `paint_insulation_payback_months`
- `دهان_واجهة_دهان_لتر` / `paint_facade_liters`
- `سقالة_دهان_متر` / `paint_scaffold_m2`
- `تكلفة_سقالة_دهان_يوم` / `paint_scaffold_daily_cost`
- `نسبة_هالك_دهان` / `paint_waste_percent`
- `مخزون_دهان_دهان_أيام` / `paint_stock_days`
- `إيراد_مقاول_دهان` / `paint_contractor_revenue`
- `ربح_مقاولة_دهان` / `paint_job_profit`
- `هامش_ربح_دهان` / `paint_profit_margin`
- `نقطة_تعادل_دهان_متر` / `paint_break_even_m2`
- `نسبة_إنجاز_دهان` / `paint_completion_percent`
- `متوسط_تغطية_قائمة_دهان` / `paint_average_coverage_list`
- `وصف_هالك_دهان` / `paint_describe_waste`
- `هل_هالك_دهان_مرتفع` / `paint_waste_high`

## حدائق وتنسيق مواقع — `stdlib/حدائق_وتنسيق_مواقع.sahl` (42 عربية + 42 إنجليزية)

النطاق: نجيلة وري وتسميد وتقليم وأشجار وممرات وإضاءة حديقة وصيانة موسمية. مميزة عن: زراعة محاصيل وبلديات وتخطيط مدن وغابات وأخشاب.

```sahl
استورد "stdlib/حدائق_وتنسيق_مواقع.sahl"
اطبع مساحة_حديقة_حدائق_متر(30،20)    # 600
اطبع نجيلة_لازمة_حدائق_متر(600،70)    # 420
اطبع لفات_نجيلة_حدائق(420،2)    # 210
اطبع بذور_نجيلة_حدائق_كجم(420،30)    # 12.6
اطبع تربة_سطحية_حدائق_متر_مكعب(420،0.1)    # 42
اطبع سماد_عضوي_حدائق_كجم(420،5)    # 2100
```

**حد صريح:** حسابات تنسيق وصيانة على مقاسات بتدخلها؛ مش تصميم ري أو اختيار نبات لمناخ وتربة، والري والتسميد حسب النبات والتربة والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_حديقة_حدائق_متر` / `garden_area_m2`
- `نجيلة_لازمة_حدائق_متر` / `garden_lawn_needed_m2`
- `لفات_نجيلة_حدائق` / `garden_lawn_rolls`
- `بذور_نجيلة_حدائق_كجم` / `garden_grass_seed_kg`
- `تربة_سطحية_حدائق_متر_مكعب` / `garden_topsoil_m3`
- `سماد_عضوي_حدائق_كجم` / `garden_compost_kg`
- `سماد_كيماوي_حدائق_كجم` / `garden_fertilizer_kg`
- `ماء_ري_حدائق_لتر_يوم` / `garden_irrigation_liters_day`
- `ماء_ري_حدائق_شهر_متر` / `garden_irrigation_month_m3`
- `تكلفة_ري_حدائق_شهر` / `garden_irrigation_cost_month`
- `رشاشات_ري_حدائق` / `garden_sprinklers_needed`
- `طول_خرطوم_تنقيط_حدائق_متر` / `garden_drip_line_m`
- `نقاطات_حدائق_عدد` / `garden_drippers_count`
- `تدفق_تنقيط_حدائق_لتر_ساعة` / `garden_drip_flow_lph`
- `أشجار_حدائق_عدد` / `garden_trees_count`
- `شجيرات_حدائق_عدد` / `garden_shrubs_count`
- `زهور_موسمية_حدائق_عدد` / `garden_seasonal_flowers`
- `مساحة_أحواض_حدائق_متر` / `garden_bed_area_m2`
- `نشارة_حدائق_متر_مكعب` / `garden_mulch_m3`
- `قص_نجيلة_حدائق_شهر` / `garden_mowing_times_month`
- `زمن_قص_حدائق_ساعة` / `garden_mowing_hours`
- `مخلفات_تقليم_حدائق_كجم` / `garden_pruning_waste_kg`
- `ممرات_حدائق_متر` / `garden_path_area_m2`
- `بلاط_ممر_حدائق_عدد` / `garden_path_tiles`
- `حصى_ممر_حدائق_طن` / `garden_path_gravel_tons`
- `سور_نباتي_حدائق_متر` / `garden_hedge_length_m`
- `إضاءة_حدائق_وحدة` / `garden_light_fixtures`
- `طاقة_إضاءة_حدائق_شهر_كيلوواط` / `garden_lighting_kwh_month`
- `برجولة_حدائق_مساحة_متر` / `garden_pergola_area_m2`
- `خشب_برجولة_حدائق_متر` / `garden_pergola_timber_m`
- `تكلفة_تنسيق_حدائق` / `garden_landscaping_cost`
- `صيانة_حدائق_شهر` / `garden_maintenance_month`
- `عمال_صيانة_حدائق` / `garden_maintenance_workers`
- `زيارات_صيانة_حدائق_سنة` / `garden_maintenance_visits_year`
- `نسبة_مساحة_خضراء_حدائق` / `garden_green_percent`
- `ظل_أشجار_حدائق_متر` / `garden_tree_shade_m2`
- `امتصاص_كربون_حدائق_كجم_سنة` / `garden_carbon_kg_year`
- `ربح_شركة_حدائق_شهر` / `garden_company_profit_month`
- `نقطة_تعادل_حدائق_متر` / `garden_break_even_m2`
- `متوسط_ماء_ري_قائمة_حدائق` / `garden_average_irrigation_list`
- `وصف_مساحة_خضراء_حدائق` / `garden_describe_green`
- `هل_ري_حدائق_مرتفع` / `garden_irrigation_high`

## مكافحة آفات — `stdlib/مكافحة_آفات.sahl` (42 عربية + 42 إنجليزية)

النطاق: معالجة مساحات ومبيد مخفف ومصايد وزيارات ومتابعة وقوارض وحشرات وتكلفة عقد. مميزة عن: زراعة وبلديات وصحة عامة.

```sahl
استورد "stdlib/مكافحة_آفات.sahl"
اطبع مساحة_معالجة_آفات_متر(20،15)    # 300
اطبع محلول_رش_آفات_لتر(300،0.05)    # 15
اطبع مبيد_مركز_آفات_مل(15،10)    # 150
اطبع ماء_تخفيف_آفات_لتر(15،150)    # 14.85
اطبع عبوات_مبيد_آفات(150،100)    # 2
اطبع تكلفة_مبيد_آفات(2،650)    # 1300
```

**حد صريح:** حسابات خدمة على تركيز وجرعة بتدخلها؛ مش توصية مبيد أو جرعة، والمبيدات بملصق المنتج والمختص المرخص وبعيد عن الأكل والأطفال والحيوانات.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_معالجة_آفات_متر` / `pest_treatment_area_m2`
- `محلول_رش_آفات_لتر` / `pest_spray_solution_liters`
- `مبيد_مركز_آفات_مل` / `pest_concentrate_ml`
- `ماء_تخفيف_آفات_لتر` / `pest_dilution_water_liters`
- `عبوات_مبيد_آفات` / `pest_concentrate_bottles`
- `تكلفة_مبيد_آفات` / `pest_chemical_cost`
- `زمن_معالجة_آفات_ساعة` / `pest_treatment_hours`
- `فنيين_آفات_لازمين` / `pest_technicians_needed`
- `زيارات_آفات_سنة` / `pest_visits_per_year`
- `تكلفة_عقد_آفات_سنة` / `pest_contract_cost_year`
- `تكلفة_متر_آفات_زيارة` / `pest_cost_per_m2_visit`
- `مصايد_لاصقة_آفات` / `pest_glue_traps`
- `محطات_طعم_آفات` / `pest_bait_stations`
- `طعم_قوارض_آفات_كجم` / `pest_rodent_bait_kg`
- `مصايد_ذباب_آفات` / `pest_fly_traps`
- `لمبات_مصيدة_آفات_سنة` / `pest_trap_lamps_year`
- `نسبة_إصابة_آفات` / `pest_infestation_percent`
- `خفض_إصابة_آفات_نسبة` / `pest_infestation_reduction_percent`
- `حشرات_مصيدة_آفات_متوسط_يوم` / `pest_catch_per_day`
- `عتبة_تدخل_آفات_حشرة_يوم` / `pest_action_threshold`
- `جل_صراصير_آفات_جرام` / `pest_cockroach_gel_grams`
- `أنابيب_جل_آفات` / `pest_gel_tubes`
- `معالجة_نمل_أبيض_آفات_لتر` / `pest_termite_solution_liters`
- `ثقوب_حقن_آفات` / `pest_injection_holes`
- `تبخير_آفات_حجم_متر_مكعب` / `pest_fumigation_volume_m3`
- `زمن_تهوية_آفات_ساعة` / `pest_ventilation_hours`
- `شبك_نوافذ_آفات_متر` / `pest_window_screen_m2`
- `سد_شقوق_آفات_متر` / `pest_crack_sealing_m`
- `مخزون_مبيد_آفات_زيارات` / `pest_chemical_stock_visits`
- `نقطة_طلب_مبيد_آفات_مل` / `pest_reorder_point_ml`
- `إيراد_عقود_آفات_شهر` / `pest_contract_revenue_month`
- `ربح_شركة_آفات_شهر` / `pest_company_profit_month`
- `هامش_ربح_آفات` / `pest_profit_margin`
- `نقطة_تعادل_عقود_آفات` / `pest_break_even_contracts`
- `شكاوى_آفات_نسبة` / `pest_complaint_percent`
- `إعادة_معالجة_آفات_نسبة` / `pest_retreatment_percent`
- `التزام_زيارات_آفات_نسبة` / `pest_visit_compliance_percent`
- `متوسط_زمن_زيارة_آفات_دقيقة` / `pest_average_visit_minutes`
- `تكلفة_فني_زيارة_آفات` / `pest_technician_cost_visit`
- `متوسط_حشرات_مصيدة_قائمة_آفات` / `pest_average_catch_list`
- `وصف_إصابة_آفات` / `pest_describe_infestation`
- `هل_إصابة_آفات_مرتفعة` / `pest_infestation_high`

## ألبان وأجبان — `stdlib/ألبان_وأجبان.sahl` (42 عربية + 42 إنجليزية)

النطاق: استلام لبن وبسترة وجبن وزبادي وقشطة ومصل وتعبئة وتبريد وتكلفة مصنع صغير. مميزة عن: طبخ وضيافة ومواشي ودواجن وصيدلة.

```sahl
استورد "stdlib/ألبان_وأجبان.sahl"
اطبع لبن_يوم_ألبان_لتر(50،20)    # 1000
اطبع لبن_شهر_ألبان_لتر(1000)    # 30000
اطبع وزن_لبن_ألبان_كجم(1000)    # 1030
اطبع دهن_لبن_ألبان_كجم(1030،3.5)    # 36.05
اطبع بروتين_لبن_ألبان_كجم(1030،3.2)    # 32.96
اطبع مواد_صلبة_ألبان_كجم(1030،12.5)    # 128.75
```

**حد صريح:** حسابات إنتاج على نسب بتدخلها؛ مش مواصفة سلامة غذاء ولا بسترة معتمدة، والحرارة والزمن والبادئ بمواصفة المنتج والمختص والجهة الرقابية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `لبن_يوم_ألبان_لتر` / `dairy_milk_per_day_liters`
- `لبن_شهر_ألبان_لتر` / `dairy_milk_per_month_liters`
- `وزن_لبن_ألبان_كجم` / `dairy_milk_weight_kg`
- `دهن_لبن_ألبان_كجم` / `dairy_milk_fat_kg`
- `بروتين_لبن_ألبان_كجم` / `dairy_milk_protein_kg`
- `مواد_صلبة_ألبان_كجم` / `dairy_total_solids_kg`
- `جبن_منتج_ألبان_كجم` / `dairy_cheese_output_kg`
- `لبن_لجبن_ألبان_لتر` / `dairy_milk_for_cheese_liters`
- `مصل_جبن_ألبان_لتر` / `dairy_whey_liters`
- `منفحة_ألبان_مل` / `dairy_rennet_ml`
- `ملح_جبن_ألبان_كجم` / `dairy_cheese_salt_kg`
- `زبادي_منتج_ألبان_كجم` / `dairy_yogurt_output_kg`
- `علب_زبادي_ألبان` / `dairy_yogurt_cups`
- `بادئ_زبادي_ألبان_جرام` / `dairy_yogurt_starter_grams`
- `قشطة_ألبان_كجم` / `dairy_cream_kg`
- `زبدة_ألبان_كجم` / `dairy_butter_kg`
- `سمن_ألبان_كجم` / `dairy_ghee_kg`
- `لبن_مبستر_ألبان_لتر_ساعة` / `dairy_pasteurizer_lph`
- `طاقة_بسترة_ألبان_كيلوواط_ساعة` / `dairy_pasteurization_kwh`
- `تبريد_لبن_ألبان_كيلوواط_ساعة` / `dairy_cooling_kwh`
- `خزان_تبريد_ألبان_لازم_لتر` / `dairy_cooling_tank_liters`
- `زجاجات_لبن_ألبان` / `dairy_milk_bottles`
- `أكياس_لبن_ألبان` / `dairy_milk_bags`
- `عبوات_جبن_ألبان` / `dairy_cheese_packs`
- `هالك_إنتاج_ألبان_نسبة` / `dairy_production_waste_percent`
- `منتج_صافي_ألبان_كجم` / `dairy_net_output_kg`
- `تكلفة_لبن_خام_ألبان` / `dairy_raw_milk_cost`
- `تكلفة_كجم_جبن_ألبان` / `dairy_cheese_cost_per_kg`
- `إيراد_جبن_ألبان` / `dairy_cheese_revenue`
- `ربح_يوم_ألبان` / `dairy_daily_profit`
- `هامش_ربح_ألبان` / `dairy_profit_margin`
- `نقطة_تعادل_لبن_ألبان_لتر` / `dairy_break_even_milk_liters`
- `عمال_مصنع_ألبان` / `dairy_factory_workers`
- `سيارات_توزيع_ألبان` / `dairy_delivery_vehicles`
- `ثلج_توزيع_ألبان_كجم` / `dairy_delivery_ice_kg`
- `مخزون_عبوات_ألبان_أيام` / `dairy_packaging_stock_days`
- `نسبة_لبن_مرفوض_ألبان` / `dairy_rejected_milk_percent`
- `حموضة_تقريبية_ألبان_نسبة` / `dairy_acidity_percent`
- `كثافة_لبن_ألبان` / `dairy_milk_density`
- `متوسط_لبن_يوم_قائمة_ألبان` / `dairy_average_milk_list`
- `وصف_عائد_جبن_ألبان` / `dairy_describe_yield`
- `هل_هالك_ألبان_مرتفع` / `dairy_waste_high`

## صابون ومنظفات — `stdlib/صابون_ومنظفات.sahl` (42 عربية + 42 إنجليزية)

النطاق: خلطات صابون صلب وسائل ومنظف غسيل ومطهر أسطح وتعبئة وتكلفة مصنع صغير. مميزة عن: صناعة عطور وحلاقة وتجميل وكيمياء عامة.

```sahl
استورد "stdlib/صابون_ومنظفات.sahl"
اطبع دفعة_صابون_كجم(70،20،10)    # 100
اطبع زيوت_دفعة_صابون_كجم(100،70)    # 70
اطبع صودا_كاوية_صابون_كجم(70،0.14)    # 9.8
اطبع ماء_خلطة_صابون_كجم(70،38)    # 26.6
اطبع خصم_صودا_صابون_كجم(9.8،5)    # 9.31
اطبع عطر_صابون_جرام(100،2)    # 2000
```

**حد صريح:** حسابات خلط على نسب بتدخلها؛ مش تركيبة معتمدة ولا ادعاء تعقيم، والصودا الكاوية والمطهرات بملصق السلامة والمختص واختبار pH قبل البيع.

الدوال العربية كلها وبدائلها الإنجليزية:

- `دفعة_صابون_كجم` / `soap_batch_kg`
- `زيوت_دفعة_صابون_كجم` / `soap_oils_kg`
- `صودا_كاوية_صابون_كجم` / `soap_caustic_soda_kg`
- `ماء_خلطة_صابون_كجم` / `soap_mix_water_kg`
- `خصم_صودا_صابون_كجم` / `soap_superfat_discount_kg`
- `عطر_صابون_جرام` / `soap_fragrance_grams`
- `لون_صابون_جرام` / `soap_colorant_grams`
- `قوالب_صابون_لازمة` / `soap_molds_needed`
- `قطع_صابون_دفعة` / `soap_bars_per_batch`
- `وزن_صابون_بعد_تجفيف_كجم` / `soap_cured_weight_kg`
- `قطع_صابون_صافية` / `soap_net_bars`
- `تكلفة_دفعة_صابون` / `soap_batch_cost`
- `تكلفة_قطعة_صابون` / `soap_cost_per_bar`
- `سعر_بيع_قطعة_صابون` / `soap_bar_selling_price`
- `إيراد_دفعة_صابون` / `soap_batch_revenue`
- `ربح_دفعة_صابون` / `soap_batch_profit`
- `صابون_سائل_دفعة_لتر` / `soap_liquid_batch_liters`
- `مادة_فعالة_صابون_كجم` / `soap_active_matter_kg`
- `ملح_تغليظ_صابون_كجم` / `soap_thickening_salt_kg`
- `زجاجات_صابون_سائل` / `soap_liquid_bottles`
- `منظف_غسيل_بودرة_دفعة_كجم` / `soap_detergent_powder_kg`
- `أكياس_منظف_صابون` / `soap_detergent_bags`
- `جرعة_غسلة_صابون_جرام` / `soap_wash_dose_grams`
- `غسلات_كيس_صابون` / `soap_washes_per_bag`
- `مطهر_أسطح_صابون_لتر` / `soap_surface_cleaner_liters`
- `كلور_مخفف_صابون_لتر` / `soap_diluted_bleach_liters`
- `تركيز_بعد_تخفيف_صابون_نسبة` / `soap_diluted_concentration_percent`
- `عبوات_مطهر_صابون` / `soap_cleaner_bottles`
- `ملصقات_صابون_لازمة` / `soap_labels_needed`
- `كراتين_صابون_لازمة` / `soap_cartons_needed`
- `إنتاج_يوم_صابون_قطعة` / `soap_daily_bars`
- `إنتاج_شهر_صابون_قطعة` / `soap_monthly_bars`
- `عمال_مصنع_صابون` / `soap_factory_workers`
- `مخزون_زيوت_صابون_أيام` / `soap_oil_stock_days`
- `نقطة_طلب_زيوت_صابون_كجم` / `soap_oil_reorder_kg`
- `نسبة_هالك_صابون` / `soap_waste_percent`
- `هامش_ربح_صابون` / `soap_profit_margin`
- `نقطة_تعادل_صابون_قطعة` / `soap_break_even_bars`
- `زمن_تجفيف_صابون_يوم_متبقي` / `soap_curing_days_left`
- `متوسط_إنتاج_يوم_قائمة_صابون` / `soap_average_daily_bars_list`
- `وصف_هامش_صابون` / `soap_describe_margin`
- `هل_هالك_صابون_مرتفع` / `soap_waste_high`

## خرسانة جاهزة — `stdlib/خرسانة_جاهزة.sahl` (42 عربية + 42 إنجليزية)

النطاق: حجوم صب وخلطة وأسمنت ورمل وزلط وماء وخلاطات ومضخة واختبارات وتكلفة متر. مميزة عن: إنشاءات عامة ولحام ومعادن وبلديات.

```sahl
استورد "stdlib/خرسانة_جاهزة.sahl"
اطبع حجم_صب_خرسانة_متر_مكعب(20،10،0.25)    # 50
اطبع حجم_قواعد_خرسانة_متر(16،2.5)    # 40
اطبع حجم_أعمدة_خرسانة_متر(12،0.3،0.6،3.2)    # 6.91
اطبع حجم_كمرات_خرسانة_متر(80،0.25،0.6)    # 12
اطبع خرسانة_مع_هالك_خرسانة_متر(50،5)    # 52.5
اطبع أسمنت_لازم_خرسانة_كجم(52.5،350)    # 18375
```

**حد صريح:** تقديرات كميات على نسب خلطة بتدخلها؛ مش تصميم خلطة ولا اعتماد مقاومة، والخلطة والاختبار والمقاومة بمواصفة المشروع والمعمل.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_صب_خرسانة_متر_مكعب` / `conc_pour_volume_m3`
- `حجم_قواعد_خرسانة_متر` / `conc_footings_volume_m3`
- `حجم_أعمدة_خرسانة_متر` / `conc_columns_volume_m3`
- `حجم_كمرات_خرسانة_متر` / `conc_beams_volume_m3`
- `خرسانة_مع_هالك_خرسانة_متر` / `conc_with_waste_m3`
- `أسمنت_لازم_خرسانة_كجم` / `conc_cement_kg`
- `شكاير_أسمنت_خرسانة` / `conc_cement_bags`
- `رمل_لازم_خرسانة_متر` / `conc_sand_m3`
- `زلط_لازم_خرسانة_متر` / `conc_aggregate_m3`
- `ماء_خلطة_خرسانة_جاهزة_لتر` / `conc_mix_water_liters`
- `إضافات_خرسانة_لتر` / `conc_admixture_liters`
- `وزن_خرسانة_خرسانة_طن` / `conc_concrete_weight_tons`
- `خلاطات_لازمة_خرسانة` / `conc_mixer_trucks`
- `رحلات_خلاطة_خرسانة_يوم` / `conc_mixer_trips_day`
- `زمن_صب_خرسانة_ساعة` / `conc_pour_hours`
- `معدل_مضخة_خرسانة_متر_ساعة` / `conc_pump_rate_m3h`
- `طول_خط_مضخة_خرسانة_متر` / `conc_pump_line_m`
- `حديد_تسليح_خرسانة_كجم` / `conc_rebar_kg`
- `حديد_تسليح_خرسانة_طن` / `conc_rebar_tons`
- `أسياخ_حديد_خرسانة` / `conc_rebar_bars`
- `سلك_رباط_خرسانة_كجم` / `conc_tie_wire_kg`
- `شدات_خشبية_خرسانة_متر` / `conc_formwork_m2`
- `تكلفة_شدات_خرسانة` / `conc_formwork_cost`
- `تكلفة_متر_خرسانة_جاهزة` / `conc_ready_mix_cost_per_m3`
- `تكلفة_صب_خرسانة_كلية` / `conc_total_pour_cost`
- `تكلفة_عنصر_خرسانة_متر_مسطح` / `conc_cost_per_floor_m2`
- `مكعبات_اختبار_خرسانة` / `conc_test_cubes`
- `متوسط_مقاومة_خرسانة` / `conc_average_strength`
- `نسبة_مقاومة_خرسانة_هدف` / `conc_strength_of_target_percent`
- `زمن_شك_ابتدائي_خرسانة_دقيقة` / `conc_initial_set_minutes`
- `معالجة_خرسانة_ماء_لتر_يوم` / `conc_curing_water_liters_day`
- `معالجة_خرسانة_أيام_ماء_متر` / `conc_curing_water_m3`
- `خيش_معالجة_خرسانة_متر` / `conc_curing_burlap_m2`
- `عمال_صب_خرسانة` / `conc_pour_workers`
- `إنتاج_محطة_خرسانة_يوم_متر` / `conc_plant_daily_output_m3`
- `إنتاج_محطة_خرسانة_شهر_متر` / `conc_plant_monthly_output_m3`
- `إيراد_محطة_خرسانة_شهر` / `conc_plant_monthly_revenue`
- `ربح_محطة_خرسانة_شهر` / `conc_plant_monthly_profit`
- `نقطة_تعادل_محطة_خرسانة_متر` / `conc_plant_break_even_m3`
- `متوسط_حجم_صب_قائمة_خرسانة` / `conc_average_pour_list`
- `وصف_مقاومة_خرسانة` / `conc_describe_strength`
- `هل_هالك_خرسانة_مرتفع` / `conc_waste_high`

## أسفلت ورصف — `stdlib/أسفلت_ورصف.sahl` (42 عربية + 42 إنجليزية)

النطاق: طبقات رصف وخلطة أسفلتية وبيتومين وركام ودمك ودهان علامات وتكلفة طريق. مميزة عن: إنشاءات عامة وبلديات وتخطيط مدن وسيارات.

```sahl
استورد "stdlib/أسفلت_ورصف.sahl"
اطبع مساحة_رصف_أسفلت_متر(1000،7.5)    # 7500
اطبع حجم_طبقة_أسفلت_متر_مكعب(7500،0.06)    # 450
اطبع وزن_خلطة_أسفلت_طن(450،2.35)    # 1057.5
اطبع خلطة_مع_هالك_أسفلت_طن(1057.5،3)    # 1089.22
اطبع بيتومين_لازم_أسفلت_طن(1089.23،5)    # 54.46
اطبع ركام_لازم_أسفلت_طن(1089.23،5)    # 1034.77
```

**حد صريح:** تقديرات كميات رصف على سمك وكثافة بتدخلها؛ مش تصميم رصف ولا مواصفة خلطة، والسمك والدمك والاختبار بمواصفة الطريق والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_رصف_أسفلت_متر` / `asphalt_paving_area_m2`
- `حجم_طبقة_أسفلت_متر_مكعب` / `asphalt_layer_volume_m3`
- `وزن_خلطة_أسفلت_طن` / `asphalt_mix_tons`
- `خلطة_مع_هالك_أسفلت_طن` / `asphalt_mix_with_waste_tons`
- `بيتومين_لازم_أسفلت_طن` / `asphalt_bitumen_tons`
- `ركام_لازم_أسفلت_طن` / `asphalt_aggregate_tons`
- `رمل_خلطة_أسفلت_طن` / `asphalt_mix_sand_tons`
- `بودرة_حجر_أسفلت_طن` / `asphalt_filler_tons`
- `قلابات_خلطة_أسفلت` / `asphalt_truck_loads`
- `معدل_فرش_أسفلت_طن_ساعة` / `asphalt_paving_rate_tph`
- `طول_رصف_يوم_أسفلت_متر` / `asphalt_daily_length_m`
- `أيام_رصف_أسفلت` / `asphalt_paving_days`
- `دمك_أسفلت_مرور_هراس` / `asphalt_roller_passes`
- `كثافة_دمك_أسفلت_نسبة` / `asphalt_compaction_percent`
- `سمك_فعلي_أسفلت_مم` / `asphalt_actual_thickness_mm`
- `فرق_سمك_أسفلت_مم` / `asphalt_thickness_difference_mm`
- `طبقة_لاصقة_أسفلت_لتر` / `asphalt_tack_coat_liters`
- `طبقة_تشريب_أسفلت_لتر` / `asphalt_prime_coat_liters`
- `أساس_حصوي_أسفلت_متر_مكعب` / `asphalt_base_course_m3`
- `أساس_حصوي_أسفلت_طن` / `asphalt_base_course_tons`
- `حفر_طريق_أسفلت_متر_مكعب` / `asphalt_road_excavation_m3`
- `ردم_طريق_أسفلت_متر_مكعب` / `asphalt_road_fill_m3`
- `بردورات_أسفلت_متر_طولي` / `asphalt_curb_length_m`
- `قطع_بردورة_أسفلت` / `asphalt_curb_pieces`
- `دهان_علامات_أسفلت_لتر` / `asphalt_marking_paint_liters`
- `مساحة_علامات_أسفلت_متر` / `asphalt_marking_area_m2`
- `مطبات_أسفلت_عدد` / `asphalt_speed_bumps`
- `حفر_ترقيع_أسفلت_طن` / `asphalt_patch_tons`
- `تكلفة_طن_خلطة_أسفلت` / `asphalt_mix_cost_per_ton`
- `تكلفة_رصف_أسفلت_كلية` / `asphalt_total_paving_cost`
- `تكلفة_متر_رصف_أسفلت` / `asphalt_cost_per_m2`
- `تكلفة_كم_طريق_أسفلت` / `asphalt_cost_per_km`
- `إنتاج_محطة_أسفلت_يوم_طن` / `asphalt_plant_daily_tons`
- `إنتاج_محطة_أسفلت_شهر_طن` / `asphalt_plant_monthly_tons`
- `وقود_محطة_أسفلت_لتر_يوم` / `asphalt_plant_fuel_liters_day`
- `إيراد_محطة_أسفلت_شهر` / `asphalt_plant_monthly_revenue`
- `ربح_محطة_أسفلت_شهر` / `asphalt_plant_monthly_profit`
- `نقطة_تعادل_محطة_أسفلت_طن` / `asphalt_plant_break_even_tons`
- `عمال_رصف_أسفلت` / `asphalt_paving_workers`
- `متوسط_سمك_قائمة_أسفلت` / `asphalt_average_thickness_list`
- `وصف_دمك_أسفلت` / `asphalt_describe_compaction`
- `هل_دمك_أسفلت_منخفض` / `asphalt_compaction_low`

## كاميرات مراقبة — `stdlib/كاميرات_مراقبة.sahl` (42 عربية + 42 إنجليزية)

النطاق: تغطية عدسات وتخزين تسجيل وباندويدث وطاقة POE وأسلاك وتركيب وصيانة أنظمة. مميزة عن: أمن سيبراني واتصالات لاسلكية وشبكات عامة.

```sahl
استورد "stdlib/كاميرات_مراقبة.sahl"
اطبع كاميرات_لازمة_كاميرات(1000،120)    # 9
اطبع زاوية_تغطية_كاميرات_درجة(20،20)    # 53.13
اطبع عرض_مشهد_كاميرات_متر(20،53.13)    # 20
اطبع بكسل_متر_كاميرات(1920،20)    # 96
اطبع مسافة_تعرف_كاميرات_متر(1920،53.13،125)    # 15.36
اطبع تخزين_كاميرا_كاميرات_جيجا_يوم(4)    # 43.2
```

**حد صريح:** حسابات تركيب وتخزين على بت ريت بتدخله؛ مش تصميم أمني ولا ضمان تعرف على وجوه، والخصوصية والترخيص ومواضع الكاميرات بمسؤولية صاحب النظام والقانون.

الدوال العربية كلها وبدائلها الإنجليزية:

- `كاميرات_لازمة_كاميرات` / `cctv_cameras_needed`
- `زاوية_تغطية_كاميرات_درجة` / `cctv_coverage_angle_degrees`
- `عرض_مشهد_كاميرات_متر` / `cctv_scene_width_m`
- `بكسل_متر_كاميرات` / `cctv_pixels_per_meter`
- `مسافة_تعرف_كاميرات_متر` / `cctv_recognition_distance_m`
- `تخزين_كاميرا_كاميرات_جيجا_يوم` / `cctv_storage_gb_camera_day`
- `تخزين_نظام_كاميرات_تيرا` / `cctv_system_storage_tb`
- `أيام_احتفاظ_كاميرات` / `cctv_retention_days`
- `أقراص_تخزين_كاميرات` / `cctv_storage_drives`
- `باندويدث_نظام_كاميرات_ميجا` / `cctv_system_bandwidth_mbps`
- `باندويدث_مع_احتياطي_كاميرات_ميجا` / `cctv_bandwidth_with_headroom_mbps`
- `رفع_سحابي_كاميرات_جيجا_شهر` / `cctv_cloud_upload_gb_month`
- `طاقة_كاميرات_واط` / `cctv_cameras_power_w`
- `قدرة_سويتش_كاميرات_واط` / `cctv_switch_power_w`
- `منافذ_سويتش_كاميرات` / `cctv_switch_ports`
- `سويتشات_كاميرات_لازمة` / `cctv_switches_needed`
- `طول_كابل_كاميرات_متر` / `cctv_cable_length_m`
- `لفات_كابل_كاميرات` / `cctv_cable_boxes`
- `هبوط_جهد_كاميرات_فولت` / `cctv_voltage_drop_v`
- `بطارية_احتياطية_كاميرات_واط_ساعة` / `cctv_backup_battery_wh`
- `بطاريات_كاميرات_لازمة` / `cctv_batteries_needed`
- `طاقة_نظام_كاميرات_شهر_كيلوواط` / `cctv_system_kwh_month`
- `تكلفة_كهرباء_كاميرات_شهر` / `cctv_electricity_cost_month`
- `تكلفة_كاميرات_كلية` / `cctv_cameras_cost`
- `تكلفة_تركيب_كاميرات` / `cctv_installation_cost`
- `تكلفة_نظام_كاميرات_شاملة` / `cctv_total_system_cost`
- `تكلفة_نقطة_كاميرات` / `cctv_cost_per_point`
- `صيانة_كاميرات_سنة` / `cctv_maintenance_year`
- `زيارات_صيانة_كاميرات_سنة` / `cctv_maintenance_visits_year`
- `نسبة_كاميرات_شغالة_كاميرات` / `cctv_cameras_online_percent`
- `زمن_توقف_كاميرات_ساعة_شهر` / `cctv_downtime_hours_month`
- `مساحة_مراقبة_كاميرات_متر` / `cctv_monitored_area_m2`
- `نسبة_تغطية_كاميرات` / `cctv_coverage_percent`
- `شاشات_عرض_كاميرات` / `cctv_monitor_screens`
- `مسجل_قنوات_كاميرات` / `cctv_recorder_channels`
- `إيراد_تركيب_كاميرات_شهر` / `cctv_installation_revenue_month`
- `ربح_شركة_كاميرات_شهر` / `cctv_company_profit_month`
- `هامش_ربح_كاميرات` / `cctv_profit_margin`
- `نقطة_تعادل_أنظمة_كاميرات` / `cctv_break_even_systems`
- `متوسط_بت_ريت_قائمة_كاميرات` / `cctv_average_bitrate_list`
- `وصف_تغطية_كاميرات` / `cctv_describe_coverage`
- `هل_تغطية_كاميرات_ضعيفة` / `cctv_coverage_weak`
