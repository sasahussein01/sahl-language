# مكتبة موجة AA — 24 مجالاً مميزاً جديداً

موجة AA بتضيف **24 وحدة مكتبة قياسية** في مجالات ماكانتش موجودة:
زلازل وبراكين، أرصاد جوية، علم محيطات، طب بيطري، علاج طبيعي،
تغذية وصحة غذاء، علم نفس وقياس نفسي، إسعافات أولية، طاقة رياح،
بطاريات ومركبات كهربائية، دراجات هوائية، جسور وأنفاق، سدود وخزانات،
إعادة تدوير ونفايات، سلامة غذاء، بودكاست وبث، واقع ممتد، سلسلة كتل،
إتاحة رقمية، ترجمة وتوطين، تنظيم فعاليات، جمارك وتجارة دولية،
مساحة وخرائط، إلكترونيات وأنظمة مدمجة.

كل وحدة فيها **30 دالة عربية + 30 بديلاً إنجليزياً** بنفس النتيجة،
يعني **720 دالة عربية و720 بديلاً إنجليزياً** (1440 تعريفاً، غير
120 دالة مساعدة تقريب وحراسة حدود). كل دالة عربية وإنجليزية
متمرنة في `tests/test_waveAA_stdlib.py` بنواتج محسوبة مستقلاً،
و120 برنامج إثبات في `examples/programs-waveAA/` بيغطوا الدوال
العربية ال720 كلها، وتطبيق إثبات `examples/waveAA-studio`.

**بصراحة:** التحقق مفسر وتوليد Java وترجمة javac وبناء APK وتدقيقه؛
التشغيل على Galaxy A72 لسه تجربة صاحبه، ومفيش ادعاء إنه اتجرب
على الهاتف. الحسابات تقديرية/تعليمية على أعداد بتدخلها، وحد كل
مجال مكتوب تحت اسمه — مش بديل عن مختص ولا جهة رسمية.

## زلازل وبراكين — `stdlib/زلازل_وبراكين.sahl` (30 عربية + 30 إنجليزية)

النطاق: مقدار وطاقة ومسافة مركز وموجات وفوالق واحتمال عودة وحجم مخروط بركاني ورماد ولافا ومحطات رصد. مميزة عن: جيولوجيا عامة وفلك ومناخ؛ هنا قياس الزلزال والبركان نفسه.

```sahl
استورد "stdlib/زلازل_وبراكين.sahl"
اطبع مقدار_زلزال_من_سعة_وزمن_زلازل(10، 10)    # 3.79
اطبع طاقة_زلزال_تيراجول_زلازل(6)    # 63.1
اطبع نسبة_طاقة_مقدارين_زلازل(2)    # 1000
اطبع نسبة_سعة_مقدارين_زلازل(2)    # 100
اطبع مسافة_مركز_زلازل_كم(10)    # 80
اطبع زمن_وصول_موجة_زلازل_ثانية(80، 8)    # 10
```

**حد صريح:** حسابات تعليمية على أعداد بتدخلها؛ مش إنذار مبكر ولا توقع زلازل ولا تقييم خطر رسمي، والسلامة بتعليمات الجهات المختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مقدار_زلزال_من_سعة_وزمن_زلازل` / `seis_magnitude_from_amplitude_time`
- `طاقة_زلزال_تيراجول_زلازل` / `seis_energy_terajoules`
- `نسبة_طاقة_مقدارين_زلازل` / `seis_energy_ratio`
- `نسبة_سعة_مقدارين_زلازل` / `seis_amplitude_ratio`
- `مسافة_مركز_زلازل_كم` / `seis_epicenter_distance_km`
- `زمن_وصول_موجة_زلازل_ثانية` / `seis_wave_arrival_seconds`
- `عمق_بؤرة_زلازل_كم` / `seis_hypocenter_depth_km`
- `مسافة_مائلة_بؤرة_زلازل_كم` / `seis_hypocentral_distance_km`
- `تردد_موجة_زلازل_هرتز` / `seis_wave_frequency_hz`
- `طول_موجة_زلازل_متر` / `seis_wavelength_m`
- `سرعة_موجة_زلازل_متر_ثانية` / `seis_wave_speed_mps`
- `إزاحة_فالق_سنوية_مم_زلازل` / `seis_fault_slip_mm_year`
- `زمن_عودة_زلازل_سنة` / `seis_return_period_years`
- `احتمال_حدث_زلازل_نسبة` / `seis_event_probability_percent`
- `عدد_أحداث_متوقع_زلازل` / `seis_expected_events`
- `نسبة_أحداث_قوية_زلازل` / `seis_strong_events_percent`
- `حجم_مخروط_بركان_كم_مكعب_زلازل` / `seis_volcano_cone_volume_km3`
- `مساحة_قاعدة_بركان_كم_مربع_زلازل` / `seis_volcano_base_area_km2`
- `ميل_جانب_بركان_نسبة_زلازل` / `seis_volcano_slope_percent`
- `حجم_لافا_زلازل_متر_مكعب` / `seis_lava_volume_m3`
- `تدفق_لافا_زلازل_متر_مكعب_ثانية` / `seis_lava_flow_m3s`
- `سمك_رماد_متوسط_زلازل_مم` / `seis_average_ash_thickness_mm`
- `سرعة_سحابة_رماد_زلازل_كم_ساعة` / `seis_ash_cloud_speed_kmh`
- `محطات_رصد_لازمة_زلازل` / `seis_stations_needed`
- `نسبة_محطات_عاملة_زلازل` / `seis_stations_online_percent`
- `بيانات_محطة_زلازل_ميجا_يوم` / `seis_station_data_mb_day`
- `زمن_إنذار_تقريبي_زلازل_ثانية` / `seis_warning_time_seconds`
- `متوسط_مقدار_قائمة_زلازل` / `seis_average_magnitude_list`
- `وصف_مقدار_زلازل` / `seis_describe_magnitude`
- `هل_مقدار_زلازل_مرتفع` / `seis_magnitude_high`

## أرصاد جوية — `stdlib/أرصاد_جوية.sahl` (30 عربية + 30 إنجليزية)

النطاق: نقطة ندى ورطوبة وحرارة محسوسة وضغط ورياح ومطر وتبخر وسحاب ورؤية وبرق. مميزة عن: مناخ عام وطاقة شمسية؛ هنا قياسات الطقس اليومية وحساباتها.

```sahl
استورد "stdlib/أرصاد_جوية.sahl"
اطبع نقطة_ندى_أرصاد_درجة(30، 60)    # 22
اطبع رطوبة_من_ندى_أرصاد_نسبة(30، 22)    # 60
اطبع فرق_حرارة_ندى_أرصاد_درجة(30، 22)    # 8
اطبع حرارة_محسوسة_تقريبية_أرصاد(35، 70، 10)    # 35.4
اطبع برودة_رياح_تقريبية_أرصاد(5، 25)    # -1
اطبع حرارة_فهرنهايت_أرصاد(30)    # 86
```

**حد صريح:** حسابات تقريبية من قياسات بتدخلها؛ مش نشرة رسمية ولا تنبؤ، والتحذيرات من هيئة الأرصاد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `نقطة_ندى_أرصاد_درجة` / `meteo_dew_point_c`
- `رطوبة_من_ندى_أرصاد_نسبة` / `meteo_humidity_from_dewpoint_percent`
- `فرق_حرارة_ندى_أرصاد_درجة` / `meteo_dewpoint_spread_c`
- `حرارة_محسوسة_تقريبية_أرصاد` / `meteo_feels_like_c`
- `برودة_رياح_تقريبية_أرصاد` / `meteo_wind_chill_c`
- `حرارة_فهرنهايت_أرصاد` / `meteo_celsius_to_fahrenheit`
- `حرارة_مئوية_من_فهرنهايت_أرصاد` / `meteo_fahrenheit_to_celsius`
- `حرارة_كلفن_أرصاد` / `meteo_celsius_to_kelvin`
- `ضغط_مستوى_بحر_تقريبي_أرصاد` / `meteo_sea_level_pressure_hpa`
- `ارتفاع_من_ضغط_تقريبي_أرصاد_متر` / `meteo_altitude_from_pressure_m`
- `سرعة_رياح_عقدة_أرصاد` / `meteo_wind_kmh_to_knots`
- `سرعة_رياح_كم_من_عقدة_أرصاد` / `meteo_wind_knots_to_kmh`
- `سرعة_رياح_متر_ثانية_أرصاد` / `meteo_wind_kmh_to_mps`
- `هبة_رياح_نسبة_أرصاد` / `meteo_gust_factor_percent`
- `مطر_حجم_أرصاد_لتر_متر` / `meteo_rain_liters_per_m2`
- `حجم_مطر_سطح_أرصاد_لتر` / `meteo_rain_volume_liters`
- `معدل_مطر_أرصاد_مم_ساعة` / `meteo_rain_rate_mm_hour`
- `تبخر_يومي_تقريبي_أرصاد_مم` / `meteo_daily_evaporation_mm`
- `قاعدة_سحاب_تقريبية_أرصاد_متر` / `meteo_cloud_base_m`
- `رؤية_من_ضباب_تقريبية_أرصاد_كم` / `meteo_visibility_km`
- `مسافة_برق_أرصاد_كم` / `meteo_lightning_distance_km`
- `زمن_رعد_أرصاد_ثانية` / `meteo_thunder_delay_seconds`
- `مدى_حرارة_يومي_أرصاد_درجة` / `meteo_daily_temperature_range_c`
- `متوسط_حرارة_يوم_أرصاد_درجة` / `meteo_daily_mean_temperature_c`
- `درجات_نمو_أرصاد_يوم` / `meteo_growing_degree_days`
- `ساعات_شمس_نسبة_أرصاد` / `meteo_sunshine_percent`
- `مؤشر_جفاف_تقريبي_أرصاد` / `meteo_aridity_index`
- `متوسط_حرارة_قائمة_أرصاد` / `meteo_average_temperature_list`
- `وصف_حرارة_أرصاد` / `meteo_describe_temperature`
- `هل_رطوبة_أرصاد_مرتفعة` / `meteo_humidity_high`

## علم محيطات — `stdlib/علم_محيطات.sahl` (30 عربية + 30 إنجليزية)

النطاق: موج ومد وجزر وتيارات وملوحة وحرارة وعمق وضغط وصوت تحت الماء ورواسب. مميزة عن: بحرية ملاحية ومصايد وغوص؛ هنا فيزياء المحيط والموج والمد.

```sahl
استورد "stdlib/علم_محيطات.sahl"
اطبع طول_موجة_محيطات_متر(8)    # 99.84
اطبع سرعة_موجة_محيطات_متر_ثانية(100، 8)    # 12.5
اطبع تردد_موجة_محيطات_هرتز(8)    # 0.13
اطبع طاقة_موجة_محيطات_كيلوجول_متر_مربع(2)    # 5
اطبع قدرة_موجة_محيطات_كيلوواط_متر(2، 8)    # 15.68
اطبع مدى_مد_محيطات_متر(2.4، 0.4)    # 2
```

**حد صريح:** حسابات تعليمية تقريبية؛ مش نشرة بحرية ولا سلامة ملاحة، والقرار ببيانات رسمية محدثة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طول_موجة_محيطات_متر` / `ocean_wavelength_m`
- `سرعة_موجة_محيطات_متر_ثانية` / `ocean_wave_speed_mps`
- `تردد_موجة_محيطات_هرتز` / `ocean_wave_frequency_hz`
- `طاقة_موجة_محيطات_كيلوجول_متر_مربع` / `ocean_wave_energy_kj_m2`
- `قدرة_موجة_محيطات_كيلوواط_متر` / `ocean_wave_power_kw_m`
- `مدى_مد_محيطات_متر` / `ocean_tidal_range_m`
- `مستوى_مد_متوسط_محيطات_متر` / `ocean_mean_tide_level_m`
- `حجم_مد_خليج_محيطات_متر_مكعب` / `ocean_tidal_prism_m3`
- `سرعة_تيار_مد_محيطات_متر_ثانية` / `ocean_tidal_current_mps`
- `نقل_تيار_محيطات_مليون_متر_مكعب_ثانية` / `ocean_current_transport_sv`
- `مسافة_انجراف_محيطات_كم` / `ocean_drift_distance_km`
- `ملوحة_محيطات_جرام_لتر` / `ocean_salinity_g_liter`
- `ملح_في_حجم_محيطات_كجم` / `ocean_salt_mass_kg`
- `كثافة_ماء_بحر_تقريبية_محيطات` / `ocean_seawater_density_kg_m3`
- `ضغط_عمق_محيطات_بار` / `ocean_pressure_bar`
- `عمق_من_ضغط_محيطات_متر` / `ocean_depth_from_pressure_m`
- `سرعة_صوت_محيطات_متر_ثانية` / `ocean_sound_speed_mps`
- `عمق_سونار_محيطات_متر` / `ocean_sonar_depth_m`
- `حرارة_طبقة_مختلطة_محيطات_درجة` / `ocean_mixed_layer_temperature_c`
- `تدرج_حرارة_عمق_محيطات_درجة_متر` / `ocean_thermocline_gradient_c_m`
- `ضوء_عند_عمق_محيطات_نسبة` / `ocean_light_at_depth_percent`
- `عمق_ضوء_واحد_نسبة_محيطات_متر` / `ocean_euphotic_depth_m`
- `رواسب_متراكمة_محيطات_مم` / `ocean_sediment_mm`
- `ارتفاع_موجة_تسونامي_تقريبي_محيطات_متر` / `ocean_tsunami_shoaling_m`
- `سرعة_تسونامي_محيطات_كم_ساعة` / `ocean_tsunami_speed_kmh`
- `زمن_وصول_تسونامي_محيطات_ساعة` / `ocean_tsunami_arrival_hours`
- `نسبة_ساحل_متآكل_محيطات` / `ocean_eroded_coast_percent`
- `متوسط_ارتفاع_موج_قائمة_محيطات` / `ocean_average_wave_height_list`
- `وصف_ارتفاع_موج_محيطات` / `ocean_describe_wave_height`
- `هل_موج_محيطات_مرتفع` / `ocean_wave_high`

## طب بيطري — `stdlib/طب_بيطري.sahl` (30 عربية + 30 إنجليزية)

النطاق: وزن وسوائل وجرعة موصوفة وتخدير حسابي وتغذية علاجية وحرارة ونبض وتطعيم ومتابعة حالات. مميزة عن: حيوانات أليفة ومواشي ودواجن؛ هنا حسابات عيادة ومتابعة طبية.

```sahl
استورد "stdlib/طب_بيطري.sahl"
اطبع جرعة_موصوفة_بيطري_مجم(20، 5)    # 100
اطبع حجم_دواء_بيطري_مل(100، 50)    # 2
اطبع جرعة_يومية_بيطري_مجم(100، 3)    # 300
اطبع سوائل_صيانة_بيطري_مل_يوم(20، 50)    # 1000
اطبع عجز_سوائل_بيطري_مل(20، 5)    # 1000
اطبع معدل_تسريب_بيطري_مل_ساعة(1200، 24)    # 50
```

**حد صريح:** أدوات حساب للطبيب البيطري على قيم موصوفة منه؛ مش تشخيص ولا وصف علاج، والجرعة والدواء بقرار الطبيب.

الدوال العربية كلها وبدائلها الإنجليزية:

- `جرعة_موصوفة_بيطري_مجم` / `vet_prescribed_dose_mg`
- `حجم_دواء_بيطري_مل` / `vet_medicine_volume_ml`
- `جرعة_يومية_بيطري_مجم` / `vet_daily_dose_mg`
- `سوائل_صيانة_بيطري_مل_يوم` / `vet_maintenance_fluids_ml_day`
- `عجز_سوائل_بيطري_مل` / `vet_fluid_deficit_ml`
- `معدل_تسريب_بيطري_مل_ساعة` / `vet_infusion_rate_ml_hour`
- `نقط_تسريب_بيطري_دقيقة` / `vet_drip_drops_per_minute`
- `سعرات_راحة_بيطري_كيلو_سعر` / `vet_resting_energy_kcal`
- `سعرات_يومية_بيطري_كيلو_سعر` / `vet_daily_energy_kcal`
- `طعام_يومي_بيطري_جرام` / `vet_daily_food_grams`
- `تغير_وزن_بيطري_نسبة` / `vet_weight_change_percent`
- `وزن_مثالي_تقريبي_بيطري_كجم` / `vet_ideal_weight_kg`
- `معدل_نبض_بيطري_دقيقة` / `vet_heart_rate_bpm`
- `معدل_تنفس_بيطري_دقيقة` / `vet_respiratory_rate`
- `فرق_حرارة_بيطري_درجة` / `vet_temperature_difference_c`
- `عمر_بشري_تقريبي_كلب_بيطري_سنة` / `vet_dog_human_age_years`
- `جرعات_تطعيم_لازمة_بيطري` / `vet_vaccine_doses_needed`
- `تغطية_تطعيم_بيطري_نسبة` / `vet_vaccination_coverage_percent`
- `نسبة_شفاء_حالات_بيطري` / `vet_recovery_percent`
- `متوسط_إقامة_بيطري_يوم` / `vet_average_stay_days`
- `حالات_لكل_طبيب_بيطري_يوم` / `vet_cases_per_vet_day`
- `زمن_كشف_بيطري_دقيقة` / `vet_exam_minutes`
- `تكلفة_حالة_بيطري` / `vet_case_cost`
- `إيراد_عيادة_بيطري_شهر` / `vet_clinic_monthly_revenue`
- `مخزون_دواء_بيطري_أيام` / `vet_medicine_stock_days`
- `نقطة_طلب_دواء_بيطري_مل` / `vet_medicine_reorder_point_ml`
- `أقفاص_إقامة_لازمة_بيطري` / `vet_kennels_needed`
- `متوسط_وزن_حالات_قائمة_بيطري` / `vet_average_case_weight_list`
- `وصف_حالة_جسم_بيطري` / `vet_describe_body_condition`
- `هل_حرارة_بيطري_مرتفعة` / `vet_temperature_high`

## علاج طبيعي — `stdlib/علاج_طبيعي.sahl` (30 عربية + 30 إنجليزية)

النطاق: مدى حركة وقوة وتكرارات وأحمال وموازنة ومشي وألم ووظيفة وجلسات ونتائج. مميزة عن: صحة عامة ورياضة؛ هنا تأهيل وقياس تقدم علاجي.

```sahl
استورد "stdlib/علاج_طبيعي.sahl"
اطبع مدى_حركة_علاج_طبيعي_درجة(125، 15)    # 110
اطبع نسبة_مدى_حركة_علاج_طبيعي(110، 140)    # 78.57
اطبع عجز_مدى_حركة_علاج_طبيعي_درجة(140، 110)    # 30
اطبع تحسن_مدى_علاج_طبيعي_نسبة(120، 100)    # 20
اطبع حمل_تمرين_علاج_طبيعي_كجم(80، 60)    # 48
اطبع أقصى_حمل_تقديري_علاج_طبيعي_كجم(60، 10)    # 80
```

**حد صريح:** قياسات وحسابات متابعة على قيم المعالج؛ مش خطة علاج ولا تشخيص، والتمرين والحمل بقرار المعالج.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مدى_حركة_علاج_طبيعي_درجة` / `physio_range_of_motion_degrees`
- `نسبة_مدى_حركة_علاج_طبيعي` / `physio_rom_percent_of_normal`
- `عجز_مدى_حركة_علاج_طبيعي_درجة` / `physio_rom_deficit_degrees`
- `تحسن_مدى_علاج_طبيعي_نسبة` / `physio_rom_improvement_percent`
- `حمل_تمرين_علاج_طبيعي_كجم` / `physio_exercise_load_kg`
- `أقصى_حمل_تقديري_علاج_طبيعي_كجم` / `physio_estimated_one_rep_max_kg`
- `حجم_تدريب_علاج_طبيعي_كجم` / `physio_training_volume_kg`
- `زمن_مجموعة_علاج_طبيعي_ثانية` / `physio_set_time_seconds`
- `نسبة_قوة_جانبين_علاج_طبيعي` / `physio_limb_symmetry_percent`
- `عجز_قوة_علاج_طبيعي_نسبة` / `physio_strength_deficit_percent`
- `سرعة_مشي_علاج_طبيعي_متر_ثانية` / `physio_gait_speed_mps`
- `خطوات_دقيقة_علاج_طبيعي` / `physio_cadence_steps_minute`
- `طول_خطوة_علاج_طبيعي_متر` / `physio_step_length_m`
- `مسافة_ست_دقائق_علاج_طبيعي_متر` / `physio_six_minute_distance_m`
- `نسبة_مسافة_متوقعة_علاج_طبيعي` / `physio_predicted_distance_percent`
- `درجة_موازنة_علاج_طبيعي_نسبة` / `physio_balance_score_percent`
- `زمن_وقوف_موازنة_علاج_طبيعي_ثانية` / `physio_balance_stand_seconds`
- `انخفاض_ألم_علاج_طبيعي_نسبة` / `physio_pain_reduction_percent`
- `درجة_وظيفة_علاج_طبيعي_نسبة` / `physio_function_score_percent`
- `تحسن_وظيفة_علاج_طبيعي_نقطة` / `physio_function_improvement_points`
- `جلسات_أسبوع_علاج_طبيعي` / `physio_sessions_per_week`
- `التزام_جلسات_علاج_طبيعي_نسبة` / `physio_session_adherence_percent`
- `زمن_جلسة_متوسط_علاج_طبيعي_دقيقة` / `physio_average_session_minutes`
- `تكلفة_جلسة_علاج_طبيعي` / `physio_session_cost`
- `حالات_لكل_معالج_علاج_طبيعي_يوم` / `physio_cases_per_therapist_day`
- `نسبة_تحقيق_هدف_علاج_طبيعي` / `physio_goal_achievement_percent`
- `أسابيع_لازمة_هدف_مدى_علاج_طبيعي` / `physio_weeks_to_rom_goal`
- `متوسط_مدى_حركة_قائمة_علاج_طبيعي` / `physio_average_rom_list`
- `وصف_ألم_علاج_طبيعي` / `physio_describe_pain`
- `هل_ألم_علاج_طبيعي_مرتفع` / `physio_pain_high`

## تغذية وصحة غذاء — `stdlib/تغذية_وصحة_غذاء.sahl` (30 عربية + 30 إنجليزية)

النطاق: سعرات وبروتين ودهون وكربوهيدرات وألياف وماء وصوديوم ووجبات ووزن وتكلفة غذاء. مميزة عن: طبخ وصفات وصحة عامة؛ هنا حسابات عناصر غذائية ووجبات.

```sahl
استورد "stdlib/تغذية_وصحة_غذاء.sahl"
اطبع سعرات_من_عناصر_تغذية(30، 60، 20)    # 540
اطبع نسبة_بروتين_سعرات_تغذية(30، 540)    # 22.22
اطبع نسبة_دهون_سعرات_تغذية(20، 540)    # 33.33
اطبع نسبة_كربوهيدرات_سعرات_تغذية(60، 540)    # 44.44
اطبع بروتين_هدف_تغذية_جرام(70، 1.6)    # 112
اطبع سعرات_هدف_تغذية_يوم(2400، 400)    # 2000
```

**حد صريح:** حسابات عامة على قيم ملصق أو خطة مختص؛ مش نظام علاجي ولا تشخيص، والحالات الطبية مع الطبيب وأخصائي التغذية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `سعرات_من_عناصر_تغذية` / `nutrition_calories_from_macros`
- `نسبة_بروتين_سعرات_تغذية` / `nutrition_protein_calorie_percent`
- `نسبة_دهون_سعرات_تغذية` / `nutrition_fat_calorie_percent`
- `نسبة_كربوهيدرات_سعرات_تغذية` / `nutrition_carb_calorie_percent`
- `بروتين_هدف_تغذية_جرام` / `nutrition_protein_target_grams`
- `سعرات_هدف_تغذية_يوم` / `nutrition_daily_calorie_target`
- `تغير_وزن_أسبوعي_تقديري_تغذية_كجم` / `nutrition_weekly_weight_change_kg`
- `ماء_يومي_تقريبي_تغذية_لتر` / `nutrition_daily_water_liters`
- `ألياف_هدف_تغذية_جرام` / `nutrition_fiber_target_grams`
- `نسبة_ألياف_هدف_تغذية` / `nutrition_fiber_goal_percent`
- `صوديوم_من_ملح_تغذية_مجم` / `nutrition_sodium_from_salt_mg`
- `ملح_من_صوديوم_تغذية_جرام` / `nutrition_salt_from_sodium_grams`
- `سكر_ملاعق_تغذية` / `nutrition_sugar_teaspoons`
- `نسبة_سكر_مضاف_سعرات_تغذية` / `nutrition_added_sugar_percent`
- `كثافة_سعرات_تغذية_سعرة_جرام` / `nutrition_calorie_density`
- `سعرات_مائة_جرام_تغذية` / `nutrition_calories_per_100g`
- `عنصر_في_حصة_تغذية_جرام` / `nutrition_nutrient_per_serving_grams`
- `حصص_عبوة_تغذية` / `nutrition_servings_per_package`
- `سعرات_وجبة_تغذية` / `nutrition_meal_calories`
- `سعرات_متبقية_تغذية_يوم` / `nutrition_remaining_calories`
- `نسبة_سعرات_هدف_تغذية` / `nutrition_calorie_goal_percent`
- `مؤشر_كتلة_جسم_تغذية` / `nutrition_body_mass_index`
- `وزن_من_كتلة_تغذية_كجم` / `nutrition_weight_from_bmi_kg`
- `نسبة_خصر_طول_تغذية` / `nutrition_waist_height_ratio`
- `تكلفة_بروتين_تغذية_جرام` / `nutrition_cost_per_protein_gram`
- `تكلفة_ألف_سعرة_تغذية` / `nutrition_cost_per_1000_calories`
- `وجبات_أسبوع_تغذية_تكلفة` / `nutrition_weekly_meal_cost`
- `متوسط_سعرات_وجبة_قائمة_تغذية` / `nutrition_average_meal_calories_list`
- `وصف_كثافة_سعرات_تغذية` / `nutrition_describe_calorie_density`
- `هل_صوديوم_تغذية_مرتفع` / `nutrition_sodium_high`

## علم نفس وقياس نفسي — `stdlib/علم_نفس.sahl` (30 عربية + 30 إنجليزية)

النطاق: درجات مقاييس وثبات وصدق وخطأ قياس ودرجات معيارية وتجربة وعينات وارتباط. مميزة عن: تعليم وذكاء اصطناعي وموارد بشرية؛ هنا قياس نفسي وبحث سلوكي.

```sahl
استورد "stdlib/علم_نفس.sahl"
اطبع درجة_معيارية_نفس(58، 50، 8)    # 1
اطبع درجة_تائية_نفس(1)    # 60
اطبع درجة_خام_من_معيارية_نفس(1، 50، 8)    # 58
اطبع خطأ_قياس_معياري_نفس(10، 0.84)    # 4
اطبع فترة_ثقة_درجة_نفس_هامش(4، 1.96)    # 7.84
اطبع ثبات_نصفين_نفس(0.7)    # 0.82
```

**حد صريح:** حسابات قياس وبحث على درجات بتدخلها؛ مش تشخيص ولا علاج ولا تفسير حالة فرد، والمقاييس بترخيص وتقنين مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `درجة_معيارية_نفس` / `psych_z_score`
- `درجة_تائية_نفس` / `psych_t_score`
- `درجة_خام_من_معيارية_نفس` / `psych_raw_from_z`
- `خطأ_قياس_معياري_نفس` / `psych_standard_error_measurement`
- `فترة_ثقة_درجة_نفس_هامش` / `psych_score_confidence_margin`
- `ثبات_نصفين_نفس` / `psych_split_half_reliability`
- `ألفا_من_ارتباط_بنود_نفس` / `psych_alpha_from_item_correlation`
- `بنود_لثبات_هدف_نفس` / `psych_items_for_reliability`
- `تباين_مفسر_نفس_نسبة` / `psych_variance_explained_percent`
- `حجم_أثر_نفس` / `psych_effect_size_d`
- `فرق_متوسطين_من_أثر_نفس` / `psych_mean_difference_from_d`
- `نسبة_استجابة_استبيان_نفس` / `psych_survey_response_percent`
- `عينة_لهامش_خطأ_نفس` / `psych_sample_for_margin`
- `هامش_خطأ_عينة_نفس_نسبة` / `psych_margin_of_error_percent`
- `درجة_بند_عكسي_نفس` / `psych_reverse_scored_item`
- `متوسط_بنود_مقياس_نفس` / `psych_scale_item_mean`
- `درجة_كلية_من_متوسط_بنود_نفس` / `psych_total_from_item_mean`
- `نسبة_درجة_قصوى_نفس` / `psych_percent_of_maximum`
- `زمن_استبيان_نفس_دقيقة` / `psych_survey_time_minutes`
- `مشاركون_لكل_شرط_نفس` / `psych_participants_per_condition`
- `نسبة_تسرب_دراسة_نفس` / `psych_study_attrition_percent`
- `مشاركون_بعد_تسرب_نفس` / `psych_participants_after_attrition`
- `جلسات_دراسة_نفس_ساعة` / `psych_study_session_hours`
- `تكلفة_مشارك_بحث_نفس` / `psych_cost_per_participant`
- `اتفاق_مقيمين_نفس_نسبة` / `psych_rater_agreement_percent`
- `كابا_اتفاق_نفس` / `psych_cohen_kappa`
- `تغير_موثوق_نفس_مؤشر` / `psych_reliable_change_index`
- `متوسط_درجة_مقياس_قائمة_نفس` / `psych_average_scale_score_list`
- `وصف_درجة_معيارية_نفس` / `psych_describe_z_score`
- `هل_ثبات_مقياس_نفس_مرتفع` / `psych_reliability_high`

## إسعافات أولية — `stdlib/إسعافات_أولية.sahl` (30 عربية + 30 إنجليزية)

النطاق: زمن استجابة وضغطات صدر وتنفس إنقاذي ونزيف وحروق مساحة وحقائب ومعدات وتدريب. مميزة عن: إطفاء وإنقاذ وطب بيطري وعلاج طبيعي؛ هنا توقيت وعدد ومعدات إسعاف أولي.

```sahl
استورد "stdlib/إسعافات_أولية.sahl"
اطبع ضغطات_صدر_إسعاف_عدد(110، 2)    # 220
اطبع دورات_ضغطات_إسعاف_عدد(330، 30)    # 11
اطبع أنفاس_إنقاذ_إسعاف_عدد(11، 2)    # 22
اطبع زمن_دورة_إسعاف_ثانية(30، 110)    # 16.36
اطبع تبديل_مسعفين_إسعاف_عدد(10، 2)    # 5
اطبع زمن_وصول_إسعاف_دقيقة(12، 60)    # 12
```

**حد صريح:** حسابات توقيت وعدد للتدريب والتنظيم؛ مش بديل عن الاتصال بالطوارئ ولا تدريب معتمد، وفي الخطر اتصل بالإسعاف فوراً.

الدوال العربية كلها وبدائلها الإنجليزية:

- `ضغطات_صدر_إسعاف_عدد` / `firstaid_chest_compressions`
- `دورات_ضغطات_إسعاف_عدد` / `firstaid_cpr_cycles`
- `أنفاس_إنقاذ_إسعاف_عدد` / `firstaid_rescue_breaths`
- `زمن_دورة_إسعاف_ثانية` / `firstaid_cycle_seconds`
- `تبديل_مسعفين_إسعاف_عدد` / `firstaid_rescuer_switches`
- `زمن_وصول_إسعاف_دقيقة` / `firstaid_arrival_minutes`
- `سرعة_استجابة_إسعاف_كم_ساعة` / `firstaid_response_speed_kmh`
- `مساحة_حرق_قاعدة_تسعات_إسعاف_نسبة` / `firstaid_burn_area_nines_percent`
- `مساحة_حرق_كف_إسعاف_نسبة` / `firstaid_burn_area_palms_percent`
- `سوائل_حرق_تقديرية_إسعاف_مل` / `firstaid_burn_fluid_estimate_ml`
- `معدل_سوائل_حرق_إسعاف_مل_ساعة` / `firstaid_burn_fluid_rate_ml_hour`
- `فقد_دم_تقريبي_إسعاف_نسبة` / `firstaid_blood_loss_percent`
- `حجم_دم_تقريبي_إسعاف_لتر` / `firstaid_blood_volume_liters`
- `زمن_ضغط_نزيف_إسعاف_دقيقة` / `firstaid_bleeding_pressure_minutes`
- `ضمادات_لازمة_إسعاف` / `firstaid_bandages_needed`
- `قفازات_لازمة_إسعاف_زوج` / `firstaid_glove_pairs_needed`
- `حقائب_إسعاف_لازمة` / `firstaid_kits_needed`
- `أجهزة_صدمات_لازمة_إسعاف` / `firstaid_aed_needed`
- `بطارية_جهاز_صدمات_إسعاف_نسبة` / `firstaid_aed_battery_percent`
- `فحوص_معدات_إسعاف_سنة` / `firstaid_equipment_checks_year`
- `نسبة_معدات_صالحة_إسعاف` / `firstaid_equipment_ready_percent`
- `متدربون_إسعاف_دورة` / `firstaid_trainees_per_course`
- `ساعات_تدريب_إسعاف_كلية` / `firstaid_training_hours_total`
- `نسبة_ناجحين_تدريب_إسعاف` / `firstaid_training_pass_percent`
- `تكلفة_تدريب_فرد_إسعاف` / `firstaid_training_cost_per_person`
- `زمن_إخلاء_إسعاف_دقيقة` / `firstaid_evacuation_minutes`
- `نقاط_تجمع_لازمة_إسعاف` / `firstaid_assembly_points_needed`
- `متوسط_زمن_استجابة_قائمة_إسعاف` / `firstaid_average_response_list`
- `وصف_مساحة_حرق_إسعاف` / `firstaid_describe_burn_area`
- `هل_زمن_استجابة_إسعاف_مرتفع` / `firstaid_response_high`

## طاقة رياح — `stdlib/طاقة_رياح.sahl` (30 عربية + 30 إنجليزية)

النطاق: قدرة توربين ومساحة دوار ومعامل قدرة وإنتاج سنوي وسرعات وتباعد وضجيج وصيانة. مميزة عن: طاقة شمسية وبيئة وطاقة عامة؛ هنا توربينات رياح برية وبحرية.

```sahl
استورد "stdlib/طاقة_رياح.sahl"
اطبع مساحة_دوار_توربين_رياح_طاقة_متر_مربع(100)    # 7853.98
اطبع قدرة_رياح_متاحة_رياح_طاقة_كيلوواط(7854، 10، 1.225)    # 4810.58
اطبع قدرة_توربين_رياح_طاقة_كيلوواط(4810، 0.4)    # 1924
اطبع معامل_قدرة_رياح_طاقة_نسبة(10512، 3)    # 40
اطبع إنتاج_سنوي_رياح_طاقة_ميجاواط_ساعة(3، 40)    # 10512
اطبع إنتاج_يومي_رياح_طاقة_ميجاواط_ساعة(10512)    # 28.8
```

**حد صريح:** تقديرات أولية بمعادلات قياسية؛ مش دراسة موقع ولا تصميم إنشائي، والمشروع بقياسات رياح ومهندس مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_دوار_توربين_رياح_طاقة_متر_مربع` / `wind_rotor_area_m2`
- `قدرة_رياح_متاحة_رياح_طاقة_كيلوواط` / `wind_available_power_kw`
- `قدرة_توربين_رياح_طاقة_كيلوواط` / `wind_turbine_power_kw`
- `معامل_قدرة_رياح_طاقة_نسبة` / `wind_capacity_factor_percent`
- `إنتاج_سنوي_رياح_طاقة_ميجاواط_ساعة` / `wind_annual_energy_mwh`
- `إنتاج_يومي_رياح_طاقة_ميجاواط_ساعة` / `wind_daily_energy_mwh`
- `ساعات_مكافئة_رياح_طاقة_سنة` / `wind_equivalent_full_load_hours`
- `سرعة_طرف_شفرة_رياح_طاقة_متر_ثانية` / `wind_blade_tip_speed_mps`
- `نسبة_سرعة_طرف_رياح_طاقة` / `wind_tip_speed_ratio`
- `دورات_توربين_رياح_طاقة_دقيقة` / `wind_rotor_rpm`
- `سرعة_رياح_عند_ارتفاع_رياح_طاقة` / `wind_speed_at_height`
- `قدرة_نوعية_رياح_طاقة_واط_متر_مربع` / `wind_specific_power_w_m2`
- `توربينات_لازمة_رياح_طاقة` / `wind_turbines_needed`
- `قدرة_مزرعة_رياح_طاقة_ميجاواط` / `wind_farm_capacity_mw`
- `تباعد_توربينات_رياح_طاقة_متر` / `wind_turbine_spacing_m`
- `مساحة_أرض_مزرعة_رياح_طاقة_هكتار` / `wind_farm_land_hectares`
- `انبعاثات_متجنبة_رياح_طاقة_طن_سنة` / `wind_avoided_co2_tons_year`
- `منازل_مغذاة_رياح_طاقة` / `wind_homes_powered`
- `إيراد_كهرباء_رياح_طاقة_سنة` / `wind_annual_revenue`
- `تكلفة_كيلوواط_مركب_رياح_طاقة` / `wind_cost_per_kw_installed`
- `زمن_استرداد_رياح_طاقة_سنة` / `wind_payback_years`
- `جاهزية_توربين_رياح_طاقة_نسبة` / `wind_availability_percent`
- `توقف_صيانة_رياح_طاقة_ساعة_سنة` / `wind_downtime_hours_year`
- `زيارات_صيانة_رياح_طاقة_سنة` / `wind_maintenance_visits_year`
- `ضجيج_عند_مسافة_رياح_طاقة_ديسيبل` / `wind_noise_at_distance_db`
- `حمل_دفع_تقريبي_رياح_طاقة_كيلونيوتن` / `wind_thrust_kn`
- `عزم_دوار_رياح_طاقة_كيلونيوتن_متر` / `wind_rotor_torque_knm`
- `متوسط_سرعة_رياح_قائمة_رياح_طاقة` / `wind_average_speed_list`
- `وصف_سرعة_رياح_طاقة` / `wind_describe_speed`
- `هل_معامل_قدرة_رياح_طاقة_مرتفع` / `wind_capacity_factor_high`

## بطاريات ومركبات كهربائية — `stdlib/بطاريات_ومركبات_كهربائية.sahl` (30 عربية + 30 إنجليزية)

النطاق: سعة وشحن وتفريغ ومدى واستهلاك وتدهور ودورات وتكلفة شحن وحرارة بطارية. مميزة عن: سيارات عامة وكهرباء منازل ومحطات شحن؛ هنا بطارية المركبة ومداها وتدهورها.

```sahl
استورد "stdlib/بطاريات_ومركبات_كهربائية.sahl"
اطبع طاقة_بطارية_كيلوواط_ساعة(400، 150)    # 60
اطبع سعة_بطارية_أمبير_ساعة(60، 400)    # 150
اطبع طاقة_قابلة_استخدام_بطارية_كيلوواط_ساعة(60، 90)    # 54
اطبع مدى_مركبة_بطارية_كم(54، 15)    # 360
اطبع استهلاك_مركبة_بطارية_كيلوواط_مائة_كم(45، 300)    # 15
اطبع طاقة_رحلة_بطارية_كيلوواط_ساعة(250، 16)    # 40
```

**حد صريح:** تقديرات على أرقام مصنع أو قياس؛ مش فحص سلامة بطارية ولا تعديل شاحن، والبطارية التالفة لمختص فوراً.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طاقة_بطارية_كيلوواط_ساعة` / `batt_energy_kwh`
- `سعة_بطارية_أمبير_ساعة` / `batt_capacity_ah`
- `طاقة_قابلة_استخدام_بطارية_كيلوواط_ساعة` / `batt_usable_energy_kwh`
- `مدى_مركبة_بطارية_كم` / `batt_vehicle_range_km`
- `استهلاك_مركبة_بطارية_كيلوواط_مائة_كم` / `batt_consumption_kwh_100km`
- `طاقة_رحلة_بطارية_كيلوواط_ساعة` / `batt_trip_energy_kwh`
- `شحن_متبقي_بطارية_نسبة` / `batt_remaining_charge_percent`
- `مدى_متبقي_بطارية_كم` / `batt_remaining_range_km`
- `زمن_شحن_بطارية_ساعة` / `batt_charging_time_hours`
- `طاقة_من_شبكة_بطارية_كيلوواط_ساعة` / `batt_grid_energy_kwh`
- `تكلفة_شحن_بطارية` / `batt_charging_cost`
- `تكلفة_مائة_كم_بطارية` / `batt_cost_per_100km`
- `معدل_شحن_بطارية_سي` / `batt_charge_rate_c`
- `تيار_شحن_بطارية_أمبير` / `batt_charging_current_a`
- `دورات_مكافئة_بطارية` / `batt_equivalent_cycles`
- `صحة_بطارية_نسبة` / `batt_health_percent`
- `تدهور_بطارية_نسبة` / `batt_degradation_percent`
- `تدهور_سنوي_بطارية_نسبة` / `batt_annual_degradation_percent`
- `عمر_متبقي_تقديري_بطارية_سنة` / `batt_remaining_life_years`
- `خلايا_بطارية_عدد` / `batt_cell_count`
- `جهد_حزمة_بطارية_فولت` / `batt_pack_voltage_v`
- `كثافة_طاقة_بطارية_واط_ساعة_كجم` / `batt_energy_density_wh_kg`
- `حرارة_شحن_ضائعة_بطارية_كيلوواط_ساعة` / `batt_charging_loss_kwh`
- `محطات_شحن_لازمة_بطارية` / `batt_chargers_needed`
- `استغلال_شاحن_بطارية_نسبة` / `batt_charger_utilization_percent`
- `طاقة_محطة_بطارية_يوم_كيلوواط_ساعة` / `batt_station_daily_energy_kwh`
- `انبعاثات_شحن_بطارية_كجم` / `batt_charging_emissions_kg`
- `متوسط_مدى_قائمة_بطارية` / `batt_average_range_list`
- `وصف_صحة_بطارية` / `batt_describe_health`
- `هل_تدهور_بطارية_مرتفع` / `batt_degradation_high`

## دراجات هوائية — `stdlib/دراجات_هوائية.sahl` (30 عربية + 30 إنجليزية)

النطاق: سرعة وقدرة وتروس وكادنس ومسافة وصعود وسعرات وإطارات وصيانة وسباقات. مميزة عن: رياضة عامة وسيارات؛ هنا ركوب دراجة وتروس وقدرة راكب.

```sahl
استورد "stdlib/دراجات_هوائية.sahl"
اطبع سرعة_دراجات_كم_ساعة(60، 2)    # 30
اطبع زمن_رحلة_دراجات_ساعة(60، 30)    # 2
اطبع مسافة_دراجات_كم(28، 2.5)    # 70
اطبع إيقاع_دراجات_دقيقة_كم(120، 60)    # 2
اطبع نسبة_ترس_دراجات(50، 25)    # 2
اطبع مسافة_دورة_بدال_دراجات_متر(2.1، 2)    # 4.2
```

**حد صريح:** حسابات تدريب وصيانة تقريبية؛ مش خطة طبية، والسلامة بخوذة وقواعد طريق وحالة الدراجة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `سرعة_دراجات_كم_ساعة` / `cycling_speed_kmh`
- `زمن_رحلة_دراجات_ساعة` / `cycling_trip_hours`
- `مسافة_دراجات_كم` / `cycling_distance_km`
- `إيقاع_دراجات_دقيقة_كم` / `cycling_pace_min_per_km`
- `نسبة_ترس_دراجات` / `cycling_gear_ratio`
- `مسافة_دورة_بدال_دراجات_متر` / `cycling_development_m`
- `سرعة_من_كادنس_دراجات_كم_ساعة` / `cycling_speed_from_cadence_kmh`
- `كادنس_من_سرعة_دراجات_دقيقة` / `cycling_cadence_from_speed`
- `قدرة_لكجم_دراجات_واط` / `cycling_watts_per_kg`
- `طاقة_رحلة_دراجات_كيلوجول` / `cycling_trip_energy_kj`
- `سعرات_رحلة_دراجات_تقريبية` / `cycling_trip_calories`
- `قدرة_صعود_دراجات_واط` / `cycling_climbing_power_w`
- `ميل_طريق_دراجات_نسبة` / `cycling_gradient_percent`
- `صعود_كلي_دراجات_متر` / `cycling_total_climb_m`
- `سرعة_عمودية_دراجات_متر_ساعة` / `cycling_vertical_speed_m_hour`
- `محيط_عجلة_دراجات_مم` / `cycling_wheel_circumference_mm`
- `ضغط_إطار_دراجات_بار` / `cycling_tire_pressure_bar`
- `ضغط_إطار_دراجات_رطل` / `cycling_tire_pressure_psi`
- `مسافة_سلسلة_دراجات_كم_تبديل` / `cycling_chain_life_km`
- `تكلفة_كيلومتر_دراجات` / `cycling_cost_per_km`
- `ماء_رحلة_دراجات_لتر` / `cycling_trip_water_liters`
- `كربوهيدرات_رحلة_دراجات_جرام` / `cycling_trip_carbs_grams`
- `مسافة_أسبوع_دراجات_كم` / `cycling_weekly_distance_km`
- `زيادة_مسافة_دراجات_نسبة` / `cycling_distance_increase_percent`
- `زمن_سباق_دراجات_دقيقة` / `cycling_race_minutes`
- `فارق_زمن_سباق_دراجات_ثانية` / `cycling_race_gap_seconds`
- `نقاط_سباق_دراجات` / `cycling_race_points`
- `متوسط_سرعة_قائمة_دراجات` / `cycling_average_speed_list`
- `وصف_سرعة_دراجات` / `cycling_describe_speed`
- `هل_صعود_دراجات_مرتفع` / `cycling_climb_high`

## جسور وأنفاق — `stdlib/جسور_وأنفاق.sahl` (30 عربية + 30 إنجليزية)

النطاق: بحر وحمل وكابلات وأعمدة ورياح واهتزاز ونفق وتهوية وإضاءة وحركة وصيانة. مميزة عن: إنشاءات وبلديات وسكك حديدية؛ هنا جسر ونفق وبحر وحمل وتهوية.

```sahl
استورد "stdlib/جسور_وأنفاق.sahl"
اطبع طول_كلي_جسور_متر(5، 60)    # 300
اطبع مساحة_سطح_جسور_متر_مربع(300، 12)    # 3600
اطبع حمل_حي_جسور_طن(20، 5)    # 100
اطبع حمل_لكل_بحر_جسور_طن(500، 5)    # 100
اطبع حمل_موزع_جسور_طن_متر(900، 300)    # 3
اطبع عزم_انحناء_تقريبي_جسور_طن_متر(3، 60)    # 1350
```

**حد صريح:** تقديرات تعليمية أولية؛ مش تصميم إنشائي ولا فحص سلامة، والجسر والنفق بمهندس ومواصفات معتمدة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طول_كلي_جسور_متر` / `bridge_total_length_m`
- `مساحة_سطح_جسور_متر_مربع` / `bridge_deck_area_m2`
- `حمل_حي_جسور_طن` / `bridge_live_load_tons`
- `حمل_لكل_بحر_جسور_طن` / `bridge_load_per_span_tons`
- `حمل_موزع_جسور_طن_متر` / `bridge_distributed_load_t_m`
- `عزم_انحناء_تقريبي_جسور_طن_متر` / `bridge_bending_moment_t_m`
- `رد_فعل_دعامة_جسور_طن` / `bridge_support_reaction_tons`
- `شد_كابل_جسور_طن` / `bridge_cable_tension_tons`
- `طول_كابل_جسور_متر` / `bridge_cable_length_m`
- `كابلات_لازمة_جسور` / `bridge_cables_needed`
- `مساحة_مقطع_عمود_جسور_متر_مربع` / `bridge_pier_area_m2`
- `إجهاد_عمود_تقريبي_جسور_ميجاباسكال` / `bridge_pier_stress_mpa`
- `حمل_رياح_جسور_كيلونيوتن` / `bridge_wind_load_kn`
- `تردد_طبيعي_تقريبي_جسور_هرتز` / `bridge_natural_frequency_hz`
- `انحراف_مسموح_تقريبي_جسور_مم` / `bridge_deflection_limit_mm`
- `نسبة_انحراف_جسور` / `bridge_deflection_percent`
- `حجم_نفق_جسور_متر_مكعب` / `bridge_tunnel_volume_m3`
- `هواء_تهوية_نفق_جسور_متر_مكعب_ثانية` / `bridge_tunnel_ventilation_m3s`
- `سرعة_هواء_نفق_جسور_متر_ثانية` / `bridge_tunnel_air_speed_mps`
- `مراوح_نفق_لازمة_جسور` / `bridge_tunnel_fans_needed`
- `إضاءة_نفق_جسور_كيلوواط` / `bridge_tunnel_lighting_kw`
- `زمن_عبور_نفق_جسور_دقيقة` / `bridge_tunnel_crossing_minutes`
- `سعة_حارات_جسور_مركبة_ساعة` / `bridge_lane_capacity_vehicles_hour`
- `استغلال_سعة_جسور_نسبة` / `bridge_capacity_utilization_percent`
- `رسوم_عبور_جسور_يوم` / `bridge_daily_toll_revenue`
- `تكلفة_صيانة_جسور_متر_سنة` / `bridge_maintenance_cost_per_m_year`
- `عمر_متبقي_جسور_سنة` / `bridge_remaining_life_years`
- `متوسط_بحر_قائمة_جسور` / `bridge_average_span_list`
- `وصف_بحر_جسور` / `bridge_describe_span`
- `هل_حمل_جسور_مرتفع` / `bridge_load_high`

## سدود وخزانات — `stdlib/سدود_وخزانات.sahl` (30 عربية + 30 إنجليزية)

النطاق: تخزين وفيضان وتصريف وتوربينات وطاقة مائية ورواسب وتبخر وسلامة تشغيل. مميزة عن: مياه وصرف وبحرية وطاقة رياح؛ هنا سد وخزان وطاقة مائية.

```sahl
استورد "stdlib/سدود_وخزانات.sahl"
اطبع حجم_خزان_سدود_مليون_متر_مكعب(50، 20)    # 1000
اطبع نسبة_امتلاء_سدود(720، 1000)    # 72
اطبع سعة_متبقية_سدود_مليون_متر_مكعب(1000، 720)    # 280
اطبع تدفق_وارد_سدود_مليون_متر_يوم(100)    # 8.64
اطبع تغير_تخزين_سدود_مليون_متر(8.64، 6)    # 2.64
اطبع أيام_امتلاء_سدود(280، 2.64)    # 106.06
```

**حد صريح:** تقديرات تعليمية أولية؛ مش تصميم سد ولا تشغيل بوابات ولا تقييم سلامة، والسدود بجهة ومهندس مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حجم_خزان_سدود_مليون_متر_مكعب` / `dam_reservoir_volume_million_m3`
- `نسبة_امتلاء_سدود` / `dam_storage_percent`
- `سعة_متبقية_سدود_مليون_متر_مكعب` / `dam_remaining_capacity_million_m3`
- `تدفق_وارد_سدود_مليون_متر_يوم` / `dam_inflow_million_m3_day`
- `تغير_تخزين_سدود_مليون_متر` / `dam_storage_change_million_m3`
- `أيام_امتلاء_سدود` / `dam_days_to_fill`
- `أيام_إمداد_سدود` / `dam_days_of_supply`
- `قدرة_طاقة_مائية_سدود_ميجاواط` / `dam_hydropower_mw`
- `طاقة_يومية_سدود_ميجاواط_ساعة` / `dam_daily_energy_mwh`
- `طاقة_سنوية_سدود_جيجاواط_ساعة` / `dam_annual_energy_gwh`
- `تدفق_لازم_قدرة_سدود_متر_ثانية` / `dam_flow_for_power_m3s`
- `سرعة_ماء_مفيض_سدود_متر_ثانية` / `dam_spillway_velocity_mps`
- `تصريف_بوابة_سدود_متر_مكعب_ثانية` / `dam_gate_discharge_m3s`
- `بوابات_لازمة_سدود` / `dam_gates_needed`
- `ضغط_قاعدة_سدود_كيلوباسكال` / `dam_base_pressure_kpa`
- `قوة_ماء_سدود_ميجانيوتن_متر` / `dam_hydrostatic_force_mn_per_m`
- `تبخر_خزان_سدود_مليون_متر_سنة` / `dam_evaporation_million_m3_year`
- `رواسب_خزان_سدود_مليون_متر_سنة` / `dam_sediment_million_m3_year`
- `عمر_خزان_رواسب_سدود_سنة` / `dam_reservoir_life_years`
- `نسبة_سعة_مفقودة_رواسب_سدود` / `dam_capacity_lost_percent`
- `منسوب_من_حجم_تقريبي_سدود_متر` / `dam_level_from_volume_m`
- `هامش_أمان_منسوب_سدود_متر` / `dam_freeboard_m`
- `ري_من_خزان_سدود_فدان` / `dam_irrigated_feddans`
- `أشخاص_إمداد_سدود` / `dam_people_supplied`
- `إيراد_كهرباء_سدود_سنة` / `dam_annual_electricity_revenue`
- `فحوص_سلامة_سدود_سنة` / `dam_safety_inspections_year`
- `نسبة_بوابات_جاهزة_سدود` / `dam_gates_ready_percent`
- `متوسط_منسوب_قائمة_سدود` / `dam_average_level_list`
- `وصف_امتلاء_سدود` / `dam_describe_storage`
- `هل_امتلاء_سدود_مرتفع` / `dam_storage_high`

## إعادة تدوير ونفايات — `stdlib/إعادة_تدوير_ونفايات.sahl` (30 عربية + 30 إنجليزية)

النطاق: فرز واسترجاع وبلاستيك وورق وزجاج ومعادن وعضوي ومدفن وانبعاثات وتكلفة. مميزة عن: بيئة وطاقة وتعبئة وتغليف؛ هنا نفايات وفرز واسترجاع مواد.

```sahl
استورد "stdlib/إعادة_تدوير_ونفايات.sahl"
اطبع نسبة_إعادة_تدوير_تدوير(360، 900)    # 40
اطبع نفايات_مدفن_تدوير_طن(900، 360، 180)    # 360
اطبع نسبة_مدفن_تدوير(360، 900)    # 40
اطبع نفايات_فرد_تدوير_كجم_يوم(900000، 1000000)    # 0.9
اطبع نفايات_سنة_تدوير_طن(900)    # 328500
اطبع بلاستيك_مسترجع_تدوير_طن(120، 65)    # 78
```

**حد صريح:** حسابات تشغيل على نسب فرز بتدخلها؛ النفايات الخطرة والطبية بجهة مرخصة، ومش كل مادة قابلة للتدوير محلياً.

الدوال العربية كلها وبدائلها الإنجليزية:

- `نسبة_إعادة_تدوير_تدوير` / `recycle_rate_percent`
- `نفايات_مدفن_تدوير_طن` / `recycle_landfill_tons`
- `نسبة_مدفن_تدوير` / `recycle_landfill_percent`
- `نفايات_فرد_تدوير_كجم_يوم` / `recycle_waste_per_person_kg_day`
- `نفايات_سنة_تدوير_طن` / `recycle_annual_waste_tons`
- `بلاستيك_مسترجع_تدوير_طن` / `recycle_plastic_recovered_tons`
- `ورق_مسترجع_تدوير_طن` / `recycle_paper_recovered_tons`
- `زجاج_مسترجع_تدوير_طن` / `recycle_glass_recovered_tons`
- `معادن_مسترجعة_تدوير_طن` / `recycle_metal_recovered_tons`
- `عضوي_سماد_تدوير_طن` / `recycle_compost_tons`
- `نسبة_تلوث_فرز_تدوير` / `recycle_sorting_contamination_percent`
- `ناتج_فرز_صافي_تدوير_طن` / `recycle_net_sorted_tons`
- `بالات_مواد_تدوير_عدد` / `recycle_bales_needed`
- `حجم_نفايات_تدوير_متر_مكعب` / `recycle_waste_volume_m3`
- `حجم_بعد_ضغط_تدوير_متر_مكعب` / `recycle_compacted_volume_m3`
- `شاحنات_نفايات_تدوير_رحلة` / `recycle_truck_trips`
- `وقود_جمع_تدوير_لتر_يوم` / `recycle_collection_fuel_liters_day`
- `انبعاثات_جمع_تدوير_كجم_يوم` / `recycle_collection_emissions_kg_day`
- `انبعاثات_متجنبة_تدوير_طن` / `recycle_avoided_emissions_tons`
- `إيراد_مواد_تدوير` / `recycle_material_revenue`
- `تكلفة_طن_نفايات_تدوير` / `recycle_cost_per_ton`
- `ربح_تشغيل_تدوير` / `recycle_operating_profit`
- `عمر_مدفن_تدوير_سنة` / `recycle_landfill_life_years`
- `مساحة_مدفن_تدوير_هكتار` / `recycle_landfill_area_hectares`
- `حاويات_فرز_لازمة_تدوير` / `recycle_bins_needed`
- `نسبة_مشاركة_فرز_تدوير` / `recycle_participation_percent`
- `هدف_تدوير_متبقي_طن` / `recycle_remaining_target_tons`
- `متوسط_نفايات_يوم_قائمة_تدوير` / `recycle_average_daily_waste_list`
- `وصف_نسبة_تدوير` / `recycle_describe_rate`
- `هل_نسبة_مدفن_تدوير_مرتفعة` / `recycle_landfill_high`

## سلامة غذاء — `stdlib/سلامة_غذاء.sahl` (30 عربية + 30 إنجليزية)

النطاق: حرارة تبريد وطهي وتخزين وصلاحية وتلوث وفحص ونظافة ودرجات مخاطر وسجلات. مميزة عن: طبخ وتغذية وألبان وأجبان؛ هنا سلامة وتخزين وفحص غذاء.

```sahl
استورد "stdlib/سلامة_غذاء.sahl"
اطبع زمن_تبريد_سلامة_غذاء_دقيقة(60، 5، 0.5)    # 110
اطبع حرارة_بعد_زمن_سلامة_غذاء_درجة(60، -0.5، 110)    # 5
اطبع فرق_حرارة_هدف_سلامة_غذاء_درجة(7، 4)    # 3
اطبع ساعات_منطقة_خطر_سلامة_غذاء(150)    # 2.5
اطبع أيام_صلاحية_متبقية_سلامة_غذاء(14، 9)    # 5
اطبع نسبة_عمر_منتج_سلامة_غذاء(9، 14)    # 64.29
```

**حد صريح:** حسابات تنظيم ومتابعة؛ مش اعتماد سلامة ولا بديل عن مواصفات الجهة الرقابية والمختص، والغذاء المشكوك فيه لا يتذوق.

الدوال العربية كلها وبدائلها الإنجليزية:

- `زمن_تبريد_سلامة_غذاء_دقيقة` / `foodsafe_cooling_minutes`
- `حرارة_بعد_زمن_سلامة_غذاء_درجة` / `foodsafe_temperature_after_minutes`
- `فرق_حرارة_هدف_سلامة_غذاء_درجة` / `foodsafe_temperature_gap_c`
- `ساعات_منطقة_خطر_سلامة_غذاء` / `foodsafe_danger_zone_hours`
- `أيام_صلاحية_متبقية_سلامة_غذاء` / `foodsafe_shelf_life_remaining_days`
- `نسبة_عمر_منتج_سلامة_غذاء` / `foodsafe_product_age_percent`
- `وحدات_منتهية_سلامة_غذاء_نسبة` / `foodsafe_expired_units_percent`
- `عينات_فحص_سلامة_غذاء_عدد` / `foodsafe_samples_needed`
- `نسبة_عينات_مطابقة_سلامة_غذاء` / `foodsafe_compliant_samples_percent`
- `نمو_بكتيريا_تقديري_سلامة_غذاء_مضاعفة` / `foodsafe_bacterial_doublings`
- `عدد_بكتيريا_تقديري_سلامة_غذاء` / `foodsafe_estimated_bacteria_count`
- `تخفيض_لوغاريتمي_سلامة_غذاء` / `foodsafe_log_reduction`
- `نسبة_قتل_ميكروبي_سلامة_غذاء` / `foodsafe_microbial_reduction_percent`
- `تركيز_مطهر_سلامة_غذاء_جزء_مليون` / `foodsafe_sanitizer_ppm`
- `مطهر_لازم_سلامة_غذاء_مجم` / `foodsafe_sanitizer_needed_mg`
- `درجة_نظافة_سلامة_غذاء_نسبة` / `foodsafe_hygiene_score_percent`
- `بنود_فحص_مطابقة_سلامة_غذاء_نسبة` / `foodsafe_checklist_percent`
- `ملاحظات_حرجة_سلامة_غذاء_نسبة` / `foodsafe_critical_findings_percent`
- `درجة_مخاطر_سلامة_غذاء` / `foodsafe_risk_score`
- `زمن_إغلاق_ملاحظات_سلامة_غذاء_يوم` / `foodsafe_finding_closure_days`
- `نسبة_تدريب_عاملين_سلامة_غذاء` / `foodsafe_staff_training_percent`
- `سجلات_حرارة_سلامة_غذاء_يوم` / `foodsafe_temperature_logs_day`
- `نسبة_قراءات_خارج_حد_سلامة_غذاء` / `foodsafe_out_of_range_percent`
- `حجم_تخزين_بارد_سلامة_غذاء_متر_مكعب` / `foodsafe_cold_storage_volume_m3`
- `صناديق_تخزين_سلامة_غذاء_عدد` / `foodsafe_storage_boxes`
- `تكلفة_فحص_دفعة_سلامة_غذاء` / `foodsafe_batch_testing_cost`
- `هدر_غذاء_سلامة_غذاء_نسبة` / `foodsafe_food_waste_percent`
- `متوسط_حرارة_ثلاجة_قائمة_سلامة_غذاء` / `foodsafe_average_fridge_temperature_list`
- `وصف_درجة_مخاطر_سلامة_غذاء` / `foodsafe_describe_risk_score`
- `هل_حرارة_ثلاجة_سلامة_غذاء_مرتفعة` / `foodsafe_fridge_temperature_high`

## بودكاست وبث مباشر — `stdlib/بودكاست_وبث.sahl` (30 عربية + 30 إنجليزية)

النطاق: حلقات وتنزيلات واستماع واحتفاظ وإعلانات ورعاية وبث ومشاهدين ونطاق وتكلفة إنتاج. مميزة عن: صحافة وإعلام وسينما ومونتاج وصوتيات؛ هنا بودكاست وبث ومنصات صوت.

```sahl
استورد "stdlib/بودكاست_وبث.sahl"
اطبع تنزيلات_حلقة_بودكاست_متوسط(48000، 30)    # 1600
اطبع نمو_تنزيلات_بودكاست_نسبة(1800، 1500)    # 20
اطبع ساعات_استماع_بودكاست(1600، 36)    # 960
اطبع نسبة_إكمال_حلقة_بودكاست(36، 45)    # 80
اطبع مستمعون_مكملون_بودكاست(1600، 80)    # 1280
اطبع حلقات_سنة_بودكاست(2)    # 104
```

**حد صريح:** حسابات إنتاج وجمهور على أرقام منصتك؛ مش ضمان انتشار ولا دخل، وحقوق الموسيقى والضيوف بترخيص أصحابها.

الدوال العربية كلها وبدائلها الإنجليزية:

- `تنزيلات_حلقة_بودكاست_متوسط` / `podcast_downloads_per_episode`
- `نمو_تنزيلات_بودكاست_نسبة` / `podcast_download_growth_percent`
- `ساعات_استماع_بودكاست` / `podcast_listening_hours`
- `نسبة_إكمال_حلقة_بودكاست` / `podcast_completion_percent`
- `مستمعون_مكملون_بودكاست` / `podcast_completing_listeners`
- `حلقات_سنة_بودكاست` / `podcast_episodes_per_year`
- `دقائق_محتوى_سنة_بودكاست` / `podcast_content_minutes_year`
- `زمن_مونتاج_حلقة_بودكاست_ساعة` / `podcast_editing_hours_episode`
- `حجم_ملف_حلقة_بودكاست_ميجا` / `podcast_episode_file_mb`
- `نطاق_تنزيل_بودكاست_جيجا` / `podcast_download_bandwidth_gb`
- `إيراد_إعلان_بودكاست_حلقة` / `podcast_ad_revenue_episode`
- `إيراد_رعاية_بودكاست_شهر` / `podcast_sponsorship_monthly`
- `مشتركون_مدفوعون_بودكاست` / `podcast_paid_subscribers`
- `إيراد_اشتراك_بودكاست_شهر` / `podcast_subscription_revenue_month`
- `تكلفة_حلقة_بودكاست` / `podcast_episode_cost`
- `ربح_حلقة_بودكاست` / `podcast_episode_profit`
- `مشاهدون_متزامنون_بودكاست_متوسط` / `podcast_average_concurrent_viewers`
- `ساعات_مشاهدة_بث_بودكاست` / `podcast_stream_watch_hours`
- `نطاق_بث_بودكاست_جيجا` / `podcast_stream_bandwidth_gb`
- `رسائل_دردشة_بودكاست_دقيقة` / `podcast_chat_messages_per_minute`
- `نسبة_متابعين_جدد_بودكاست` / `podcast_new_follower_percent`
- `تبرع_متوسط_بودكاست` / `podcast_average_donation`
- `زمن_تحضير_حلقة_بودكاست_ساعة` / `podcast_preparation_hours`
- `كلمات_نص_حلقة_بودكاست` / `podcast_script_words`
- `زمن_قراءة_نص_بودكاست_دقيقة` / `podcast_script_reading_minutes`
- `نسبة_ضيوف_حلقات_بودكاست` / `podcast_guest_episode_percent`
- `هدف_تنزيلات_متبقي_بودكاست` / `podcast_remaining_download_goal`
- `متوسط_تنزيلات_قائمة_بودكاست` / `podcast_average_downloads_list`
- `وصف_احتفاظ_بودكاست` / `podcast_describe_retention`
- `هل_نمو_بودكاست_مرتفع` / `podcast_growth_high`

## واقع ممتد — `stdlib/واقع_ممتد.sahl` (30 عربية + 30 إنجليزية)

النطاق: مجال رؤية ودقة زاوية وإطارات وزمن حركة وتتبع ومساحة لعب ونماذج وخامات وأداء. مميزة عن: ألعاب فيديو وتصميم وكاميرات مراقبة؛ هنا خوذة وواقع افتراضي ومعزز.

```sahl
استورد "stdlib/واقع_ممتد.sahl"
اطبع بكسل_لكل_درجة_واقع_ممتد(2160، 108)    # 20
اطبع بكسل_عين_واقع_ممتد_مليون(2160، 2160)    # 4.67
اطبع بكسل_عينين_واقع_ممتد_مليون(4.67)    # 9.34
اطبع معدل_بكسل_واقع_ممتد_مليون_ثانية(9.33، 90)    # 839.7
اطبع زمن_إطار_واقع_ممتد_مللي_ثانية(90)    # 11.11
اطبع إطارات_من_زمن_واقع_ممتد(11.11)    # 90.01
```

**حد صريح:** حسابات أداء وتجربة على مواصفات جهاز بتدخلها؛ راحة المستخدم والسلامة بالتجربة الفعلية وتعليمات الجهاز.

الدوال العربية كلها وبدائلها الإنجليزية:

- `بكسل_لكل_درجة_واقع_ممتد` / `xr_pixels_per_degree`
- `بكسل_عين_واقع_ممتد_مليون` / `xr_pixels_per_eye_million`
- `بكسل_عينين_واقع_ممتد_مليون` / `xr_total_pixels_million`
- `معدل_بكسل_واقع_ممتد_مليون_ثانية` / `xr_pixel_rate_million_second`
- `زمن_إطار_واقع_ممتد_مللي_ثانية` / `xr_frame_time_ms`
- `إطارات_من_زمن_واقع_ممتد` / `xr_fps_from_frame_time`
- `زمن_حركة_لفوتون_واقع_ممتد_مللي` / `xr_motion_to_photon_ms`
- `مجال_رؤية_قطري_تقريبي_واقع_ممتد_درجة` / `xr_diagonal_fov_degrees`
- `مساحة_لعب_واقع_ممتد_متر_مربع` / `xr_play_area_m2`
- `محيط_لعب_واقع_ممتد_متر` / `xr_play_perimeter_m`
- `نقاط_تتبع_واقع_ممتد_ثانية` / `xr_tracking_samples_second`
- `دقة_تتبع_واقع_ممتد_مم` / `xr_tracking_error_mm`
- `مثلثات_مشهد_واقع_ممتد_مليون` / `xr_scene_triangles_million`
- `حجم_خامات_واقع_ممتد_ميجا` / `xr_texture_memory_mb`
- `حجم_تطبيق_واقع_ممتد_ميجا` / `xr_app_size_mb`
- `زمن_تنزيل_واقع_ممتد_دقيقة` / `xr_download_minutes`
- `بطارية_جلسة_واقع_ممتد_ساعة` / `xr_battery_session_hours`
- `جلسات_من_شحن_واقع_ممتد` / `xr_sessions_per_charge`
- `راحة_جلسة_واقع_ممتد_نسبة` / `xr_comfort_score_percent`
- `نسبة_دوار_واقع_ممتد` / `xr_sickness_percent`
- `زمن_إعداد_مشهد_واقع_ممتد_ثانية` / `xr_scene_load_seconds`
- `أهداف_تفاعل_واقع_ممتد_دقيقة` / `xr_interactions_per_minute`
- `دقة_إصابة_هدف_واقع_ممتد_نسبة` / `xr_target_accuracy_percent`
- `مسافة_افتراضية_واقع_ممتد_كم` / `xr_virtual_distance_km`
- `مقياس_نموذج_واقع_ممتد_نسبة` / `xr_model_scale_percent`
- `تكلفة_محطة_واقع_ممتد` / `xr_station_cost`
- `إيراد_تجربة_واقع_ممتد_يوم` / `xr_daily_experience_revenue`
- `متوسط_إطارات_قائمة_واقع_ممتد` / `xr_average_fps_list`
- `وصف_معدل_إطارات_واقع_ممتد` / `xr_describe_fps`
- `هل_زمن_حركة_واقع_ممتد_مرتفع` / `xr_motion_to_photon_high`

## سلسلة كتل — `stdlib/سلسلة_كتل.sahl` (30 عربية + 30 إنجليزية)

النطاق: كتل ومعاملات ورسوم وتأكيدات وتجزئة وتعدين حسابي وعقود ومحافظ وشبكة. مميزة عن: أمن سيبراني ومال واستثمار وتجارة إلكترونية؛ هنا شبكة سلسلة كتل ومعاملاتها.

```sahl
استورد "stdlib/سلسلة_كتل.sahl"
اطبع معاملات_ثانية_كتل(2400، 12)    # 200
اطبع معاملات_يوم_كتل(200)    # 17280000
اطبع كتل_يوم_كتل(12)    # 7200
اطبع زمن_تأكيدات_كتل_دقيقة(12، 12)    # 2.4
اطبع رسوم_معاملة_كتل(21000، 0.001)    # 21
اطبع غاز_كتلة_كتل(200، 50000)    # 10000000
```

**حد صريح:** حسابات شبكة تعليمية؛ مش نصيحة استثمار ولا ضمان أمان عقد، والمفاتيح الخاصة لا تتشارك أبداً.

الدوال العربية كلها وبدائلها الإنجليزية:

- `معاملات_ثانية_كتل` / `chain_transactions_per_second`
- `معاملات_يوم_كتل` / `chain_transactions_per_day`
- `كتل_يوم_كتل` / `chain_blocks_per_day`
- `زمن_تأكيدات_كتل_دقيقة` / `chain_confirmation_minutes`
- `رسوم_معاملة_كتل` / `chain_transaction_fee`
- `غاز_كتلة_كتل` / `chain_block_gas`
- `امتلاء_كتلة_كتل_نسبة` / `chain_block_fullness_percent`
- `حجم_سلسلة_كتل_جيجا` / `chain_size_gb`
- `نمو_سلسلة_كتل_جيجا_يوم` / `chain_growth_gb_day`
- `أيام_امتلاء_قرص_كتل` / `chain_days_to_fill_disk`
- `معدل_تجزئة_كتل_تيرا_ثانية` / `chain_hashrate_terahash_second`
- `حصة_معدن_كتل_نسبة` / `chain_miner_share_percent`
- `كتل_متوقعة_معدن_كتل_يوم` / `chain_expected_blocks_day`
- `طاقة_تعدين_كتل_كيلوواط_ساعة_يوم` / `chain_mining_energy_kwh_day`
- `تكلفة_كهرباء_تعدين_كتل_يوم` / `chain_mining_electricity_cost_day`
- `عائد_رهان_كتل_سنة` / `chain_staking_reward_year`
- `عائد_رهان_شهري_كتل` / `chain_staking_reward_month`
- `قيمة_محفظة_كتل` / `chain_wallet_value`
- `وزن_أصل_محفظة_كتل_نسبة` / `chain_asset_weight_percent`
- `انزلاق_تبادل_كتل_نسبة` / `chain_swap_slippage_percent`
- `سيولة_مجمع_كتل` / `chain_pool_liquidity`
- `حصة_مزود_سيولة_كتل_نسبة` / `chain_liquidity_share_percent`
- `رسوم_مجمع_كتل_يوم` / `chain_pool_fees_day`
- `عقود_نشطة_كتل_نسبة` / `chain_active_contracts_percent`
- `عقد_نشر_تكلفة_كتل` / `chain_contract_deploy_cost`
- `عقد_تشغيل_شهري_كتل` / `chain_contract_monthly_cost`
- `عقد_شبكة_كتل_عدد_نسبة_مزامنة` / `chain_node_sync_percent`
- `متوسط_معاملات_كتلة_قائمة_كتل` / `chain_average_transactions_per_block_list`
- `وصف_ازدحام_شبكة_كتل` / `chain_describe_congestion`
- `هل_رسوم_كتل_مرتفعة` / `chain_fees_high`

## إتاحة رقمية — `stdlib/إتاحة_رقمية.sahl` (30 عربية + 30 إنجليزية)

النطاق: تباين ألوان وحجم خط وهدف لمس وبدائل نصية وترجمة مرئية ولوحة مفاتيح وقارئ شاشة وفحص. مميزة عن: تصميم عام وتجربة مستخدم ضمنية؛ هنا معايير إتاحة رقمية قابلة للقياس.

```sahl
استورد "stdlib/إتاحة_رقمية.sahl"
اطبع نسبة_تباين_إتاحة(1، 0.1)    # 7
اطبع إضاءة_نسبية_تقريبية_إتاحة(0.2، 0.4، 0.6)    # 0.37
اطبع هامش_تباين_إتاحة(6.1، 4.5)    # 1.6
اطبع حجم_خط_مكبر_إتاحة_نقطة(16، 200)    # 32
اطبع ارتفاع_سطر_إتاحة_نقطة(16، 1.5)    # 24
اطبع مسافة_فقرات_إتاحة_نقطة(16، 2)    # 32
```

**حد صريح:** حسابات فحص أولية؛ مش شهادة مطابقة، والمطابقة باختبار يدوي ومستخدمين وتقنيات مساعدة حقيقية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `نسبة_تباين_إتاحة` / `access_contrast_ratio`
- `إضاءة_نسبية_تقريبية_إتاحة` / `access_relative_luminance`
- `هامش_تباين_إتاحة` / `access_contrast_margin`
- `حجم_خط_مكبر_إتاحة_نقطة` / `access_scaled_font_pt`
- `ارتفاع_سطر_إتاحة_نقطة` / `access_line_height_pt`
- `مسافة_فقرات_إتاحة_نقطة` / `access_paragraph_spacing_pt`
- `حروف_سطر_إتاحة_عدد` / `access_characters_per_line`
- `هدف_لمس_إتاحة_مم` / `access_touch_target_mm`
- `مساحة_هدف_لمس_إتاحة_بكسل_مربع` / `access_touch_target_area_px2`
- `أهداف_صغيرة_إتاحة_نسبة` / `access_small_targets_percent`
- `صور_بنص_بديل_إتاحة_نسبة` / `access_alt_text_percent`
- `فيديوهات_بترجمة_إتاحة_نسبة` / `access_captioned_video_percent`
- `دقائق_ترجمة_مرئية_إتاحة` / `access_caption_minutes`
- `حروف_سطر_ترجمة_إتاحة` / `access_caption_chars_per_line`
- `عناصر_لوحة_مفاتيح_إتاحة_نسبة` / `access_keyboard_reachable_percent`
- `ترتيب_تركيز_صحيح_إتاحة_نسبة` / `access_focus_order_percent`
- `عناوين_مستوى_صحيح_إتاحة_نسبة` / `access_heading_structure_percent`
- `روابط_وصفية_إتاحة_نسبة` / `access_descriptive_links_percent`
- `حقول_بتسمية_إتاحة_نسبة` / `access_labeled_fields_percent`
- `أخطاء_إتاحة_صفحة_متوسط` / `access_errors_per_page`
- `درجة_فحص_إتاحة_نسبة` / `access_audit_score_percent`
- `إصلاحات_أسبوع_إتاحة_عدد` / `access_fixes_per_week`
- `زمن_إصلاح_أخطاء_إتاحة_ساعة` / `access_fix_hours`
- `مستخدمون_تقنية_مساعدة_إتاحة_نسبة` / `access_assistive_users_percent`
- `زمن_مهمة_قارئ_شاشة_إتاحة_ثانية` / `access_screen_reader_task_seconds`
- `نجاح_مهام_إتاحة_نسبة` / `access_task_success_percent`
- `رضا_مستخدمين_إتاحة_نسبة` / `access_user_satisfaction_percent`
- `متوسط_تباين_قائمة_إتاحة` / `access_average_contrast_list`
- `وصف_تباين_إتاحة` / `access_describe_contrast`
- `هل_تباين_إتاحة_مرتفع` / `access_contrast_high`

## ترجمة وتوطين — `stdlib/ترجمة_وتوطين.sahl` (30 عربية + 30 إنجليزية)

النطاق: كلمات وسلاسل وذاكرة ترجمة وتوسع نص ولغات وصيغ جمع وتكلفة ومراجعة وجودة. مميزة عن: لغويات ونصوص عربية وصحافة؛ هنا ترجمة منتج وتوطين واجهات.

```sahl
استورد "stdlib/ترجمة_وتوطين.sahl"
اطبع كلمات_سلاسل_توطين_عدد(1200، 6)    # 7200
اطبع تغطية_ترجمة_توطين_نسبة(1152، 1200)    # 96
اطبع سلاسل_متبقية_توطين(1200، 1152)    # 48
اطبع كلمات_جديدة_توطين_عدد(7200، 35)    # 4680
اطبع تكلفة_ترجمة_توطين(4680، 1.5)    # 7020
اطبع تكلفة_لغات_توطين_كلية(7020، 8)    # 56160
```

**حد صريح:** حسابات مشروع ترجمة؛ جودة اللغة والثقافة بمراجع بشري، والأرقام لا تثبت صحة الترجمة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `كلمات_سلاسل_توطين_عدد` / `localize_total_words`
- `تغطية_ترجمة_توطين_نسبة` / `localize_translation_coverage_percent`
- `سلاسل_متبقية_توطين` / `localize_remaining_strings`
- `كلمات_جديدة_توطين_عدد` / `localize_new_words`
- `تكلفة_ترجمة_توطين` / `localize_translation_cost`
- `تكلفة_لغات_توطين_كلية` / `localize_all_languages_cost`
- `زمن_ترجمة_توطين_يوم` / `localize_translation_days`
- `مترجمون_لازمون_توطين` / `localize_translators_needed`
- `توسع_نص_توطين_نسبة` / `localize_text_expansion_percent`
- `عرض_نص_متوقع_توطين_بكسل` / `localize_expected_text_width_px`
- `سلاسل_طويلة_توطين_نسبة` / `localize_long_strings_percent`
- `صيغ_جمع_توطين_عدد` / `localize_plural_forms_total`
- `متغيرات_سلاسل_توطين_عدد` / `localize_placeholders_total`
- `أخطاء_متغيرات_توطين_نسبة` / `localize_placeholder_error_percent`
- `مراجعة_ترجمة_توطين_نسبة` / `localize_reviewed_percent`
- `أخطاء_جودة_توطين_ألف_كلمة` / `localize_quality_errors_per_1000_words`
- `درجة_جودة_توطين_نسبة` / `localize_quality_score_percent`
- `مصطلحات_قاموس_توطين_تغطية_نسبة` / `localize_glossary_coverage_percent`
- `لغات_مكتملة_توطين_نسبة` / `localize_completed_languages_percent`
- `مستخدمون_لغة_توطين_نسبة` / `localize_language_user_percent`
- `إيراد_سوق_لغة_توطين` / `localize_language_market_revenue`
- `عائد_توطين_نسبة` / `localize_localization_roi_percent`
- `زمن_اختبار_لغة_توطين_ساعة` / `localize_language_test_hours`
- `لقطات_متجر_توطين_عدد` / `localize_store_screenshots`
- `حجم_موارد_لغة_توطين_كيلوبايت` / `localize_language_resources_kb`
- `تحديثات_سلاسل_توطين_شهر` / `localize_monthly_string_updates`
- `تكلفة_صيانة_توطين_شهر` / `localize_monthly_maintenance_cost`
- `متوسط_كلمات_ملف_قائمة_توطين` / `localize_average_words_per_file_list`
- `وصف_تغطية_ترجمة_توطين` / `localize_describe_coverage`
- `هل_تغطية_توطين_مرتفعة` / `localize_coverage_high`

## تنظيم فعاليات — `stdlib/تنظيم_فعاليات.sahl` (30 عربية + 30 إنجليزية)

النطاق: حضور وتذاكر وقاعات وطاولات وطعام وموظفون وجدول وميزانية ورعاية وتقييم. مميزة عن: مسرح وعروض وضيافة وتسويق؛ هنا تنظيم مؤتمر أو فعالية من التسجيل للإغلاق.

```sahl
استورد "stdlib/تنظيم_فعاليات.sahl"
اطبع حضور_متوقع_فعاليات(600، 85)    # 510
اطبع نسبة_حضور_فعاليات(510، 600)    # 85
اطبع إشغال_قاعة_فعاليات_نسبة(510، 600)    # 85
اطبع مقاعد_متبقية_فعاليات(600، 510)    # 90
اطبع طاولات_لازمة_فعاليات(510، 8)    # 64
اطبع كراسي_لازمة_فعاليات(510، 10)    # 561
```

**حد صريح:** حسابات تنظيم على سعات وأسعار بتدخلها؛ السلامة والإخلاء والتصاريح بجهة المكان والمختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `حضور_متوقع_فعاليات` / `event_expected_attendance`
- `نسبة_حضور_فعاليات` / `event_attendance_percent`
- `إشغال_قاعة_فعاليات_نسبة` / `event_venue_occupancy_percent`
- `مقاعد_متبقية_فعاليات` / `event_remaining_seats`
- `طاولات_لازمة_فعاليات` / `event_tables_needed`
- `كراسي_لازمة_فعاليات` / `event_chairs_needed`
- `مساحة_لكل_حاضر_فعاليات_متر_مربع` / `event_area_per_attendee_m2`
- `وجبات_لازمة_فعاليات` / `event_meals_needed`
- `مشروبات_لازمة_فعاليات_لتر` / `event_drinks_liters`
- `موظفون_لازمون_فعاليات` / `event_staff_needed`
- `ساعات_موظفين_فعاليات` / `event_staff_hours`
- `نقاط_تسجيل_لازمة_فعاليات` / `event_registration_desks_needed`
- `زمن_تسجيل_حاضر_فعاليات_دقيقة` / `event_registration_minutes_per_attendee`
- `جلسات_يوم_فعاليات` / `event_sessions_per_day`
- `زمن_استراحات_فعاليات_دقيقة` / `event_break_minutes_total`
- `إيراد_تذاكر_فعاليات` / `event_ticket_revenue`
- `إيراد_رعاية_فعاليات` / `event_sponsorship_revenue`
- `إيراد_كلي_فعاليات` / `event_total_revenue`
- `تكلفة_حاضر_فعاليات` / `event_cost_per_attendee`
- `ربح_فعاليات` / `event_profit`
- `هامش_ربح_فعاليات_نسبة` / `event_profit_margin_percent`
- `نقطة_تعادل_تذاكر_فعاليات` / `event_break_even_tickets`
- `رضا_حضور_فعاليات_نسبة` / `event_satisfaction_percent`
- `نسبة_استبيان_فعاليات` / `event_survey_response_percent`
- `نسبة_عودة_حضور_فعاليات` / `event_returning_attendee_percent`
- `أجنحة_عارضين_فعاليات_مساحة_متر_مربع` / `event_exhibitor_area_m2`
- `زوار_جناح_متوسط_فعاليات` / `event_visitors_per_booth`
- `متوسط_حضور_يوم_قائمة_فعاليات` / `event_average_daily_attendance_list`
- `وصف_إشغال_قاعة_فعاليات` / `event_describe_occupancy`
- `هل_إشغال_فعاليات_مرتفع` / `event_occupancy_high`

## جمارك وتجارة دولية — `stdlib/جمارك_وتجارة_دولية.sahl` (30 عربية + 30 إنجليزية)

النطاق: قيمة جمركية ورسوم وضريبة وشحن وتأمين ووزن حجمي وحاويات ومهل ومستندات. مميزة عن: لوجستيات وقانون وتجارة إلكترونية؛ هنا استيراد وتصدير ورسوم حدود.

```sahl
استورد "stdlib/جمارك_وتجارة_دولية.sahl"
اطبع قيمة_جمركية_جمارك(100000، 8000، 1000)    # 109000
اطبع رسوم_جمركية_جمارك(109000، 10)    # 10900
اطبع ضريبة_استيراد_جمارك(109000، 10900، 14)    # 16786
اطبع تكلفة_هبوط_جمارك(109000، 10900، 16786، 5000)    # 141686
اطبع زيادة_تكلفة_هبوط_جمارك_نسبة(141686، 100000)    # 41.69
اطبع تكلفة_وحدة_مستوردة_جمارك(141686، 1000)    # 141.69
```

**حد صريح:** حسابات تقديرية على نسب بتدخلها؛ التعريفة والإعفاء والمنشأ بقرار الجمارك والمخلص المعتمد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `قيمة_جمركية_جمارك` / `customs_customs_value`
- `رسوم_جمركية_جمارك` / `customs_duty_amount`
- `ضريبة_استيراد_جمارك` / `customs_import_tax`
- `تكلفة_هبوط_جمارك` / `customs_landed_cost`
- `زيادة_تكلفة_هبوط_جمارك_نسبة` / `customs_landed_cost_increase_percent`
- `تكلفة_وحدة_مستوردة_جمارك` / `customs_landed_unit_cost`
- `وزن_حجمي_جوي_جمارك_كجم` / `customs_air_volumetric_weight_kg`
- `وزن_قابل_شحن_جمارك_كجم` / `customs_chargeable_weight_kg`
- `حجم_شحنة_جمارك_متر_مكعب` / `customs_shipment_volume_m3`
- `استغلال_حاوية_جمارك_نسبة` / `customs_container_utilization_percent`
- `حاويات_لازمة_جمارك` / `customs_containers_needed`
- `شحن_لكل_كجم_جمارك` / `customs_freight_per_kg`
- `تأمين_شحنة_جمارك` / `customs_insurance_amount`
- `زمن_عبور_شحنة_جمارك_يوم` / `customs_transit_days`
- `زمن_تخليص_جمارك_يوم` / `customs_clearance_days`
- `مهلة_كلية_استيراد_جمارك_يوم` / `customs_total_lead_time_days`
- `نسبة_شحنات_مفتشة_جمارك` / `customs_inspected_shipments_percent`
- `نسبة_شحنات_متأخرة_جمارك` / `customs_delayed_shipments_percent`
- `تكلفة_تأخير_جمارك_يوم` / `customs_delay_cost_per_day`
- `قيمة_صادرات_جمارك_شهر` / `customs_monthly_export_value`
- `ميزان_تجاري_جمارك` / `customs_trade_balance`
- `نسبة_تغطية_صادرات_جمارك` / `customs_export_coverage_percent`
- `محتوى_محلي_منشأ_جمارك_نسبة` / `customs_local_content_percent`
- `توفير_اتفاقية_جمارك` / `customs_agreement_saving`
- `سعر_بيع_مستورد_جمارك` / `customs_imported_selling_price`
- `هامش_استيراد_جمارك_نسبة` / `customs_import_margin_percent`
- `عملة_محولة_جمارك` / `customs_currency_converted`
- `متوسط_قيمة_شحنة_قائمة_جمارك` / `customs_average_shipment_value_list`
- `وصف_نسبة_رسوم_جمارك` / `customs_describe_duty_rate`
- `هل_تكلفة_هبوط_جمارك_مرتفعة` / `customs_landed_cost_high`

## مساحة وخرائط — `stdlib/مساحة_وخرائط.sahl` (30 عربية + 30 إنجليزية)

النطاق: مسافات وزوايا وإحداثيات ومساحات ومقياس رسم ومناسيب وانحدار ونقاط تحكم وGPS. مميزة عن: جغرافيا وبلديات وتخطيط مدن؛ هنا رفع مساحي وإحداثيات ومساحة قطعة.

```sahl
استورد "stdlib/مساحة_وخرائط.sahl"
اطبع مسافة_نقطتين_مساحي_متر(30، 40)    # 50
اطبع مسافة_مائلة_مساحي_متر(100، 10)    # 100.5
اطبع مسافة_أفقية_مساحي_متر(101، 10)    # 100.5
اطبع انحدار_مساحي_نسبة(8، 100)    # 8
اطبع منسوب_نقطة_مساحي_متر(100، 1.5، 2.3)    # 99.2
اطبع فرق_منسوب_مساحي_متر(108، 100)    # 8
```

**حد صريح:** حسابات مساحية تعليمية؛ الحدود والملكية والاعتماد بمساح مرخص وجهة رسمية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مسافة_نقطتين_مساحي_متر` / `survey_distance_m`
- `مسافة_مائلة_مساحي_متر` / `survey_slope_distance_m`
- `مسافة_أفقية_مساحي_متر` / `survey_horizontal_distance_m`
- `انحدار_مساحي_نسبة` / `survey_slope_percent`
- `منسوب_نقطة_مساحي_متر` / `survey_point_elevation_m`
- `فرق_منسوب_مساحي_متر` / `survey_elevation_difference_m`
- `مساحة_مستطيل_مساحي_متر_مربع` / `survey_rectangle_area_m2`
- `مساحة_مثلث_مساحي_متر_مربع` / `survey_triangle_area_m2`
- `مساحة_شبه_منحرف_مساحي_متر_مربع` / `survey_trapezoid_area_m2`
- `محيط_قطعة_مساحي_متر` / `survey_parcel_perimeter_m`
- `مساحة_فدان_مساحي` / `survey_area_feddans`
- `مساحة_قيراط_مساحي` / `survey_area_qirats`
- `مساحة_هكتار_مساحي` / `survey_area_hectares`
- `مقياس_رسم_مساحي_مسافة_حقيقية_متر` / `survey_map_real_distance_m`
- `مسافة_خريطة_مساحي_سم` / `survey_map_distance_cm`
- `مساحة_حقيقية_من_خريطة_مساحي_متر_مربع` / `survey_map_real_area_m2`
- `زاوية_درجات_دقائق_مساحي_درجة` / `survey_degrees_minutes_to_decimal`
- `اتجاه_عكسي_مساحي_درجة` / `survey_back_bearing_degrees`
- `مركبة_شرقية_مساحي_متر` / `survey_easting_component_m`
- `مركبة_شمالية_مساحي_متر` / `survey_northing_component_m`
- `خطأ_إغلاق_مساحي_متر` / `survey_closure_error_m`
- `دقة_نسبية_مساحي_مقام` / `survey_relative_precision_denominator`
- `نقاط_تحكم_لازمة_مساحي` / `survey_control_points_needed`
- `زمن_رصد_نقاط_مساحي_ساعة` / `survey_observation_hours`
- `حجم_حفر_مساحي_متر_مكعب` / `survey_excavation_volume_m3`
- `حجم_ردم_مساحي_متر_مكعب` / `survey_fill_volume_m3`
- `تكلفة_رفع_مساحي_فدان` / `survey_cost_per_feddan`
- `متوسط_مسافة_قائمة_مساحي` / `survey_average_distance_list`
- `وصف_انحدار_مساحي` / `survey_describe_slope`
- `هل_خطأ_إغلاق_مساحي_مرتفع` / `survey_closure_error_high`

## إلكترونيات وأنظمة مدمجة — `stdlib/إلكترونيات_وأنظمة_مدمجة.sahl` (30 عربية + 30 إنجليزية)

النطاق: مقاومات ومكثفات ومرشحات ومنظمات وPWM وADC وحساسات واتصال وطاقة وذاكرة. مميزة عن: كهرباء منازل وروبوتات وشبكات؛ هنا دوائر إلكترونية ومتحكمات وحساسات.

```sahl
استورد "stdlib/إلكترونيات_وأنظمة_مدمجة.sahl"
اطبع تيار_قانون_أوم_إلكترونيات_أمبير(5، 250)    # 0.02
اطبع جهد_مقاومة_إلكترونيات_فولت(0.02، 250)    # 5
اطبع مقاومة_لازمة_إلكترونيات_أوم(5، 0.02)    # 250
اطبع قدرة_مقاومة_إلكترونيات_واط(5، 0.02)    # 0.1
اطبع مقاومة_توالي_إلكترونيات_أوم(100، 220)    # 320
اطبع مقاومة_توازي_إلكترونيات_أوم(100، 100)    # 50
```

**حد صريح:** حسابات دائرة تعليمية؛ سلامة الجهد والحرارة والبطارية بمواصفات المكونات ومختص، ولا تجرب على كهرباء منزل.

الدوال العربية كلها وبدائلها الإنجليزية:

- `تيار_قانون_أوم_إلكترونيات_أمبير` / `embedded_ohms_law_current_a`
- `جهد_مقاومة_إلكترونيات_فولت` / `embedded_resistor_voltage_v`
- `مقاومة_لازمة_إلكترونيات_أوم` / `embedded_required_resistance_ohms`
- `قدرة_مقاومة_إلكترونيات_واط` / `embedded_resistor_power_w`
- `مقاومة_توالي_إلكترونيات_أوم` / `embedded_series_resistance_ohms`
- `مقاومة_توازي_إلكترونيات_أوم` / `embedded_parallel_resistance_ohms`
- `مقسم_جهد_إلكترونيات_فولت` / `embedded_voltage_divider_v`
- `مقاومة_ليد_إلكترونيات_أوم` / `embedded_led_resistor_ohms`
- `ثابت_زمن_مقاومة_مكثف_إلكترونيات_ثانية` / `embedded_rc_time_constant_seconds`
- `تردد_قطع_مرشح_إلكترونيات_هرتز` / `embedded_rc_cutoff_hz`
- `سعة_توازي_إلكترونيات_ميكروفاراد` / `embedded_parallel_capacitance_uf`
- `سعة_توالي_إلكترونيات_ميكروفاراد` / `embedded_series_capacitance_uf`
- `طاقة_مكثف_إلكترونيات_جول` / `embedded_capacitor_energy_j`
- `حرارة_منظم_خطي_إلكترونيات_واط` / `embedded_linear_regulator_heat_w`
- `كفاءة_منظم_إلكترونيات_نسبة` / `embedded_regulator_efficiency_percent`
- `دورة_عمل_نبض_إلكترونيات_نسبة` / `embedded_pwm_duty_percent`
- `جهد_متوسط_نبض_إلكترونيات_فولت` / `embedded_pwm_average_voltage_v`
- `دقة_محول_تناظري_إلكترونيات_مللي_فولت` / `embedded_adc_resolution_mv`
- `قراءة_محول_إلكترونيات_عدد` / `embedded_adc_reading_counts`
- `جهد_من_قراءة_محول_إلكترونيات_فولت` / `embedded_adc_voltage_v`
- `معدل_عينات_حساس_إلكترونيات_هرتز` / `embedded_sensor_sample_rate_hz`
- `بيانات_حساس_إلكترونيات_كيلوبايت_يوم` / `embedded_sensor_data_kb_day`
- `زمن_إرسال_تسلسلي_إلكترونيات_مللي_ثانية` / `embedded_serial_send_ms`
- `عمر_بطارية_حساس_إلكترونيات_يوم` / `embedded_sensor_battery_days`
- `تيار_متوسط_نوم_إلكترونيات_مللي_أمبير` / `embedded_average_sleep_current_ma`
- `ذاكرة_برنامج_إلكترونيات_نسبة` / `embedded_flash_usage_percent`
- `تكلفة_لوحة_إلكترونيات` / `embedded_board_cost`
- `متوسط_تيار_قائمة_إلكترونيات` / `embedded_average_current_list`
- `وصف_استهلاك_طاقة_إلكترونيات` / `embedded_describe_power`
- `هل_حرارة_منظم_إلكترونيات_مرتفعة` / `embedded_regulator_temperature_high`
