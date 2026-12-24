# مكتبة موجة AD — 24 مجالاً مميزاً جديداً

موجة AD بتضيف **24 وحدة مكتبة قياسية** في مجالات ماكانتش موجودة:
تقنية حيوية ووراثة، مواد نانوية ومتقدمة، حوسبة كمية، فلسفة ومنطق، ترميم تراث ومباني، نقل عام وحركة مرور، تصميم داخلي، تنسيق زهور وهدايا، ألعاب لوحية وبطاقات، جمع طوابع وعملات، علم أنساب وعائلات، مختبرات وتحاليل، أشعة وتصوير طبي، تمريض ورعاية منزلية، سمعيات ونطق وتخاطب، فنون قتالية، إبحار شراعي، تنوع حيوي ومحميات، علوم تربة وتصحر، مخابز وحلويات، تخمير ومخللات، بلاستيك ومطاط، ورق وكرتون، سلامة مهنية وصحة بيئة عمل.

كل وحدة فيها **30 دالة عربية + 30 بديلاً إنجليزياً** بنفس النتيجة،
يعني **720 دالة عربية و720 بديلاً إنجليزياً** (1440 تعريفاً، غير
120 دالة مساعدة تقريب وحراسة حدود). كل دالة عربية وإنجليزية
متمرنة في `tests/test_waveAD_stdlib.py` بنواتج محسوبة مستقلاً،
و120 برنامج إثبات في `examples/programs-waveAD/` بيغطوا الدوال
العربية ال720 كلها، وتطبيق إثبات `examples/waveAD-studio`.

**بصراحة:** التحقق مفسر وتوليد Java وترجمة javac وبناء APK وتدقيقه؛
التشغيل على Galaxy A72 لسه تجربة صاحبه، ومفيش ادعاء إنه اتجرب
على الهاتف. الحسابات تقديرية/تعليمية على أعداد بتدخلها، وحد كل
مجال مكتوب تحت اسمه — مش بديل عن مختص ولا جهة رسمية.

## تقنية حيوية ووراثة — `stdlib/تقنية_حيوية_ووراثة.sahl` (30 عربية + 30 إنجليزية)

النطاق: تركيز ونقاء حمض نووي ونسخ وخلايا وتخفيف وبادئات وتكلفة تجارب. مميزة عن: صيدلة وطب بشري وحسابات طبية؛ هنا حسابات معمل تقنية حيوية على قياسات بتدخلها.

```sahl
استورد "stdlib/تقنية_حيوية_ووراثة.sahl"
اطبع تركيز_حمض_نووي_حيوي_نانوجرام_ميكرولتر(0.8، 10)    # 400
اطبع نقاء_عينة_حيوي_نسبة_260_280(1.44، 0.8)    # 1.8
اطبع كتلة_حمض_نووي_كلية_حيوي_نانوجرام(400، 25)    # 10000
اطبع حجم_عينة_لازم_حيوي_ميكرولتر(1000، 400)    # 2.5
اطبع عدد_نسخ_تقريبي_حيوي_مليون(100، 1000)    # 91.2
اطبع نسبة_خلايا_حية_حيوي(920، 1000)    # 92
```

**حد صريح:** حسابات معملية تعليمية على قياسات بتدخلها؛ مش بروتوكول تجربة ولا تشخيص ولا تعليمات تعديل وراثي، والشغل المعملي بإشراف مختص ولوائح سلامة حيوية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `تركيز_حمض_نووي_حيوي_نانوجرام_ميكرولتر` / `bio_dna_concentration_ng_ul`
- `نقاء_عينة_حيوي_نسبة_260_280` / `bio_sample_purity_ratio`
- `كتلة_حمض_نووي_كلية_حيوي_نانوجرام` / `bio_total_dna_mass_ng`
- `حجم_عينة_لازم_حيوي_ميكرولتر` / `bio_sample_volume_needed_ul`
- `عدد_نسخ_تقريبي_حيوي_مليون` / `bio_approx_copy_number_million`
- `نسبة_خلايا_حية_حيوي` / `bio_viable_cells_percent`
- `خلايا_كلية_من_تركيز_حيوي_مليون` / `bio_total_cells_million`
- `زمن_تضاعف_خلايا_حيوي_ساعة` / `bio_cell_doubling_time_hours`
- `تضاعفات_خلايا_حيوي` / `bio_cell_doublings`
- `خلايا_بعد_زمن_حيوي_مليون` / `bio_cells_after_time_million`
- `كفاءة_تحويل_حيوي_مستعمرة_ميكروجرام` / `bio_transformation_efficiency`
- `مستعمرات_متوقعة_حيوي` / `bio_expected_colonies`
- `نسبة_نجاح_تجارب_حيوي` / `bio_experiment_success_percent`
- `عينات_لازمة_حيوي` / `bio_samples_needed`
- `حجم_محلول_أم_حيوي_مل` / `bio_stock_solution_volume_ml`
- `حجم_مذيب_تخفيف_حيوي_مل` / `bio_diluent_volume_ml`
- `معامل_تخفيف_حيوي` / `bio_dilution_factor`
- `تركيز_بعد_تخفيف_حيوي` / `bio_concentration_after_dilution`
- `درجة_انصهار_بادئ_تقريبية_حيوي` / `bio_approx_primer_melting_c`
- `نسبة_جوانين_سيتوزين_حيوي` / `bio_gc_content_percent`
- `طول_بادئ_من_قواعد_حيوي` / `bio_primer_length_bases`
- `إنتاجية_استخلاص_حيوي_ميكروجرام_جرام` / `bio_extraction_yield_ug_g`
- `تكلفة_عينة_حيوي` / `bio_cost_per_sample`
- `تكلفة_تجربة_حيوي` / `bio_experiment_cost`
- `زمن_تشغيل_جهاز_حيوي_ساعة` / `bio_instrument_run_hours`
- `نسبة_تلوث_تقريبية_حيوي` / `bio_approx_contamination_percent`
- `معامل_اختلاف_قياس_حيوي_نسبة` / `bio_measurement_cv_percent`
- `متوسط_تركيز_قائمة_حيوي` / `bio_average_concentration_list`
- `وصف_نقاء_عينة_حيوي` / `bio_describe_sample_purity`
- `هل_نقاء_عينة_حيوي_مرتفع` / `bio_sample_purity_high`

## مواد نانوية ومتقدمة — `stdlib/مواد_نانوية_ومتقدمة.sahl` (30 عربية + 30 إنجليزية)

النطاق: جسيمات وأغشية رقيقة ومسامية وقوة شد وترسيب وتصنيع مواد متقدمة. مميزة عن: كيمياء وفيزياء عامة وإلكترونيات مدمجة؛ هنا هندسة مواد على مقياس النانو والغشاء.

```sahl
استورد "stdlib/مواد_نانوية_ومتقدمة.sahl"
اطبع مساحة_سطح_جسيم_كروي_نانو_نانومتر_مربع(10)    # 1256.64
اطبع حجم_جسيم_كروي_نانو_نانومتر_مكعب(10)    # 4188.79
اطبع نسبة_سطح_حجم_جسيم_نانو(10)    # 0.3
اطبع قطر_جسيم_من_نصف_قطر_نانو(15)    # 30
اطبع عدد_جسيمات_نانو_تريليون(10، 2)    # 5
اطبع سمك_غشاء_نانو_نانومتر(40، 2.5)    # 100
```

**حد صريح:** تقديرات هندسية أولية على أبعاد وقياسات بتدخلها؛ مش مواصفة مادة ولا سلامة تعامل، والتصنيع والقياس بمختبر ومختص مواد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_سطح_جسيم_كروي_نانو_نانومتر_مربع` / `nano_sphere_surface_area_nm2`
- `حجم_جسيم_كروي_نانو_نانومتر_مكعب` / `nano_sphere_volume_nm3`
- `نسبة_سطح_حجم_جسيم_نانو` / `nano_surface_volume_ratio`
- `قطر_جسيم_من_نصف_قطر_نانو` / `nano_particle_diameter_from_radius`
- `عدد_جسيمات_نانو_تريليون` / `nano_particle_count_trillion`
- `سمك_غشاء_نانو_نانومتر` / `nano_film_thickness_nm`
- `طبقات_لازمة_سمك_نانو` / `nano_layers_needed_for_thickness`
- `مقاومة_غشاء_نانو_أوم` / `nano_film_resistance_ohm`
- `توصيلية_مادة_نانو_نسبة_مرجع` / `nano_conductivity_percent_of_reference`
- `قوة_شد_نوعية_نانو` / `nano_specific_tensile_strength`
- `معامل_مرونة_تقريبي_نانو_جيجا` / `nano_approx_elastic_modulus_gpa`
- `انفعال_مادة_نانو_نسبة` / `nano_material_strain_percent`
- `إجهاد_مادة_نانو_ميجا` / `nano_material_stress_mpa`
- `طاقة_سطح_كلية_نانو_ملي_جول` / `nano_total_surface_energy_mj`
- `فرق_زاوية_تلامس_نانو_درجة` / `nano_contact_angle_difference_degrees`
- `نسبة_مسامية_نانو` / `nano_porosity_percent`
- `كثافة_ظاهرية_مادة_نانو` / `nano_bulk_density`
- `مساحة_سطح_نوعية_نانو_متر_جرام` / `nano_specific_surface_area_m2_g`
- `حجم_مسام_نوعي_نانو` / `nano_specific_pore_volume`
- `معدل_ترسيب_غشاء_نانو_نانومتر_دقيقة` / `nano_film_deposition_rate_nm_min`
- `زمن_ترسيب_غشاء_نانو_دقيقة` / `nano_film_deposition_minutes`
- `كفاءة_تصنيع_مادة_نانو_نسبة` / `nano_material_process_efficiency_percent`
- `هدر_تصنيع_مادة_نانو_نسبة` / `nano_material_process_waste_percent`
- `تكلفة_جرام_مادة_نانو` / `nano_cost_per_gram`
- `إنتاجية_مفاعل_نانو_جرام_ساعة` / `nano_reactor_yield_g_hour`
- `نسبة_جسيمات_ضمن_مواصفة_نانو` / `nano_particles_in_spec_percent`
- `انحراف_قطر_جسيمات_نانو_نسبة` / `nano_particle_diameter_deviation_percent`
- `متوسط_قطر_جسيمات_قائمة_نانو` / `nano_average_particle_diameter_list`
- `وصف_مسامية_مادة_نانو` / `nano_describe_material_porosity`
- `هل_انحراف_قطر_جسيمات_نانو_مرتفع` / `nano_particle_diameter_deviation_high`

## حوسبة كمية — `stdlib/حوسبة_كمية.sahl` (30 عربية + 30 إنجليزية)

النطاق: كيوبتات وحالات وبوابات وعمق دائرة وطلقات قياس وتصحيح خطأ وتكلفة تشغيل. مميزة عن: ذكاء اصطناعي وتعلم آلة وشبكات؛ هنا نموذج الحوسبة الكمية وقياسها نفسه.

```sahl
استورد "stdlib/حوسبة_كمية.sahl"
اطبع عدد_حالات_كيوبتات_كمي(10)    # 1024
اطبع كيوبتات_لازمة_حالات_كمي(1000)    # 10
اطبع احتمال_قياس_حالة_كمي_نسبة(0.5)    # 25
اطبع سعة_من_احتمال_كمي(25)    # 0.5
اطبع بوابات_دائرة_كلية_كمي(20، 15)    # 300
اطبع عمق_دائرة_كمي(300، 15)    # 20
```

**حد صريح:** حسابات تعليمية على نموذج بتدخل أعداده؛ مش تشغيل جهاز كمي حقيقي ولا ادعاء تفوق كمي ولا وعد بفك تشفير.

الدوال العربية كلها وبدائلها الإنجليزية:

- `عدد_حالات_كيوبتات_كمي` / `quantum_qubit_state_count`
- `كيوبتات_لازمة_حالات_كمي` / `quantum_qubits_needed_for_states`
- `احتمال_قياس_حالة_كمي_نسبة` / `quantum_measurement_probability_percent`
- `سعة_من_احتمال_كمي` / `quantum_amplitude_from_probability`
- `بوابات_دائرة_كلية_كمي` / `quantum_total_circuit_gates`
- `عمق_دائرة_كمي` / `quantum_circuit_depth`
- `زمن_دائرة_كمي_ميكروثانية` / `quantum_circuit_time_microseconds`
- `نسبة_بوابات_ثنائية_كمي` / `quantum_two_qubit_gate_percent`
- `خطأ_دائرة_تقريبي_كمي_نسبة` / `quantum_approx_circuit_error_percent`
- `نجاح_دائرة_تقريبي_كمي_نسبة` / `quantum_approx_circuit_success_percent`
- `طلقات_قياس_لازمة_كمي` / `quantum_measurement_shots_needed`
- `خطأ_قياس_كمي_نسبة` / `quantum_measurement_error_percent`
- `زمن_تنفيذ_طلقات_كمي_ثانية` / `quantum_shots_runtime_seconds`
- `تكلفة_تشغيل_كمي` / `quantum_quantum_run_cost`
- `نسبة_كيوبتات_عاملة_كمي` / `quantum_working_qubits_percent`
- `كيوبتات_فيزيائية_لازمة_كمي` / `quantum_physical_qubits_needed`
- `نسبة_عبء_تصحيح_خطأ_كمي` / `quantum_error_correction_overhead_ratio`
- `زمن_تماسك_متبقي_كمي_ميكروثانية` / `quantum_coherence_time_remaining_us`
- `نسبة_زمن_دائرة_تماسك_كمي` / `quantum_circuit_coherence_time_percent`
- `أمانة_بوابة_كمي_نسبة` / `quantum_gate_fidelity_percent`
- `معدل_خطأ_بوابة_كمي_نسبة` / `quantum_gate_error_rate_percent`
- `حالات_أزواج_متشابكة_كمي` / `quantum_entangled_pair_states`
- `حجم_ذاكرة_حالة_كمي_ميجا` / `quantum_statevector_memory_mb`
- `سرعة_معالجة_دوائر_كمي_دائرة_ساعة` / `quantum_circuits_per_hour`
- `طاقة_تشغيل_كمي_كيلوواط_ساعة` / `quantum_quantum_energy_kwh`
- `تكلفة_كيوبت_ساعة_كمي` / `quantum_cost_per_qubit_hour`
- `نسبة_استغلال_جهاز_كمي` / `quantum_device_utilization_percent`
- `متوسط_أمانة_بوابات_قائمة_كمي` / `quantum_average_gate_fidelity_list`
- `وصف_خطأ_دائرة_كمي` / `quantum_describe_circuit_error`
- `هل_خطأ_دائرة_كمي_مرتفع` / `quantum_circuit_error_high`

## فلسفة ومنطق — `stdlib/فلسفة_ومنطق.sahl` (30 عربية + 30 إنجليزية)

النطاق: جداول حقيقة وصيغ وحجج ومقدمات وقراءة فلسفية ومناقشة وندوات. مميزة عن: لغويات وعلم نفس وتعليم؛ هنا بنية الصيغة والحجة والقراءة الفلسفية.

```sahl
استورد "stdlib/فلسفة_ومنطق.sahl"
اطبع عدد_صفوف_جدول_حقيقة_منطق(4)    # 16
اطبع متغيرات_من_صفوف_جدول_منطق(16)    # 4
اطبع نسبة_صفوف_صادقة_منطق(12، 16)    # 75
اطبع صفوف_كاذبة_جدول_منطق(16، 12)    # 4
اطبع صيغ_حقيقة_ممكنة_منطق(3)    # 256
اطبع عدد_روابط_منطقية_منطق(3، 2، 1، 4)    # 10
```

**حد صريح:** حسابات تنظيمية وتعليمية؛ الدرجة التقريبية لقوة الحجة مش حكم على صدقها، والصدق بالبرهان والمصادر.

الدوال العربية كلها وبدائلها الإنجليزية:

- `عدد_صفوف_جدول_حقيقة_منطق` / `logic_truth_table_rows`
- `متغيرات_من_صفوف_جدول_منطق` / `logic_variables_from_truth_rows`
- `نسبة_صفوف_صادقة_منطق` / `logic_true_rows_percent`
- `صفوف_كاذبة_جدول_منطق` / `logic_false_truth_rows`
- `صيغ_حقيقة_ممكنة_منطق` / `logic_possible_truth_functions`
- `عدد_روابط_منطقية_منطق` / `logic_logical_connective_count`
- `تعقيد_صيغة_تقريبي_منطق` / `logic_approx_formula_complexity`
- `نسبة_مقدمات_مدعومة_منطق` / `logic_supported_premises_percent`
- `قوة_حجة_تقريبية_منطق` / `logic_approx_argument_strength`
- `درجة_اتفاق_مقيمين_منطق_نسبة` / `logic_rater_agreement_percent`
- `خلاف_مقيمين_منطق_نسبة` / `logic_rater_disagreement_percent`
- `زمن_قراءة_نص_فلسفي_منطق_دقيقة` / `logic_philosophy_reading_minutes`
- `صفحات_يوم_لإنهاء_كتاب_منطق` / `logic_pages_per_day_to_finish`
- `أيام_قراءة_كتاب_منطق` / `logic_book_reading_days`
- `نسبة_إنجاز_قراءة_منطق` / `logic_reading_progress_percent`
- `ملاحظات_لكل_صفحة_منطق` / `logic_notes_per_page`
- `اقتباسات_موثقة_نسبة_منطق` / `logic_documented_quotes_percent`
- `مصادر_أولية_نسبة_منطق` / `logic_primary_sources_percent`
- `تنوع_مصادر_منطق_نسبة` / `logic_source_diversity_percent`
- `كلمات_مقال_منطق` / `logic_essay_word_count`
- `فقرات_لازمة_مقال_منطق` / `logic_essay_paragraphs_needed`
- `زمن_مناقشة_لكل_متحدث_منطق_دقيقة` / `logic_discussion_minutes_per_speaker`
- `جولات_مناقشة_كاملة_منطق` / `logic_complete_discussion_rounds`
- `نسبة_مشاركة_مناقشة_منطق` / `logic_discussion_participation_percent`
- `أسئلة_لكل_ساعة_مناقشة_منطق` / `logic_questions_per_discussion_hour`
- `تكلفة_ندوة_منطق` / `logic_seminar_cost`
- `رضا_حضور_ندوة_منطق_نسبة` / `logic_seminar_satisfaction_percent`
- `متوسط_قوة_حجة_قائمة_منطق` / `logic_average_argument_strength_list`
- `وصف_قوة_حجة_منطق` / `logic_describe_argument_strength`
- `هل_قوة_حجة_منطق_مرتفعة` / `logic_argument_strength_high`

## ترميم تراث ومباني — `stdlib/ترميم_تراث_ومباني.sahl` (30 عربية + 30 إنجليزية)

النطاق: واجهات وتلف وأحجار ومونة ورطوبة وملوحة وتوثيق وسقالات وتكلفة ترميم. مميزة عن: آثار وتاريخ وإنشاءات ودهانات؛ هنا حسابات ترميم مبنى قائم وتوثيقه.

```sahl
استورد "stdlib/ترميم_تراث_ومباني.sahl"
اطبع مساحة_واجهة_ترميم_متر_مربع(20، 8)    # 160
اطبع مساحة_تلف_ترميم_نسبة(32، 160)    # 20
اطبع أحجار_بديلة_لازمة_ترميم(32، 0.25)    # 128
اطبع مونة_لازمة_ترميم_كجم(160، 12)    # 1920
اطبع أكياس_جير_لازمة_ترميم(1920، 25)    # 77
اطبع تكلفة_مواد_ترميم(1920، 40)    # 76800
```

**حد صريح:** تقديرات كميات وتكلفة أولية؛ مش تصميم ترميم ولا بديل مهندس ترميم وجهة آثار، والتدخل في مبنى أثري بموافقات ومختصين.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_واجهة_ترميم_متر_مربع` / `heritage_facade_area_m2`
- `مساحة_تلف_ترميم_نسبة` / `heritage_damaged_area_percent`
- `أحجار_بديلة_لازمة_ترميم` / `heritage_replacement_stones_needed`
- `مونة_لازمة_ترميم_كجم` / `heritage_mortar_needed_kg`
- `أكياس_جير_لازمة_ترميم` / `heritage_lime_bags_needed`
- `تكلفة_مواد_ترميم` / `heritage_restoration_materials_cost`
- `تكلفة_عمالة_ترميم` / `heritage_restoration_labor_cost`
- `تكلفة_مشروع_ترميم_كلية` / `heritage_total_restoration_project_cost`
- `نسبة_إنجاز_ترميم` / `heritage_restoration_progress_percent`
- `أيام_متبقية_ترميم` / `heritage_restoration_days_remaining`
- `إنتاجية_فريق_ترميم_متر_يوم` / `heritage_team_productivity_m2_day`
- `عمال_لازمون_ترميم` / `heritage_restoration_workers_needed`
- `رطوبة_جدار_ترميم_نسبة` / `heritage_wall_moisture_percent`
- `ملوحة_عينة_ترميم_نسبة` / `heritage_sample_salinity_percent`
- `سمك_طبقة_حماية_ترميم_مم` / `heritage_protective_coat_thickness_mm`
- `حجم_طلاء_حماية_ترميم_لتر` / `heritage_protective_coating_volume_liters`
- `عدد_صور_توثيق_ترميم` / `heritage_documentation_photo_count`
- `نسبة_عناصر_موثقة_ترميم` / `heritage_documented_elements_percent`
- `عناصر_عاجلة_نسبة_ترميم` / `heritage_urgent_elements_percent`
- `تكلفة_متر_ترميم` / `heritage_restoration_cost_per_m2`
- `نسبة_تجاوز_ميزانية_ترميم` / `heritage_budget_overrun_percent`
- `وفورات_ميزانية_ترميم` / `heritage_budget_savings`
- `زمن_جفاف_مونة_ترميم_يوم` / `heritage_mortar_drying_days`
- `حمل_سقالة_ترميم_كجم_متر_مربع` / `heritage_scaffold_load_kg_m2`
- `وحدات_سقالة_لازمة_ترميم` / `heritage_scaffold_units_needed`
- `فحوص_مختبر_ترميم_عدد` / `heritage_laboratory_tests_count`
- `نسبة_فحوص_ناجحة_ترميم` / `heritage_passed_tests_percent`
- `متوسط_رطوبة_جدار_قائمة_ترميم` / `heritage_average_wall_moisture_list`
- `وصف_تلف_واجهة_ترميم` / `heritage_describe_facade_damage`
- `هل_تلف_واجهة_ترميم_مرتفع` / `heritage_facade_damage_high`

## نقل عام وحركة مرور — `stdlib/نقل_عام_وحركة.sahl` (30 عربية + 30 إنجليزية)

النطاق: تردد وسعة وانتظار وحمولة وتشغيل خطوط وانبعاثات راكب ومحطات وتأخير. مميزة عن: سكك حديدية وجراجات ولوجستيات وبلديات؛ هنا تشغيل خط نقل عام وحركة ركابه.

```sahl
استورد "stdlib/نقل_عام_وحركة.sahl"
اطبع ركاب_ساعة_نقل_عام(12، 50، 80)    # 480
اطبع زمن_رحلة_نقل_عام_دقيقة(15، 25)    # 36
اطبع سرعة_تشغيل_نقل_عام_كم_ساعة(15، 36)    # 25
اطبع تردد_مركبات_نقل_عام_دقيقة(90، 18)    # 5
اطبع مركبات_لازمة_خط_نقل_عام(90، 5)    # 18
اطبع انتظار_متوسط_نقل_عام_دقيقة(6)    # 3
```

**حد صريح:** تقديرات تشغيل على طلب وأزمنة بتدخلها؛ مش خطة نقل رسمية ولا دراسة مرور، والقرار ببيانات عدّ وجهة نقل مختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `ركاب_ساعة_نقل_عام` / `transit_passengers_per_hour`
- `زمن_رحلة_نقل_عام_دقيقة` / `transit_trip_time_minutes`
- `سرعة_تشغيل_نقل_عام_كم_ساعة` / `transit_operating_speed_kmh`
- `تردد_مركبات_نقل_عام_دقيقة` / `transit_vehicle_headway_minutes`
- `مركبات_لازمة_خط_نقل_عام` / `transit_vehicles_needed_for_line`
- `انتظار_متوسط_نقل_عام_دقيقة` / `transit_average_wait_minutes`
- `سعة_خط_نقل_عام_راكب_ساعة` / `transit_line_capacity_passengers_hour`
- `عامل_حمولة_نقل_عام_نسبة` / `transit_load_factor_percent`
- `إيراد_خط_نقل_عام_يوم` / `transit_daily_line_revenue`
- `تكلفة_تشغيل_نقل_عام_يوم` / `transit_daily_operating_cost`
- `نسبة_تغطية_تكلفة_نقل_عام` / `transit_cost_recovery_percent`
- `عجز_تشغيل_نقل_عام_يوم` / `transit_daily_operating_deficit`
- `ركاب_لكل_كم_مركبة_نقل_عام` / `transit_passengers_per_vehicle_km`
- `كيلومترات_مركبات_نقل_عام_يوم` / `transit_daily_vehicle_kilometers`
- `وقود_أسطول_نقل_عام_لتر_يوم` / `transit_daily_fleet_fuel_liters`
- `انبعاثات_أسطول_نقل_عام_كجم_يوم` / `transit_daily_fleet_emissions_kg`
- `انبعاثات_راكب_نقل_عام_جرام` / `transit_emissions_per_passenger_grams`
- `نسبة_رحلات_في_الموعد_نقل_عام` / `transit_on_time_trips_percent`
- `تأخير_متوسط_رحلة_نقل_عام_دقيقة` / `transit_average_trip_delay_minutes`
- `محطات_لازمة_خط_نقل_عام` / `transit_stations_needed_for_line`
- `تباعد_محطات_متوسط_نقل_عام_متر` / `transit_average_station_spacing_m`
- `زمن_توقف_محطات_كلي_نقل_عام_دقيقة` / `transit_total_station_dwell_minutes`
- `نسبة_زمن_توقف_رحلة_نقل_عام` / `transit_dwell_time_percent_of_trip`
- `طلب_ذروة_نقل_عام_راكب` / `transit_peak_demand_passengers`
- `مركبات_احتياط_نقل_عام` / `transit_reserve_vehicles`
- `توافر_أسطول_نقل_عام_نسبة` / `transit_fleet_availability_percent`
- `صيانة_مركبة_نقل_عام_شهر` / `transit_monthly_vehicle_maintenance_cost`
- `متوسط_تأخير_رحلات_قائمة_نقل_عام` / `transit_average_trip_delay_list`
- `وصف_حمولة_خط_نقل_عام` / `transit_describe_line_load`
- `هل_تأخير_خط_نقل_عام_مرتفع` / `transit_line_delay_high`

## تصميم داخلي — `stdlib/تصميم_داخلي.sahl` (30 عربية + 30 إنجليزية)

النطاق: غرف وجدران ودهان وأرضية وسجاد وإضاءة وستائر وأثاث وتخزين وتشطيب. مميزة عن: أثاث ونجارة ودهانات وعزل وعقارات؛ هنا تخطيط فراغ داخلي وكمياته.

```sahl
استورد "stdlib/تصميم_داخلي.sahl"
اطبع مساحة_غرفة_داخلي_متر_مربع(5، 4)    # 20
اطبع محيط_غرفة_داخلي_متر(5، 4)    # 18
اطبع مساحة_جدران_صافية_داخلي_متر_مربع(18، 2.8، 6)    # 44.4
اطبع دهان_لازم_داخلي_لتر(44.4، 2، 10)    # 8.88
اطبع علب_دهان_لازمة_داخلي(8.88، 4)    # 3
اطبع أرضية_لازمة_مع_هدر_داخلي_متر_مربع(20، 10)    # 22
```

**حد صريح:** تقديرات كميات وتكلفة أولية؛ مش مخطط تنفيذي ولا بديل مصمم ومهندس، والكهرباء والتكييف بمتخصص وقياس فعلي.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مساحة_غرفة_داخلي_متر_مربع` / `interior_room_area_m2`
- `محيط_غرفة_داخلي_متر` / `interior_room_perimeter_m`
- `مساحة_جدران_صافية_داخلي_متر_مربع` / `interior_net_wall_area_m2`
- `دهان_لازم_داخلي_لتر` / `interior_paint_needed_liters`
- `علب_دهان_لازمة_داخلي` / `interior_paint_cans_needed`
- `أرضية_لازمة_مع_هدر_داخلي_متر_مربع` / `interior_flooring_needed_with_waste_m2`
- `علب_أرضية_لازمة_داخلي` / `interior_flooring_boxes_needed`
- `مساحة_سجاد_داخلي_متر_مربع` / `interior_rug_area_m2`
- `نسبة_سجاد_غرفة_داخلي` / `interior_rug_room_percent`
- `إضاءة_لازمة_داخلي_لومن` / `interior_lighting_needed_lumens`
- `وحدات_إضاءة_لازمة_داخلي` / `interior_light_fixtures_needed`
- `قدرة_إضاءة_كلية_داخلي_واط` / `interior_total_lighting_power_watts`
- `قماش_ستائر_لازم_داخلي_متر` / `interior_curtain_fabric_needed_m`
- `طول_ستارة_داخلي_متر` / `interior_curtain_length_m`
- `نسبة_بصمة_أثاث_غرفة_داخلي` / `interior_furniture_footprint_percent`
- `مساحة_حركة_متبقية_داخلي_متر_مربع` / `interior_remaining_circulation_area_m2`
- `عرض_ممر_متبقي_داخلي_متر` / `interior_remaining_walkway_width_m`
- `رفوف_كتب_لازمة_داخلي` / `interior_bookshelves_needed`
- `حجم_تخزين_داخلي_متر_مكعب` / `interior_storage_volume_m3`
- `وحدات_خزائن_لازمة_داخلي` / `interior_wardrobe_units_needed`
- `تكلفة_تشطيب_متر_داخلي` / `interior_finishing_cost_per_m2`
- `تكلفة_غرفة_كلية_داخلي` / `interior_total_room_cost`
- `نسبة_ميزانية_أثاث_داخلي` / `interior_furniture_budget_percent`
- `إضاءة_طبيعية_نسبة_داخلي` / `interior_daylight_ratio_percent`
- `حجم_غرفة_داخلي_متر_مكعب` / `interior_room_volume_m3`
- `هواء_تهوية_لازم_داخلي_متر_مكعب_ساعة` / `interior_ventilation_airflow_m3_hour`
- `نقاط_كهرباء_مقترحة_داخلي` / `interior_suggested_power_outlets`
- `متوسط_تكلفة_متر_قائمة_داخلي` / `interior_average_cost_per_m2_list`
- `وصف_إضاءة_طبيعية_داخلي` / `interior_describe_daylight_ratio`
- `هل_أثاث_غرفة_داخلي_مزدحم` / `interior_room_furniture_crowded`

## تنسيق زهور وهدايا — `stdlib/تنسيق_زهور_وهدايا.sahl` (30 عربية + 30 إنجليزية)

النطاق: باقات وسيقان وتكلفة وبيع وماء مزهرية وذبول وطلبات ومناسبات وتوصيل ومخزون. مميزة عن: حدائق وتنسيق مواقع وضيافة وتنظيم فعاليات؛ هنا محل زهور وباقة وطلبها.

```sahl
استورد "stdlib/تنسيق_زهور_وهدايا.sahl"
اطبع سيقان_باقات_كلية_زهور(20، 12)    # 240
اطبع باقات_من_سيقان_زهور(250، 12)    # 20
اطبع سيقان_متبقية_بعد_باقات_زهور(250، 12)    # 10
اطبع تكلفة_سيقان_باقة_زهور(12، 25)    # 300
اطبع تكلفة_باقة_كلية_زهور(300، 60، 90)    # 450
اطبع سعر_بيع_باقة_زهور(450، 60)    # 720
```

**حد صريح:** حسابات محل وتكلفة على أسعار بتدخلها؛ عمر الزهرة وذبولها تقدير بيتغير بالنوع والحرارة والعناية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `سيقان_باقات_كلية_زهور` / `florist_total_bouquet_stems`
- `باقات_من_سيقان_زهور` / `florist_bouquets_from_stems`
- `سيقان_متبقية_بعد_باقات_زهور` / `florist_stems_remaining_after_bouquets`
- `تكلفة_سيقان_باقة_زهور` / `florist_bouquet_stems_cost`
- `تكلفة_باقة_كلية_زهور` / `florist_total_bouquet_cost`
- `سعر_بيع_باقة_زهور` / `florist_bouquet_selling_price`
- `هامش_ربح_باقة_زهور_نسبة` / `florist_bouquet_profit_margin_percent`
- `ربح_باقة_واحدة_زهور` / `florist_profit_per_bouquet`
- `باقات_تعادل_يوم_زهور` / `florist_daily_bouquet_break_even`
- `ماء_مزهرية_زهور_لتر` / `florist_vase_water_liters`
- `غذاء_زهور_لازم_زهور_جرام` / `florist_flower_food_needed_grams`
- `عمر_عرض_متبقي_زهور_يوم` / `florist_remaining_vase_life_days`
- `نسبة_ذبول_سيقان_زهور` / `florist_stem_wilt_percent`
- `سيقان_صالحة_بعد_ذبول_زهور` / `florist_usable_stems_after_wilt`
- `طلب_سيقان_أسبوع_زهور` / `florist_weekly_stem_order`
- `زهور_طاولات_مناسبة_زهور` / `florist_event_table_arrangements`
- `تكلفة_زهور_مناسبة_زهور` / `florist_event_flowers_cost`
- `عربون_مناسبة_زهور` / `florist_event_deposit`
- `متبقي_مناسبة_زهور` / `florist_event_balance_remaining`
- `رحلات_توصيل_باقات_زهور` / `florist_bouquet_delivery_trips`
- `زمن_توصيل_كلي_زهور_دقيقة` / `florist_total_delivery_minutes`
- `نسبة_طلبات_زهور_في_الموعد` / `florist_on_time_flower_orders_percent`
- `متوسط_قيمة_طلب_زهور` / `florist_average_flower_order_value`
- `إيراد_محل_زهور_يوم` / `florist_daily_flower_shop_revenue`
- `قيمة_هدر_سيقان_زهور` / `florist_stem_waste_value`
- `مخزون_سيقان_أيام_زهور` / `florist_stem_stock_days`
- `نقطة_طلب_سيقان_زهور` / `florist_stem_reorder_point`
- `متوسط_عمر_عرض_زهور_قائمة_زهور` / `florist_average_vase_life_list`
- `وصف_ذبول_زهور_زهور` / `florist_describe_flower_wilt`
- `هل_ذبول_زهور_زهور_مرتفع` / `florist_flower_wilt_high`

## ألعاب لوحية وبطاقات — `stdlib/ألعاب_لوحية_وبطاقات.sahl` (30 عربية + 30 إنجليزية)

النطاق: لاعبون وطاولات وجولات ونقاط ونرد وبطاقات ومكونات وطباعة واختبار لعب. مميزة عن: ألعاب فيديو وشطرنج ورياضة؛ هنا تصميم وإنتاج لعبة لوحية وبطاقات على طاولة.

```sahl
استورد "stdlib/ألعاب_لوحية_وبطاقات.sahl"
اطبع طاولات_لاعبين_لازمة_لوحية(18، 4)    # 5
اطبع نسخ_احتياط_لعبة_لوحية(5، 20)    # 1
اطبع زمن_جولة_كلي_لوحية_دقيقة(5، 30، 5)    # 40
اطبع جولات_كاملة_في_جلسة_لوحية(130، 40)    # 3
اطبع نقاط_لاعب_كلية_لوحية(80، 15، 5)    # 90
اطبع فرق_نقاط_لاعبين_لوحية(90، 75)    # 15
```

**حد صريح:** حسابات تصميم وإنتاج واختبار؛ الاحتمالات لنرد عادل بتدخل أوجهه، ومتعة اللعبة وتوازنها باختبار لعب فعلي.

الدوال العربية كلها وبدائلها الإنجليزية:

- `طاولات_لاعبين_لازمة_لوحية` / `board_player_tables_needed`
- `نسخ_احتياط_لعبة_لوحية` / `board_spare_game_copies`
- `زمن_جولة_كلي_لوحية_دقيقة` / `board_total_round_minutes`
- `جولات_كاملة_في_جلسة_لوحية` / `board_complete_rounds_in_session`
- `نقاط_لاعب_كلية_لوحية` / `board_total_player_points`
- `فرق_نقاط_لاعبين_لوحية` / `board_player_points_difference`
- `نسبة_فوز_لاعب_لوحية` / `board_player_win_percent`
- `انتصارات_متوقعة_لوحية` / `board_expected_wins`
- `نتائج_نرد_كلية_لوحية` / `board_total_dice_outcomes`
- `احتمال_وجه_نرد_لوحية_نسبة` / `board_die_face_probability_percent`
- `احتمال_نتيجة_زوجية_نرد_لوحية_نسبة` / `board_even_die_result_percent`
- `قيمة_متوقعة_رمي_نرد_لوحية` / `board_expected_die_roll`
- `بطاقات_لكل_لاعب_لوحية` / `board_cards_per_player`
- `بطاقات_متبقية_بعد_توزيع_لوحية` / `board_cards_remaining_after_deal`
- `قطع_نسخة_لعبة_كلية_لوحية` / `board_total_game_components`
- `تكلفة_نسخة_إنتاج_لوحية` / `board_production_cost_per_copy`
- `تكلفة_طبعة_لعبة_لوحية` / `board_game_print_run_cost`
- `سعر_بيع_لعبة_لوحية` / `board_game_selling_price`
- `نقطة_تعادل_نسخ_لوحية` / `board_break_even_copies`
- `ربح_طبعة_لعبة_لوحية` / `board_print_run_profit`
- `نسبة_مبيعات_طبعة_لوحية` / `board_print_run_sales_percent`
- `مخزون_نسخ_متبقي_لوحية` / `board_remaining_copy_stock`
- `زمن_اختبار_لعب_لوحية_ساعة` / `board_playtest_hours`
- `مختبرون_لعب_كلية_لوحية` / `board_total_playtesters`
- `نسبة_رضا_مختبرين_لوحية` / `board_playtester_satisfaction_percent`
- `تعقيد_قواعد_تقريبي_لوحية` / `board_approx_rules_complexity`
- `زمن_شرح_قواعد_لكل_لاعب_لوحية_دقيقة` / `board_rules_teaching_minutes_per_player`
- `متوسط_زمن_جولة_قائمة_لوحية` / `board_average_round_time_list`
- `وصف_تعقيد_قواعد_لوحية` / `board_describe_rules_complexity`
- `هل_تعقيد_قواعد_لوحية_مرتفع` / `board_rules_complexity_high`

## جمع طوابع وعملات — `stdlib/جمع_طوابع_وعملات.sahl` (30 عربية + 30 إنجليزية)

النطاق: قيمة مجموعة وندرة وحالة وتوثيق وألبومات وميزانية شراء ومزاد وحفظ وتأمين. مميزة عن: مجوهرات وأحجار ومتاحف ومكتبات؛ هنا هواية جمع قطع صغيرة وقيمتها السوقية التقديرية.

```sahl
استورد "stdlib/جمع_طوابع_وعملات.sahl"
اطبع قيمة_مجموعة_كلية_جمع(500، 200)    # 100000
اطبع نسبة_قطع_موثقة_جمع(450، 500)    # 90
اطبع نسبة_قطع_نادرة_جمع(125، 500)    # 25
اطبع قيمة_قطع_نادرة_نسبة_جمع(60000، 100000)    # 60
اطبع نمو_قيمة_مجموعة_جمع_نسبة(100000، 80000)    # 25
اطبع ربح_غير_محقق_مجموعة_جمع(100000، 80000)    # 20000
```

**حد صريح:** قيم تقديرية على أسعار بتدخلها؛ مش تقييم رسمي ولا نصيحة استثمار، والأصالة والقيمة بخبير وفحص قطعة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `قيمة_مجموعة_كلية_جمع` / `collect_total_collection_value`
- `نسبة_قطع_موثقة_جمع` / `collect_documented_items_percent`
- `نسبة_قطع_نادرة_جمع` / `collect_rare_items_percent`
- `قيمة_قطع_نادرة_نسبة_جمع` / `collect_rare_value_share_percent`
- `نمو_قيمة_مجموعة_جمع_نسبة` / `collect_collection_value_growth_percent`
- `ربح_غير_محقق_مجموعة_جمع` / `collect_unrealized_collection_gain`
- `عائد_سنوي_تقريبي_مجموعة_جمع_نسبة` / `collect_approx_annual_collection_return_percent`
- `تكلفة_حفظ_مجموعة_جمع_سنة` / `collect_annual_collection_storage_cost`
- `قسط_تأمين_مجموعة_تقريبي_جمع` / `collect_approx_collection_insurance_premium`
- `ألبومات_لازمة_مجموعة_جمع` / `collect_albums_needed`
- `صفحات_ألبوم_لازمة_جمع` / `collect_album_pages_needed`
- `نسبة_امتلاء_ألبوم_جمع` / `collect_album_fullness_percent`
- `نسبة_قطع_مكررة_جمع` / `collect_duplicate_items_percent`
- `قيمة_قطع_مكررة_جمع` / `collect_duplicate_items_value`
- `ميزانية_شراء_مجموعة_جمع_شهر` / `collect_monthly_collection_budget`
- `قطع_قابلة_شراء_جمع` / `collect_affordable_items`
- `متبقي_ميزانية_شراء_جمع` / `collect_purchase_budget_remaining`
- `متوسط_سعر_شراء_قطعة_جمع` / `collect_average_item_purchase_price`
- `أعلى_قطعة_نسبة_قيمة_مجموعة_جمع` / `collect_top_item_value_share_percent`
- `تنوع_دول_مجموعة_جمع_نسبة` / `collect_country_diversity_percent`
- `سنوات_تغطية_مجموعة_جمع` / `collect_collection_year_span`
- `قطع_لكل_سنة_تغطية_جمع` / `collect_items_per_covered_year`
- `نسبة_قطع_حالة_ممتازة_جمع` / `collect_excellent_condition_percent`
- `تكلفة_تقييم_قطع_جمع` / `collect_item_appraisal_cost`
- `رسوم_بيع_مزاد_جمع` / `collect_auction_sale_fees`
- `صافي_بيع_قطع_جمع` / `collect_net_item_sale_proceeds`
- `نسبة_بيع_ناجحة_جمع` / `collect_successful_sale_percent`
- `متوسط_قيمة_قطعة_قائمة_جمع` / `collect_average_item_value_list`
- `وصف_نسبة_قطع_نادرة_جمع` / `collect_describe_rare_item_share`
- `هل_نسبة_قطع_نادرة_جمع_مرتفعة` / `collect_rare_item_share_high`

## علم أنساب وعائلات — `stdlib/علم_أنساب_وعائلات.sahl` (30 عربية + 30 إنجليزية)

النطاق: أسلاف وأجيال وتوثيق ووثائق وصور وأرشيف ومقابلات وبحث عائلي. مميزة عن: آثار وتاريخ ومكتبات وأرشيف؛ هنا شجرة عائلة وبحث أسلاف موثق.

```sahl
استورد "stdlib/علم_أنساب_وعائلات.sahl"
اطبع أسلاف_جيل_واحد_أنساب(5)    # 32
اطبع أسلاف_حتى_جيل_أنساب(5)    # 62
اطبع نسبة_أسلاف_موثقين_أنساب(48، 62)    # 77.42
اطبع أسلاف_مفقودون_توثيق_أنساب(62، 48)    # 14
اطبع أجيال_تقريبية_من_سنوات_أنساب(150، 30)    # 5
اطبع سنة_ميلاد_سلف_تقريبية_أنساب(2026، 5، 30)    # 1876
```

**حد صريح:** حسابات بحث وتنظيم؛ مش إثبات نسب رسمي، وبيانات الأحياء خصوصية وموافقة، والنسب بوثائق ومصادر متقاطعة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `أسلاف_جيل_واحد_أنساب` / `genealogy_ancestors_in_generation`
- `أسلاف_حتى_جيل_أنساب` / `genealogy_ancestors_up_to_generation`
- `نسبة_أسلاف_موثقين_أنساب` / `genealogy_documented_ancestors_percent`
- `أسلاف_مفقودون_توثيق_أنساب` / `genealogy_undocumented_ancestors`
- `أجيال_تقريبية_من_سنوات_أنساب` / `genealogy_approx_generations_from_years`
- `سنة_ميلاد_سلف_تقريبية_أنساب` / `genealogy_approx_ancestor_birth_year`
- `عمر_شخص_عند_حدث_أنساب` / `genealogy_age_at_event`
- `فارق_عمر_زوجين_أنساب` / `genealogy_spouses_age_difference`
- `متوسط_أبناء_أسرة_أنساب` / `genealogy_average_children_per_family`
- `نسبة_أسر_موثقة_أنساب` / `genealogy_documented_families_percent`
- `وثائق_لكل_شخص_أنساب` / `genealogy_documents_per_person`
- `أشخاص_لكل_وثيقة_أنساب` / `genealogy_persons_per_document`
- `نسبة_تواريخ_مؤكدة_أنساب` / `genealogy_confirmed_dates_percent`
- `نسبة_أماكن_موثقة_أنساب` / `genealogy_documented_places_percent`
- `متوسط_أشخاص_فرع_عائلة_أنساب` / `genealogy_average_persons_per_family_branch`
- `عمق_شجرة_عائلة_أنساب_جيل` / `genealogy_family_tree_depth_generations`
- `نسبة_أسماء_مكررة_أنساب` / `genealogy_duplicate_names_percent`
- `نسبة_أسماء_فريدة_أنساب` / `genealogy_unique_names_percent`
- `زمن_بحث_شخص_أنساب_ساعة` / `genealogy_research_hours_per_person`
- `تكلفة_بحث_عائلي_كلية_أنساب` / `genealogy_total_family_research_cost`
- `تكلفة_شخص_موثق_أنساب` / `genealogy_cost_per_documented_person`
- `نسبة_صور_عائلية_موثقة_أنساب` / `genealogy_documented_family_photos_percent`
- `نسخ_أرشيف_احتياطية_لازمة_أنساب` / `genealogy_archive_backup_copies_needed`
- `حجم_أرشيف_وثائق_أنساب_ميجا` / `genealogy_document_archive_size_mb`
- `نسبة_أرشيف_مرقمن_أنساب` / `genealogy_digitized_archive_percent`
- `ساعات_مقابلات_عائلية_أنساب` / `genealogy_family_interview_hours`
- `نسبة_روايات_متقاطعة_مؤكدة_أنساب` / `genealogy_cross_confirmed_accounts_percent`
- `متوسط_أبناء_أسرة_قائمة_أنساب` / `genealogy_average_children_per_family_list`
- `وصف_توثيق_شجرة_أنساب` / `genealogy_describe_family_tree_documentation`
- `هل_توثيق_شجرة_أنساب_مرتفع` / `genealogy_family_tree_documentation_high`

## مختبرات وتحاليل — `stdlib/مختبرات_وتحاليل.sahl` (30 عربية + 30 إنجليزية)

النطاق: عينات وفحوص وكواشف ومعايرة ودقة وحد كشف وتخفيف وأجهزة وتراكم وتكلفة. مميزة عن: حسابات طبية وصيدلة وكيمياء؛ هنا تشغيل معمل تحاليل وجودة قياسه.

```sahl
استورد "stdlib/مختبرات_وتحاليل.sahl"
اطبع عينات_مختبر_ساعة_مختبر(480، 8)    # 60
اطبع زمن_نتيجة_متوسط_مختبر_دقيقة(21600، 480)    # 45
اطبع نسبة_عينات_مرفوضة_مختبر(12، 480)    # 2.5
اطبع عينات_صالحة_فحص_مختبر(480، 12)    # 468
اطبع نسبة_إعادة_فحص_مختبر(36، 1440)    # 2.5
اطبع فحوص_كلية_يوم_مختبر(480، 3)    # 1440
```

**حد صريح:** حسابات تشغيل وجودة على قيم بتدخلها؛ مش تفسير نتيجة طبية ولا تشخيص، والنتيجة وتفسيرها لطبيب ومختبر معتمد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `عينات_مختبر_ساعة_مختبر` / `lab_lab_samples_per_hour`
- `زمن_نتيجة_متوسط_مختبر_دقيقة` / `lab_average_result_time_minutes`
- `نسبة_عينات_مرفوضة_مختبر` / `lab_rejected_samples_percent`
- `عينات_صالحة_فحص_مختبر` / `lab_valid_samples_for_testing`
- `نسبة_إعادة_فحص_مختبر` / `lab_retest_percent`
- `فحوص_كلية_يوم_مختبر` / `lab_total_daily_tests`
- `كواشف_لازمة_مختبر_مل` / `lab_reagents_needed_ml`
- `عبوات_كواشف_لازمة_مختبر` / `lab_reagent_packs_needed`
- `تكلفة_فحص_واحد_مختبر` / `lab_cost_per_test`
- `تكلفة_تشغيل_مختبر_يوم` / `lab_daily_lab_operating_cost`
- `إيراد_مختبر_يوم` / `lab_daily_lab_revenue`
- `هامش_تشغيل_مختبر_نسبة` / `lab_lab_operating_margin_percent`
- `انحراف_معايرة_مختبر_نسبة` / `lab_calibration_deviation_percent`
- `دقة_قياس_تقريبية_مختبر_نسبة` / `lab_approx_measurement_accuracy_percent`
- `معامل_اختلاف_قياس_مختبر_نسبة` / `lab_measurement_cv_percent`
- `حد_كشف_تقريبي_مختبر` / `lab_approx_detection_limit`
- `حد_قياس_تقريبي_مختبر` / `lab_approx_quantification_limit`
- `استرجاع_عينة_مختبر_نسبة` / `lab_sample_recovery_percent`
- `تركيز_عينة_بعد_تخفيف_مختبر` / `lab_diluted_sample_concentration`
- `حجم_مذيب_تخفيف_عينة_مختبر_مل` / `lab_sample_diluent_volume_ml`
- `أجهزة_تحليل_لازمة_مختبر` / `lab_analyzers_needed`
- `استغلال_جهاز_تحليل_مختبر_نسبة` / `lab_analyzer_utilization_percent`
- `أيام_صيانة_قادمة_جهاز_مختبر` / `lab_days_until_analyzer_maintenance`
- `نسبة_فحوص_في_الموعد_مختبر` / `lab_on_time_tests_percent`
- `عينات_متراكمة_مختبر` / `lab_backlogged_samples`
- `أيام_تصفية_تراكم_عينات_مختبر` / `lab_backlog_clearance_days`
- `فنيون_مختبر_لازمون` / `lab_lab_technicians_needed`
- `متوسط_زمن_نتيجة_قائمة_مختبر` / `lab_average_result_time_list`
- `وصف_معامل_اختلاف_مختبر` / `lab_describe_coefficient_of_variation`
- `هل_رفض_عينات_مختبر_مرتفع` / `lab_sample_rejection_high`

## أشعة وتصوير طبي — `stdlib/أشعة_وتصوير_طبي.sahl` (30 عربية + 30 إنجليزية)

النطاق: فحوص تصوير وغرف وانتظار وصور وتخزين وتقارير وتوافر جهاز وتكلفة. مميزة عن: حسابات طبية وبصريات وتصوير فوتوغرافي؛ هنا تشغيل قسم تصوير طبي وأرشيف صوره.

```sahl
استورد "stdlib/أشعة_وتصوير_طبي.sahl"
اطبع جرعة_فحوص_كلية_تقريبية_أشعة(0.1، 5)    # 0.5
اطبع نسبة_جرعة_قيمة_مرجعية_أشعة(0.5، 1)    # 50
اطبع فحوص_تصوير_يوم_أشعة(3، 4، 8)    # 96
اطبع زمن_فحوص_تصوير_كلي_أشعة_دقيقة(96، 15)    # 1440
اطبع غرف_تصوير_لازمة_أشعة(96، 8، 4)    # 3
اطبع استغلال_غرفة_تصوير_أشعة_نسبة(96، 120)    # 80
```

**حد صريح:** حسابات تشغيل وأرشيف على قيم بتدخلها؛ مش جرعة آمنة ولا تفسير صورة ولا قرار فحص، وكل ده لأخصائي أشعة وفيزياء طبية وجهات مختصة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `جرعة_فحوص_كلية_تقريبية_أشعة` / `radio_approx_total_exam_dose`
- `نسبة_جرعة_قيمة_مرجعية_أشعة` / `radio_dose_percent_of_reference_value`
- `فحوص_تصوير_يوم_أشعة` / `radio_imaging_exams_per_day`
- `زمن_فحوص_تصوير_كلي_أشعة_دقيقة` / `radio_total_imaging_exam_minutes`
- `غرف_تصوير_لازمة_أشعة` / `radio_imaging_rooms_needed`
- `استغلال_غرفة_تصوير_أشعة_نسبة` / `radio_imaging_room_utilization_percent`
- `انتظار_فحص_متوسط_أشعة_دقيقة` / `radio_average_exam_wait_minutes`
- `نسبة_فحوص_معادة_أشعة` / `radio_repeated_exams_percent`
- `صور_فحص_كلية_أشعة` / `radio_total_exam_images`
- `حجم_صور_فحص_واحد_أشعة_ميجا` / `radio_single_exam_image_size_mb`
- `تخزين_صور_يوم_أشعة_جيجا` / `radio_daily_image_storage_gb`
- `تخزين_صور_سنة_أشعة_تيرا` / `radio_annual_image_storage_tb`
- `نسبة_أرشيف_صور_ممتلئ_أشعة` / `radio_image_archive_full_percent`
- `أيام_أرشيف_صور_متبقية_أشعة` / `radio_image_archive_days_remaining`
- `تقارير_تصوير_يوم_أشعة` / `radio_imaging_reports_per_day`
- `زمن_تقرير_تصوير_متوسط_أشعة_دقيقة` / `radio_average_imaging_report_minutes`
- `نسبة_تقارير_في_الموعد_أشعة` / `radio_on_time_reports_percent`
- `تكلفة_فحص_تصوير_أشعة` / `radio_imaging_exam_cost`
- `إيراد_قسم_تصوير_يوم_أشعة` / `radio_daily_imaging_department_revenue`
- `هامش_قسم_تصوير_أشعة_نسبة` / `radio_imaging_department_margin_percent`
- `صيانة_جهاز_تصوير_سنة_أشعة` / `radio_annual_imaging_device_maintenance`
- `نسبة_توقف_جهاز_تصوير_أشعة` / `radio_imaging_device_downtime_percent`
- `توافر_جهاز_تصوير_أشعة_نسبة` / `radio_imaging_device_availability_percent`
- `فنيو_تصوير_لازمون_أشعة` / `radio_imaging_technicians_needed`
- `تباين_صورة_تقريبي_أشعة` / `radio_approx_image_contrast`
- `نسبة_إشارة_ضوضاء_صورة_أشعة` / `radio_image_signal_noise_ratio`
- `دقة_مكانية_صورة_أشعة_مم` / `radio_image_spatial_resolution_mm`
- `متوسط_زمن_فحص_قائمة_أشعة` / `radio_average_exam_time_list`
- `وصف_انتظار_فحص_أشعة` / `radio_describe_exam_wait`
- `هل_إعادة_فحص_أشعة_مرتفعة` / `radio_exam_repeat_high`

## تمريض ورعاية منزلية — `stdlib/تمريض_ورعاية_منزلية.sahl` (30 عربية + 30 إنجليزية)

النطاق: مرضى وممرضون وورديات وأسرة وجولات ومواعيد وتوازن سوائل ومؤشرات جودة وتكلفة. مميزة عن: حسابات طبية وصحة عامة وإسعافات؛ هنا تنظيم تمريض ورعاية ومتابعة أعداد.

```sahl
استورد "stdlib/تمريض_ورعاية_منزلية.sahl"
اطبع مرضى_لكل_ممرض_تمريض(40، 8)    # 5
اطبع ممرضون_لازمون_وردية_تمريض(40، 5)    # 8
اطبع ساعات_رعاية_تمريض_يوم(40، 4)    # 160
اطبع ورديات_تمريض_لازمة_يوم(160، 12)    # 14
اطبع نسبة_إشغال_أسرة_تمريض(40، 50)    # 80
اطبع أسرة_شاغرة_تمريض(50، 40)    # 10
```

**حد صريح:** حسابات تنظيم ومتابعة على أعداد بتدخلها؛ مش خطة رعاية ولا قرار دواء ولا تقييم حالة، والرعاية بقرار فريق طبي.

الدوال العربية كلها وبدائلها الإنجليزية:

- `مرضى_لكل_ممرض_تمريض` / `nursing_patients_per_nurse`
- `ممرضون_لازمون_وردية_تمريض` / `nursing_nurses_needed_per_shift`
- `ساعات_رعاية_تمريض_يوم` / `nursing_daily_nursing_care_hours`
- `ورديات_تمريض_لازمة_يوم` / `nursing_nursing_shifts_needed_daily`
- `نسبة_إشغال_أسرة_تمريض` / `nursing_bed_occupancy_percent`
- `أسرة_شاغرة_تمريض` / `nursing_vacant_beds`
- `زمن_جولة_مرضى_تمريض_دقيقة` / `nursing_patient_round_minutes`
- `جولات_تمريض_وردية_تمريض` / `nursing_nursing_rounds_per_shift`
- `قياسات_علامات_حيوية_يوم_تمريض` / `nursing_daily_vital_sign_measurements`
- `مواعيد_أدوية_يوم_تمريض` / `nursing_daily_medication_times_count`
- `نسبة_مواعيد_أدوية_في_وقتها_تمريض` / `nursing_on_time_medication_times_percent`
- `توازن_سوائل_يوم_تمريض_مل` / `nursing_daily_fluid_balance_ml`
- `تغير_وزن_مريض_تمريض_نسبة` / `nursing_patient_weight_change_percent`
- `سقوط_لكل_ألف_يوم_مريض_تمريض` / `nursing_falls_per_1000_patient_days`
- `نسبة_قرح_ضغط_مرضى_تمريض` / `nursing_pressure_injury_patient_percent`
- `نسبة_عدوى_مرضى_تمريض` / `nursing_patient_infection_percent`
- `نسبة_رضا_مرضى_تمريض` / `nursing_patient_satisfaction_percent`
- `تكلفة_وردية_تمريض` / `nursing_nursing_shift_cost`
- `تكلفة_تمريض_مريض_يوم` / `nursing_nursing_cost_per_patient_day`
- `نسبة_غياب_فريق_تمريض` / `nursing_nursing_team_absence_percent`
- `ممرضون_احتياط_لازمون_تمريض` / `nursing_reserve_nurses_needed`
- `ساعات_تدريب_فريق_تمريض` / `nursing_nursing_team_training_hours`
- `نسبة_تدريب_تمريض_مكتمل` / `nursing_completed_nursing_training_percent`
- `زمن_تسليم_وردية_تمريض_دقيقة` / `nursing_shift_handover_minutes`
- `نسبة_وثائق_تمريض_مكتملة` / `nursing_completed_nursing_documents_percent`
- `زيارات_رعاية_منزلية_يوم_تمريض` / `nursing_daily_home_care_visits`
- `زمن_زيارات_منزلية_كلية_تمريض_ساعة` / `nursing_total_home_visit_hours`
- `متوسط_مرضى_لكل_ممرض_قائمة_تمريض` / `nursing_average_patients_per_nurse_list`
- `وصف_إشغال_أسرة_تمريض` / `nursing_describe_bed_occupancy`
- `هل_إشغال_أسرة_تمريض_مرتفع` / `nursing_bed_occupancy_high`

## سمعيات ونطق وتخاطب — `stdlib/سمعيات_ونطق.sahl` (30 عربية + 30 إنجليزية)

النطاق: عتبات سمع وكلمات وجلسات تخاطب وتقدم وأهداف وتدريب منزلي وأجهزة مساعدة وتكلفة. مميزة عن: طب أسنان وبصريات وعلاج طبيعي وتعليم؛ هنا قياس سمع وتخاطب ومتابعة جلسات.

```sahl
استورد "stdlib/سمعيات_ونطق.sahl"
اطبع عتبة_سمع_متوسط_تقريبي_سمعيات_ديسيبل(20، 25، 30)    # 25
اطبع فرق_عتبة_أذنين_سمعيات_ديسيبل(25، 40)    # 15
اطبع نسبة_كلمات_صحيحة_سمعيات(40، 50)    # 80
اطبع كلمات_صحيحة_من_نسبة_سمعيات(50، 80)    # 40
اطبع جلسات_تخاطب_شهر_سمعيات(2)    # 9
اطبع زمن_علاج_تخاطب_كلي_سمعيات_ساعة(24، 45)    # 18
```

**حد صريح:** حسابات قياس ومتابعة على قيم أخصائي؛ مش تشخيص سمع أو نطق ولا خطة علاج، والقرار لأخصائي سمعيات وتخاطب وطبيب.

الدوال العربية كلها وبدائلها الإنجليزية:

- `عتبة_سمع_متوسط_تقريبي_سمعيات_ديسيبل` / `speech_approx_average_hearing_threshold_db`
- `فرق_عتبة_أذنين_سمعيات_ديسيبل` / `speech_ear_threshold_difference_db`
- `نسبة_كلمات_صحيحة_سمعيات` / `speech_correct_words_percent`
- `كلمات_صحيحة_من_نسبة_سمعيات` / `speech_correct_words_from_percent`
- `جلسات_تخاطب_شهر_سمعيات` / `speech_monthly_speech_sessions`
- `زمن_علاج_تخاطب_كلي_سمعيات_ساعة` / `speech_total_speech_therapy_hours`
- `تقدم_نطق_نقاط_سمعيات` / `speech_speech_progress_points`
- `تقدم_نطق_نسبي_سمعيات_نسبة` / `speech_relative_speech_progress_percent`
- `نسبة_أهداف_تخاطب_محققة_سمعيات` / `speech_achieved_speech_goals_percent`
- `تدريب_منزلي_أسبوع_سمعيات_دقيقة` / `speech_weekly_home_practice_minutes`
- `نسبة_التزام_تدريب_منزلي_سمعيات` / `speech_home_practice_adherence_percent`
- `حالات_لكل_أخصائي_سمعيات` / `speech_cases_per_specialist`
- `أخصائيو_تخاطب_لازمون_سمعيات` / `speech_speech_specialists_needed`
- `أيام_انتظار_قائمة_سمعيات` / `speech_waiting_list_days`
- `نسبة_حضور_جلسات_سمعيات` / `speech_session_attendance_percent`
- `نسبة_غياب_جلسات_سمعيات` / `speech_session_absence_percent`
- `تكلفة_جلسة_تخاطب_سمعيات` / `speech_speech_session_cost`
- `تكلفة_خطة_تخاطب_سمعيات` / `speech_speech_plan_cost`
- `إيراد_مركز_تخاطب_شهر_سمعيات` / `speech_monthly_speech_center_revenue`
- `أجهزة_سمع_مساعدة_لازمة_سمعيات` / `speech_hearing_aids_needed`
- `بطاريات_أجهزة_سمع_شهر_سمعيات` / `speech_monthly_hearing_aid_batteries`
- `تكلفة_بطاريات_أجهزة_سمع_سمعيات` / `speech_hearing_aid_battery_cost`
- `فحوص_سمع_يوم_سمعيات` / `speech_hearing_tests_per_day`
- `زمن_فحص_سمع_متوسط_سمعيات_دقيقة` / `speech_average_hearing_test_minutes`
- `نسبة_إحالات_سمعيات_مكتملة` / `speech_completed_referrals_percent`
- `نسبة_رضا_أسر_سمعيات` / `speech_family_satisfaction_percent`
- `مفردات_جديدة_أسبوع_سمعيات` / `speech_new_vocabulary_per_week`
- `متوسط_عتبة_سمع_قائمة_سمعيات` / `speech_average_hearing_threshold_list`
- `وصف_نسبة_كلمات_صحيحة_سمعيات` / `speech_describe_correct_word_percent`
- `هل_تقدم_نطق_سمعيات_مرتفع` / `speech_speech_progress_high`

## فنون قتالية — `stdlib/فنون_قتالية.sahl` (30 عربية + 30 إنجليزية)

النطاق: تمرين وجولات وضربات ودقة ونقاط ووزن فئة وحزام وحمل تدريب وأكاديمية وسلامة أعداد. مميزة عن: رياضة عامة وعلاج طبيعي؛ هنا تنظيم تدريب فنون قتالية وقياس أدائه.

```sahl
استورد "stdlib/فنون_قتالية.sahl"
اطبع سعرات_تمرين_قتالية_تقريبية(70، 1.5، 8)    # 840
اطبع زمن_جولات_تدريب_كلي_قتالية_دقيقة(6، 3، 1)    # 24
اطبع نسبة_راحة_تدريب_قتالية(1، 3)    # 25
اطبع ضربات_دقيقة_تدريب_قتالية(540، 18)    # 30
اطبع ضربات_جولة_تدريب_قتالية(30، 3)    # 90
اطبع نسبة_دقة_ضربات_قتالية(405، 540)    # 75
```

**حد صريح:** حسابات تدريب وتنظيم على أعداد بتدخلها؛ مش تعليم تقنيات خطرة ولا بديل مدرب معتمد وقواعد سلامة وإشراف طبي عند الإصابة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `سعرات_تمرين_قتالية_تقريبية` / `martial_approx_training_calories`
- `زمن_جولات_تدريب_كلي_قتالية_دقيقة` / `martial_total_training_round_minutes`
- `نسبة_راحة_تدريب_قتالية` / `martial_training_rest_percent`
- `ضربات_دقيقة_تدريب_قتالية` / `martial_strikes_per_training_minute`
- `ضربات_جولة_تدريب_قتالية` / `martial_strikes_per_training_round`
- `نسبة_دقة_ضربات_قتالية` / `martial_strike_accuracy_percent`
- `نسبة_دفاع_ناجح_قتالية` / `martial_successful_defense_percent`
- `نقاط_مباراة_قتالية` / `martial_match_points`
- `فرق_نقاط_مباراة_قتالية` / `martial_match_points_difference`
- `نسبة_فوز_لاعب_قتالية` / `martial_fighter_win_percent`
- `انتصارات_متوقعة_قتالية` / `martial_expected_wins`
- `فرق_وزن_فئة_قتالية_كجم` / `martial_weight_class_difference_kg`
- `نسبة_تجاوز_حد_وزن_قتالية` / `martial_weight_limit_excess_percent`
- `نسبة_تقدم_حزام_قتالية` / `martial_belt_progress_percent`
- `مهارات_حزام_متبقية_قتالية` / `martial_remaining_belt_skills`
- `حصص_لازمة_إتقان_مهارة_قتالية` / `martial_classes_needed_to_master_skill`
- `نسبة_زمن_إحماء_تمرين_قتالية` / `martial_warmup_time_percent`
- `حمل_تدريب_أسبوع_قتالية_دقيقة` / `martial_weekly_training_load_minutes`
- `نسبة_حضور_حصص_قتالية` / `martial_class_attendance_percent`
- `إصابات_لكل_ألف_ساعة_تدريب_قتالية` / `martial_injuries_per_1000_training_hours`
- `مدربون_لازمون_قتالية` / `martial_coaches_needed`
- `مساحة_بساط_لازمة_قتالية_متر_مربع` / `martial_mat_area_needed_m2`
- `إيراد_أكاديمية_قتالية_شهر` / `martial_monthly_academy_revenue`
- `هامش_أكاديمية_قتالية_نسبة` / `martial_academy_margin_percent`
- `أزواج_قفازات_لازمة_قتالية` / `martial_glove_pairs_needed`
- `نسبة_لاعبين_مجهزين_سلامة_قتالية` / `martial_safety_equipped_players_percent`
- `زمن_استشفاء_تقريبي_قتالية_ساعة` / `martial_approx_recovery_hours`
- `متوسط_دقة_ضربات_قائمة_قتالية` / `martial_average_strike_accuracy_list`
- `وصف_دقة_ضربات_قتالية` / `martial_describe_strike_accuracy`
- `هل_إصابات_تدريب_قتالية_مرتفعة` / `martial_training_injury_rate_high`

## إبحار شراعي — `stdlib/إبحار_شراعي.sahl` (30 عربية + 30 إنجليزية)

النطاق: سرعة عقدة ومسافة وشراع ومؤن ووقود ومرسى وحبل مرساة وخلوص ورياح. مميزة عن: بحرية وعلم محيطات وغوص ومصايد؛ هنا قارب شراعي ورحلته ومؤنه.

```sahl
استورد "stdlib/إبحار_شراعي.sahl"
اطبع سرعة_قارب_إبحار_عقدة(30، 5)    # 6
اطبع مسافة_إبحار_ميل_بحري_إبحار(6، 5)    # 30
اطبع زمن_رحلة_إبحار_ساعة(30، 6)    # 5
اطبع سرعة_إبحار_كم_ساعة_من_عقدة(6)    # 11.11
اطبع سرعة_إبحار_عقدة_من_كم_ساعة(11.112)    # 6
اطبع سرعة_هيكل_تقريبية_إبحار_عقدة(25)    # 6.7
```

**حد صريح:** تقديرات رحلة على أعداد بتدخلها؛ مش ملاحة آمنة ولا نشرة طقس، والإبحار بخريطة وطقس رسمي وخبرة ووسائل سلامة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `سرعة_قارب_إبحار_عقدة` / `sailing_boat_speed_knots`
- `مسافة_إبحار_ميل_بحري_إبحار` / `sailing_sailing_distance_nautical_miles`
- `زمن_رحلة_إبحار_ساعة` / `sailing_sailing_trip_hours`
- `سرعة_إبحار_كم_ساعة_من_عقدة` / `sailing_knots_to_kmh`
- `سرعة_إبحار_عقدة_من_كم_ساعة` / `sailing_kmh_to_knots`
- `سرعة_هيكل_تقريبية_إبحار_عقدة` / `sailing_approx_hull_speed_knots`
- `نسبة_سرعة_هيكل_إبحار` / `sailing_hull_speed_percent`
- `فرق_اتجاه_رياح_إبحار_درجة` / `sailing_wind_direction_difference_degrees`
- `تقدم_نحو_هدف_إبحار_ميل` / `sailing_progress_toward_destination_miles`
- `انحراف_جانبي_مسار_إبحار_ميل` / `sailing_lateral_course_deviation_miles`
- `مساحة_شراع_كلية_إبحار_متر_مربع` / `sailing_total_sail_area_m2`
- `نسبة_شراع_إزاحة_تقريبية_إبحار` / `sailing_approx_sail_displacement_ratio`
- `حمولة_طاقم_إبحار_كجم` / `sailing_crew_payload_kg`
- `مؤن_ماء_رحلة_إبحار_لتر` / `sailing_trip_water_supply_liters`
- `مؤن_طعام_رحلة_إبحار_كجم` / `sailing_trip_food_supply_kg`
- `وقود_محرك_مساعد_إبحار_لتر` / `sailing_auxiliary_engine_fuel_liters`
- `مدى_وقود_محرك_إبحار_ميل` / `sailing_engine_fuel_range_miles`
- `رسوم_مرسى_ليلة_إبحار` / `sailing_marina_fee_per_night`
- `تكلفة_رحلة_إبحار_كلية` / `sailing_total_sailing_trip_cost`
- `تكلفة_رحلة_إبحار_لكل_فرد` / `sailing_sailing_trip_cost_per_person`
- `نسبة_أيام_إبحار_رحلة_إبحار` / `sailing_sailing_days_percent`
- `صيانة_شراع_سنة_إبحار` / `sailing_annual_sail_maintenance_cost`
- `حبال_قارب_لازمة_إبحار_متر` / `sailing_boat_rope_needed_m`
- `طول_حبل_مرساة_لازم_إبحار_متر` / `sailing_anchor_rode_length_needed_m`
- `عمق_ماء_آمن_تقريبي_إبحار_متر` / `sailing_approx_safe_water_depth_m`
- `خلوص_جسر_قارب_إبحار_متر` / `sailing_boat_bridge_clearance_m`
- `سرعة_رياح_ظاهرية_تقريبية_إبحار_عقدة` / `sailing_approx_apparent_wind_knots`
- `متوسط_سرعة_قارب_قائمة_إبحار` / `sailing_average_boat_speed_list`
- `وصف_سرعة_رياح_إبحار_عقدة` / `sailing_describe_wind_speed_knots`
- `هل_سرعة_رياح_إبحار_مرتفعة` / `sailing_wind_speed_high`

## تنوع حيوي ومحميات — `stdlib/تنوع_حيوي_ومحميات.sahl` (30 عربية + 30 إنجليزية)

النطاق: أنواع وتهديد وهيمنة ومحمية وحراس ودوريات واستصلاح وكربون وغازية وزيارات. مميزة عن: بيئة وطاقة وغابات وحدائق حيوان؛ هنا تنوع أنواع وإدارة محمية طبيعية.

```sahl
استورد "stdlib/تنوع_حيوي_ومحميات.sahl"
اطبع كثافة_أنواع_محمية_تنوع_هكتار(300، 100)    # 3
اطبع نسبة_أنواع_مهددة_تنوع(75، 300)    # 25
اطبع عدد_أنواع_مهددة_من_نسبة_تنوع(300، 25)    # 75
اطبع مؤشر_تنوع_سيمبسون_تقريبي_تنوع(0.25)    # 0.75
اطبع هيمنة_نوع_واحد_تنوع_نسبة(200، 1000)    # 20
اطبع غنى_أنواع_نسبي_تنوع_نسبة(300، 400)    # 75
```

**حد صريح:** تقديرات إدارة وحفظ على مسح وأعداد بتدخلها؛ مش مسح بيئي رسمي ولا تقييم تهديد، والقرار ببيانات ميدانية وجهات حماية.

الدوال العربية كلها وبدائلها الإنجليزية:

- `كثافة_أنواع_محمية_تنوع_هكتار` / `biodiv_species_density_per_hectare`
- `نسبة_أنواع_مهددة_تنوع` / `biodiv_threatened_species_percent`
- `عدد_أنواع_مهددة_من_نسبة_تنوع` / `biodiv_threatened_species_count_from_percent`
- `مؤشر_تنوع_سيمبسون_تقريبي_تنوع` / `biodiv_approx_simpson_diversity_index`
- `هيمنة_نوع_واحد_تنوع_نسبة` / `biodiv_single_species_dominance_percent`
- `غنى_أنواع_نسبي_تنوع_نسبة` / `biodiv_relative_species_richness_percent`
- `نسبة_مساحة_محمية_من_منطقة_تنوع` / `biodiv_protected_area_region_percent`
- `هكتار_لكل_حارس_محمية_تنوع` / `biodiv_hectares_per_ranger`
- `حراس_محمية_لازمون_تنوع` / `biodiv_reserve_rangers_needed`
- `دوريات_محمية_شهر_تنوع` / `biodiv_monthly_reserve_patrols`
- `مسافة_دوريات_كلية_تنوع_كم` / `biodiv_total_patrol_distance_km`
- `حوادث_صيد_لكل_ألف_هكتار_تنوع` / `biodiv_poaching_incidents_per_1000_hectares`
- `نسبة_حوادث_محمية_مضبوطة_تنوع` / `biodiv_controlled_reserve_incidents_percent`
- `أشجار_باقية_بعد_زراعة_تنوع` / `biodiv_surviving_planted_trees`
- `أشجار_لازمة_هدف_بقاء_تنوع` / `biodiv_trees_needed_for_survival_target`
- `مساحة_استصلاح_موائل_سنة_تنوع_هكتار` / `biodiv_annual_habitat_restoration_hectares`
- `نسبة_استصلاح_موائل_مكتمل_تنوع` / `biodiv_completed_habitat_restoration_percent`
- `كربون_موائل_تقريبي_تنوع_طن` / `biodiv_approx_habitat_carbon_tonnes`
- `حجم_ماء_موائل_رطبة_تنوع_متر_مكعب` / `biodiv_wetland_water_volume_m3`
- `نسبة_أنواع_غازية_تنوع` / `biodiv_invasive_species_percent`
- `إزالة_أنواع_غازية_تنوع_هكتار_يوم` / `biodiv_invasive_removal_hectares_per_day`
- `تكلفة_حماية_هكتار_محمية_تنوع` / `biodiv_protection_cost_per_hectare`
- `ميزانية_محمية_سنة_تنوع` / `biodiv_annual_reserve_budget`
- `زوار_محمية_لكل_هكتار_تنوع` / `biodiv_reserve_visitors_per_hectare`
- `إيراد_زيارات_محمية_تنوع` / `biodiv_reserve_visit_revenue`
- `نسبة_تمويل_ذاتي_محمية_تنوع` / `biodiv_reserve_self_funding_percent`
- `نسبة_موائل_متصلة_تنوع` / `biodiv_connected_habitats_percent`
- `متوسط_كثافة_أنواع_قائمة_تنوع` / `biodiv_average_species_density_list`
- `وصف_نسبة_أنواع_مهددة_تنوع` / `biodiv_describe_threatened_species_share`
- `هل_نسبة_أنواع_مهددة_تنوع_مرتفعة` / `biodiv_threatened_species_share_high`

## علوم تربة وتصحر — `stdlib/علوم_تربة_وتصحر.sahl` (30 عربية + 30 إنجليزية)

النطاق: رطوبة وملوحة ومادة عضوية وقوام ومسامية وتآكل وتدهور واستصلاح وعينات. مميزة عن: زراعة وجيولوجيا ومياه وصرف وبيئة؛ هنا خواص تربة وتدهور أرض وتصحر.

```sahl
استورد "stdlib/علوم_تربة_وتصحر.sahl"
اطبع رطوبة_تربة_وزنية_تربة_نسبة(120، 100)    # 20
اطبع رطوبة_تربة_حجمية_تربة_نسبة(20، 1.3)    # 26
اطبع ماء_متاح_نبات_تربة_مم(30، 15، 600)    # 90
اطبع ري_لازم_تربة_مم(90، 60)    # 30
اطبع حجم_ري_هكتار_تربة_متر_مكعب(30)    # 300
اطبع ملوحة_تربة_عينة_تربة_نسبة(2، 100)    # 2
```

**حد صريح:** تقديرات على عينات وقياسات بتدخلها؛ مش تحليل تربة معملي ولا توصية سماد أو ري، والقرار بتحليل معتمد ومهندس زراعي.

الدوال العربية كلها وبدائلها الإنجليزية:

- `رطوبة_تربة_وزنية_تربة_نسبة` / `soil_gravimetric_soil_moisture_percent`
- `رطوبة_تربة_حجمية_تربة_نسبة` / `soil_volumetric_soil_moisture_percent`
- `ماء_متاح_نبات_تربة_مم` / `soil_plant_available_water_mm`
- `ري_لازم_تربة_مم` / `soil_irrigation_needed_mm`
- `حجم_ري_هكتار_تربة_متر_مكعب` / `soil_irrigation_volume_per_hectare_m3`
- `ملوحة_تربة_عينة_تربة_نسبة` / `soil_soil_sample_salinity_percent`
- `نسبة_مادة_عضوية_تربة` / `soil_soil_organic_matter_percent`
- `كربون_عضوي_تقريبي_تربة_نسبة` / `soil_approx_soil_organic_carbon_percent`
- `مخزون_كربون_تربة_طن_هكتار` / `soil_soil_carbon_stock_tonnes_hectare`
- `نسبة_رمل_قوام_تربة` / `soil_soil_sand_percent`
- `نسبة_طمي_قوام_تربة` / `soil_soil_silt_percent`
- `نسبة_طين_من_باقي_قوام_تربة` / `soil_soil_clay_percent_from_remainder`
- `كثافة_ظاهرية_تربة_جرام_سم_مكعب` / `soil_soil_bulk_density_g_cm3`
- `مسامية_تربة_تقريبية_نسبة` / `soil_approx_soil_porosity_percent`
- `تشبع_ماء_مسام_تربة_نسبة` / `soil_soil_pore_water_saturation_percent`
- `تآكل_تربة_تقريبي_طن_هكتار_سنة` / `soil_approx_soil_erosion_tonnes_hectare_year`
- `فقد_تربة_كلي_سنة_تربة_طن` / `soil_total_annual_soil_loss_tonnes`
- `عمق_تآكل_تربة_مم_سنة` / `soil_soil_erosion_depth_mm_year`
- `نسبة_أرض_متدهورة_تربة` / `soil_degraded_land_percent`
- `مساحة_أرض_متدهورة_من_نسبة_تربة_هكتار` / `soil_degraded_land_hectares_from_percent`
- `سنوات_استصلاح_أرض_متدهورة_تربة` / `soil_degraded_land_reclamation_years`
- `جبس_لازم_استصلاح_تربة_طن` / `soil_gypsum_needed_for_reclamation_tonnes`
- `سماد_عضوي_لازم_تربة_طن` / `soil_organic_amendment_needed_tonnes`
- `تكلفة_تحليل_عينات_تربة` / `soil_soil_sample_analysis_cost`
- `عينات_تربة_لازمة_تربة` / `soil_soil_samples_needed`
- `نسبة_عينات_تربة_مكتملة_تربة` / `soil_completed_soil_samples_percent`
- `مؤشر_تصحر_تقريبي_تربة` / `soil_approx_desertification_index`
- `متوسط_رطوبة_تربة_قائمة_تربة` / `soil_average_soil_moisture_list`
- `وصف_مؤشر_تصحر_تقريبي_تربة` / `soil_describe_approx_desertification_index`
- `هل_مؤشر_تصحر_تقريبي_تربة_مرتفع` / `soil_approx_desertification_index_high`

## مخابز وحلويات — `stdlib/مخابز_وحلويات.sahl` (30 عربية + 30 إنجليزية)

النطاق: عجين وترطيب وملح وخميرة وقطع وفرن وإنتاج وتكلفة وهدر ومخزون دقيق وطاقة. مميزة عن: مطاحن وحبوب وطبخ وتغذية؛ هنا مخبز إنتاجي وعجينه وفرنه وتكلفته.

```sahl
استورد "stdlib/مخابز_وحلويات.sahl"
اطبع عجين_كلي_مخابز_كجم(50، 65)    # 82.5
اطبع ماء_عجين_مخابز_كجم(50، 65)    # 32.5
اطبع ملح_عجين_مخابز_جرام(50، 2)    # 1000
اطبع خميرة_عجين_مخابز_جرام(50، 1)    # 500
اطبع قطع_عجين_من_كتلة_مخابز(82500، 90)    # 916
اطبع وزن_قطعة_عجين_مخابز_جرام(82500، 916)    # 90.07
```

**حد صريح:** حسابات إنتاج وتكلفة على وصفة وأسعار بتدخلها؛ مش وصفة سلامة غذاء، والحرارة والنظافة والحساسية بمعايير مخبز مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `عجين_كلي_مخابز_كجم` / `bakery_total_dough_kg`
- `ماء_عجين_مخابز_كجم` / `bakery_dough_water_kg`
- `ملح_عجين_مخابز_جرام` / `bakery_dough_salt_grams`
- `خميرة_عجين_مخابز_جرام` / `bakery_dough_yeast_grams`
- `قطع_عجين_من_كتلة_مخابز` / `bakery_dough_pieces_from_mass`
- `وزن_قطعة_عجين_مخابز_جرام` / `bakery_dough_piece_weight_grams`
- `وزن_خبز_بعد_خبز_مخابز_جرام` / `bakery_baked_bread_weight_grams`
- `نسبة_فقد_خبز_مخابز` / `bakery_baking_loss_percent`
- `صواني_خبز_لازمة_مخابز` / `bakery_baking_trays_needed`
- `دفعات_فرن_لازمة_مخابز` / `bakery_oven_batches_needed`
- `زمن_خبز_كلي_مخابز_دقيقة` / `bakery_total_baking_minutes`
- `إنتاج_مخبز_ساعة_مخابز_قطعة` / `bakery_bakery_pieces_per_hour`
- `دقيق_مخبز_يوم_مخابز_كجم` / `bakery_daily_bakery_flour_kg`
- `أكياس_دقيق_لازمة_مخابز` / `bakery_flour_bags_needed`
- `تكلفة_قطعة_مخبز_مخابز` / `bakery_cost_per_bakery_piece`
- `سعر_بيع_قطعة_مخابز` / `bakery_bakery_piece_selling_price`
- `ربح_مخبز_يوم_مخابز` / `bakery_daily_bakery_profit`
- `قطع_تعادل_مخبز_يوم_مخابز` / `bakery_daily_bakery_break_even_pieces`
- `نسبة_هدر_مخبز_مخابز` / `bakery_bakery_waste_percent`
- `قطع_صالحة_بيع_مخابز` / `bakery_sellable_bakery_pieces`
- `طلب_مخبز_متوقع_مخابز_قطعة` / `bakery_expected_bakery_demand_pieces`
- `مخزون_دقيق_أيام_مخابز` / `bakery_flour_stock_days`
- `نقطة_طلب_دقيق_مخابز_كجم` / `bakery_flour_reorder_point_kg`
- `طاقة_فرن_مخابز_كيلوواط_ساعة` / `bakery_oven_energy_kwh`
- `تكلفة_طاقة_فرن_مخابز` / `bakery_oven_energy_cost`
- `عمال_مخبز_لازمون_مخابز` / `bakery_bakery_workers_needed`
- `نسبة_طلبات_مخبز_في_الموعد_مخابز` / `bakery_on_time_bakery_orders_percent`
- `متوسط_وزن_قطعة_قائمة_مخابز` / `bakery_average_piece_weight_list`
- `وصف_هدر_مخبز_مخابز` / `bakery_describe_bakery_waste`
- `هل_هدر_مخبز_مخابز_مرتفع` / `bakery_bakery_waste_high`

## تخمير ومخللات — `stdlib/تخمير_ومخللات.sahl` (30 عربية + 30 إنجليزية)

النطاق: محلول ملحي وخضار وبرطمانات وحموضة وزمن وبادئ وزبادي وفساد دفعات وتكلفة ومخزون. مميزة عن: سلامة غذاء وطبخ وألبان وأجبان؛ هنا تخمير خضار وألبان وحساب دفعاته.

```sahl
استورد "stdlib/تخمير_ومخللات.sahl"
اطبع ملح_محلول_تخمير_جرام(20، 3)    # 600
اطبع تركيز_محلول_ملحي_تخمير_نسبة(600، 20)    # 3
اطبع خضار_لازم_برطمانات_تخمير_كجم(100، 0.7)    # 70
اطبع محلول_لازم_خضار_تخمير_لتر(70، 0.4)    # 28
اطبع برطمانات_لازمة_خضار_تخمير(70، 0.7)    # 100
اطبع نسبة_امتلاء_برطمان_تخمير(0.9، 1)    # 90
```

**حد صريح:** حسابات كميات وتكلفة على وصفة بتدخلها؛ مش وصفة حفظ منزلي آمنة ولا بديل إرشاد سلامة غذاء، والملح والحرارة والنظافة بمعايير معتمدة.

الدوال العربية كلها وبدائلها الإنجليزية:

- `ملح_محلول_تخمير_جرام` / `ferment_brine_salt_grams`
- `تركيز_محلول_ملحي_تخمير_نسبة` / `ferment_brine_concentration_percent`
- `خضار_لازم_برطمانات_تخمير_كجم` / `ferment_vegetables_needed_for_jars_kg`
- `محلول_لازم_خضار_تخمير_لتر` / `ferment_brine_needed_for_vegetables_liters`
- `برطمانات_لازمة_خضار_تخمير` / `ferment_jars_needed_for_vegetables`
- `نسبة_امتلاء_برطمان_تخمير` / `ferment_jar_fullness_percent`
- `تغير_درجة_حموضة_تخمير` / `ferment_ph_change_during_fermentation`
- `زمن_تخمير_هدف_حموضة_تخمير_يوم` / `ferment_fermentation_days_to_acidity_target`
- `حرارة_تخمير_متوسطة_تخمير_درجة` / `ferment_average_fermentation_temperature_c`
- `عامل_سرعة_تخمير_تقريبي_تخمير` / `ferment_approx_fermentation_speed_factor`
- `سكر_مستهلك_تخمير_جرام` / `ferment_sugar_consumed_grams`
- `بادئ_تخمير_لازم_جرام` / `ferment_starter_culture_needed_grams`
- `إنتاج_زبادي_تخمير_كجم` / `ferment_yogurt_production_kg`
- `مصل_منفصل_تخمير_لتر` / `ferment_separated_whey_liters`
- `مخلل_صافي_بعد_تخمير_كجم` / `ferment_net_pickles_after_fermentation_kg`
- `نسبة_فقد_تخمير_تخمير` / `ferment_fermentation_loss_percent`
- `منتج_تخمير_صالح_كجم` / `ferment_usable_fermented_product_kg`
- `نسبة_فساد_دفعات_تخمير` / `ferment_batch_spoilage_percent`
- `دفعات_تخمير_ناجحة_تخمير` / `ferment_successful_fermentation_batches`
- `تكلفة_برطمان_مخلل_تخمير` / `ferment_pickle_jar_cost`
- `سعر_بيع_برطمان_تخمير` / `ferment_pickle_jar_selling_price`
- `ربح_دفعة_برطمانات_تخمير` / `ferment_pickle_batch_profit`
- `برطمانات_تعادل_دفعة_تخمير` / `ferment_pickle_batch_break_even_jars`
- `مخزون_برطمانات_أيام_تخمير` / `ferment_pickle_jar_stock_days`
- `نقطة_طلب_خضار_تخمير_كجم` / `ferment_vegetable_reorder_point_kg`
- `طاقة_تبريد_تخمير_يوم_كيلوواط_ساعة` / `ferment_daily_fermentation_cooling_kwh`
- `رفوف_تخزين_برطمانات_تخمير` / `ferment_pickle_storage_shelves_needed`
- `متوسط_حموضة_دفعات_قائمة_تخمير` / `ferment_average_batch_ph_list`
- `وصف_فساد_دفعات_تخمير` / `ferment_describe_batch_spoilage`
- `هل_فساد_دفعات_تخمير_مرتفع` / `ferment_batch_spoilage_high`

## بلاستيك ومطاط — `stdlib/بلاستيك_ومطاط.sahl` (30 عربية + 30 إنجليزية)

النطاق: قطع وحقن وهالك وإعادة طحن ودورة إنتاج وماكينات وسمك وانكماش وخلطة مطاط وتكلفة. مميزة عن: تعبئة وتغليف وجودة وتصنيع وإعادة تدوير؛ هنا تشكيل بلاستيك ومطاط وإنتاجه.

```sahl
استورد "stdlib/بلاستيك_ومطاط.sahl"
اطبع كتلة_قطعة_بلاستيك_جرام(20، 0.95)    # 19
اطبع حجم_قطعة_بلاستيك_سم_مكعب(19، 0.95)    # 20
اطبع قطع_من_خامة_بلاستيك(100، 19)    # 5263
اطبع هالك_خامة_بلاستيك_كجم(100، 5000، 19)    # 5
اطبع نسبة_هالك_خامة_بلاستيك(5، 100)    # 5
اطبع إعادة_طحن_قابلة_استخدام_بلاستيك_كجم(5، 80)    # 4
```

**حد صريح:** تقديرات إنتاج وكميات على خامة وأبعاد بتدخلها؛ مش مواصفة منتج ولا سلامة مادة، والتصنيع بمواصفات وفحص جودة مختص.

الدوال العربية كلها وبدائلها الإنجليزية:

- `كتلة_قطعة_بلاستيك_جرام` / `plastic_plastic_part_mass_grams`
- `حجم_قطعة_بلاستيك_سم_مكعب` / `plastic_plastic_part_volume_cm3`
- `قطع_من_خامة_بلاستيك` / `plastic_parts_from_plastic_material`
- `هالك_خامة_بلاستيك_كجم` / `plastic_plastic_material_scrap_kg`
- `نسبة_هالك_خامة_بلاستيك` / `plastic_plastic_material_scrap_percent`
- `إعادة_طحن_قابلة_استخدام_بلاستيك_كجم` / `plastic_usable_regrind_kg`
- `خامة_جديدة_لازمة_بلاستيك_كجم` / `plastic_virgin_material_needed_kg`
- `نسبة_خامة_معادة_بلاستيك` / `plastic_recycled_material_percent`
- `قطع_حقن_ساعة_بلاستيك` / `plastic_injection_parts_per_hour`
- `إنتاج_وردية_بلاستيك_قطعة` / `plastic_shift_production_pieces`
- `ماكينات_حقن_لازمة_بلاستيك` / `plastic_injection_machines_needed`
- `استغلال_ماكينة_حقن_بلاستيك_نسبة` / `plastic_injection_machine_utilization_percent`
- `طاقة_قطعة_بلاستيك_كيلوواط_ساعة` / `plastic_energy_per_plastic_part_kwh`
- `تكلفة_خامة_قطعة_بلاستيك` / `plastic_material_cost_per_part`
- `تكلفة_قطعة_بلاستيك_كلية` / `plastic_total_plastic_part_cost`
- `سعر_بيع_قطعة_بلاستيك` / `plastic_plastic_part_selling_price`
- `ربح_طلبية_قطع_بلاستيك` / `plastic_plastic_order_profit`
- `قطع_تعادل_طلبية_بلاستيك` / `plastic_plastic_order_break_even_pieces`
- `سمك_جدار_متوسط_بلاستيك_مم` / `plastic_average_wall_thickness_mm`
- `انحراف_سمك_جدار_بلاستيك_نسبة` / `plastic_wall_thickness_deviation_percent`
- `انكماش_قطعة_بلاستيك_نسبة` / `plastic_plastic_part_shrinkage_percent`
- `بعد_قالب_مصحح_بلاستيك_مم` / `plastic_corrected_mold_dimension_mm`
- `قوة_شد_مقطع_بلاستيك_نيوتن` / `plastic_tensile_force_of_section_newtons`
- `استطالة_عينة_بلاستيك_نسبة` / `plastic_sample_elongation_percent`
- `فرق_صلابة_عينتين_بلاستيك` / `plastic_hardness_difference_between_samples`
- `مكون_خلطة_مطاط_بلاستيك_كجم` / `plastic_rubber_compound_component_kg`
- `مادة_مالئة_خلطة_مطاط_بلاستيك_كجم` / `plastic_rubber_filler_kg`
- `متوسط_سمك_جدار_قائمة_بلاستيك` / `plastic_average_wall_thickness_list`
- `وصف_هالك_إنتاج_بلاستيك` / `plastic_describe_production_scrap`
- `هل_هالك_إنتاج_بلاستيك_مرتفع` / `plastic_production_scrap_high`

## ورق وكرتون — `stdlib/ورق_وكرتون.sahl` (30 عربية + 30 إنجليزية)

النطاق: جرامية ووزن ورقة ولفات وقص وصناديق كرتون وبالتة ولب وماء وطاقة وتكلفة. مميزة عن: طباعة ونشر وتعبئة وتغليف وإعادة تدوير؛ هنا صناعة ورق وكرتون وتحويله.

```sahl
استورد "stdlib/ورق_وكرتون.sahl"
اطبع وزن_ورقة_ورق_جرام(80، 0.06237)    # 4.99
اطبع وزن_رزمة_ورق_كجم(500، 4.99)    # 2.5
اطبع مساحة_ورقة_ورق_متر_مربع(29.7، 21)    # 0.06
اطبع جرامية_ورق_من_وزن_ورقة_ورق(4.99، 0.06237)    # 80.01
اطبع سمك_ورق_تقريبي_ورق_ميكرون(80، 0.8)    # 100
اطبع أوراق_من_لفة_ورق_ورق(5000، 0.297)    # 16835
```

**حد صريح:** تقديرات إنتاج وكميات على أبعاد وجرامية بتدخلها؛ مش مواصفة قوة صندوق ولا سلامة غذائية، والاختبار بمعمل ومواصفة منتج.

الدوال العربية كلها وبدائلها الإنجليزية:

- `وزن_ورقة_ورق_جرام` / `paper_paper_sheet_weight_grams`
- `وزن_رزمة_ورق_كجم` / `paper_paper_ream_weight_kg`
- `مساحة_ورقة_ورق_متر_مربع` / `paper_paper_sheet_area_m2`
- `جرامية_ورق_من_وزن_ورقة_ورق` / `paper_paper_grammage_from_sheet_weight`
- `سمك_ورق_تقريبي_ورق_ميكرون` / `paper_approx_paper_thickness_microns`
- `أوراق_من_لفة_ورق_ورق` / `paper_sheets_from_paper_roll`
- `لفات_ورق_لازمة_ورق` / `paper_paper_rolls_needed`
- `هدر_قص_لفة_ورق_نسبة` / `paper_paper_roll_trim_waste_percent`
- `مساحة_ورق_قابلة_استخدام_ورق_متر_مربع` / `paper_usable_paper_area_m2`
- `مساحة_كرتون_صندوق_ورق_متر_مربع` / `paper_cardboard_box_area_m2`
- `صناديق_من_ألواح_كرتون_ورق` / `paper_boxes_from_cardboard_sheets`
- `ألواح_كرتون_لازمة_صناديق_ورق` / `paper_cardboard_sheets_needed_for_boxes`
- `وزن_صندوق_كرتون_ورق_كجم` / `paper_cardboard_box_weight_kg`
- `حجم_صندوق_كرتون_ورق_لتر` / `paper_cardboard_box_volume_liters`
- `صناديق_بالتة_كلية_ورق` / `paper_total_pallet_boxes`
- `ارتفاع_بالتة_صناديق_ورق_سم` / `paper_pallet_box_stack_height_cm`
- `وزن_بالتة_صناديق_ورق_كجم` / `paper_pallet_boxes_weight_kg`
- `تكلفة_ورق_طلبية_ورق` / `paper_paper_order_cost`
- `تكلفة_صندوق_كرتون_واحد_ورق` / `paper_single_cardboard_box_cost`
- `سعر_بيع_صندوق_كرتون_ورق` / `paper_cardboard_box_selling_price`
- `ربح_طلبية_صناديق_ورق` / `paper_cardboard_order_profit`
- `صناديق_تعادل_طلبية_ورق` / `paper_cardboard_order_break_even_boxes`
- `رطوبة_ورق_عينة_ورق_نسبة` / `paper_paper_sample_moisture_percent`
- `نسبة_ألياف_معادة_ورق_ورق` / `paper_recycled_fiber_percent`
- `لب_ورق_لازم_ورق_طن` / `paper_paper_pulp_needed_tonnes`
- `ماء_عملية_ورق_كلية_ورق_لتر` / `paper_total_paper_process_water_liters`
- `طاقة_تجفيف_ورق_كلية_ورق_كيلوواط_ساعة` / `paper_total_paper_drying_energy_kwh`
- `متوسط_جرامية_ورق_قائمة_ورق` / `paper_average_paper_grammage_list`
- `وصف_هدر_قص_ورق_ورق` / `paper_describe_paper_trim_waste`
- `هل_هدر_قص_ورق_ورق_مرتفع` / `paper_paper_trim_waste_high`

## سلامة مهنية وصحة بيئة عمل — `stdlib/سلامة_مهنية_وصحة_بيئة_عمل.sahl` (30 عربية + 30 إنجليزية)

النطاق: معدلات إصابات وملاحظات وتدريب ومعدات وقاية وفحوص وضوضاء وتهوية وإضاءة وتفتيش. مميزة عن: إطفاء وإنقاذ وإسعافات وجودة وتصنيع؛ هنا سلامة مكان عمل وقياس مؤشراتها.

```sahl
استورد "stdlib/سلامة_مهنية_وصحة_بيئة_عمل.sahl"
اطبع معدل_إصابات_لكل_مائة_عامل_سلامة_مهنية(4، 200)    # 2
اطبع معدل_تكرار_إصابات_سلامة_مهنية(4، 400000)    # 10
اطبع معدل_شدة_إصابات_سلامة_مهنية(40، 400000)    # 100
اطبع أيام_ضائعة_لكل_حادث_سلامة_مهنية(40، 4)    # 10
اطبع نسبة_حوادث_وشيكة_مبلغة_سلامة_مهنية(45، 50)    # 90
اطبع ملاحظات_سلامة_شهر_سلامة_مهنية(30)    # 129.9
```

**حد صريح:** مؤشرات تنظيمية على أعداد وقياسات بتدخلها؛ مش تقييم مخاطر رسمي ولا حد تعرض آمن، والسلامة بمهندس سلامة وقوانين وقياس معتمد.

الدوال العربية كلها وبدائلها الإنجليزية:

- `معدل_إصابات_لكل_مائة_عامل_سلامة_مهنية` / `hse_injuries_per_100_workers`
- `معدل_تكرار_إصابات_سلامة_مهنية` / `hse_injury_frequency_rate`
- `معدل_شدة_إصابات_سلامة_مهنية` / `hse_injury_severity_rate`
- `أيام_ضائعة_لكل_حادث_سلامة_مهنية` / `hse_lost_days_per_incident`
- `نسبة_حوادث_وشيكة_مبلغة_سلامة_مهنية` / `hse_reported_near_miss_percent`
- `ملاحظات_سلامة_شهر_سلامة_مهنية` / `hse_monthly_safety_observations`
- `نسبة_إغلاق_ملاحظات_سلامة_مهنية` / `hse_safety_observation_closure_percent`
- `ملاحظات_سلامة_مفتوحة_سلامة_مهنية` / `hse_open_safety_observations`
- `زمن_إغلاق_ملاحظة_متوسط_سلامة_مهنية_يوم` / `hse_average_observation_closure_days`
- `ساعات_تدريب_سلامة_لكل_عامل_سلامة_مهنية` / `hse_safety_training_hours_per_worker`
- `نسبة_تدريب_سلامة_مكتمل_سلامة_مهنية` / `hse_completed_safety_training_percent`
- `عمال_غير_مدربين_سلامة_مهنية` / `hse_untrained_workers`
- `معدات_وقاية_شخصية_لازمة_سلامة_مهنية` / `hse_personal_protective_equipment_needed`
- `تكلفة_معدات_وقاية_سلامة_مهنية` / `hse_protective_equipment_cost`
- `نسبة_استخدام_وقاية_ملاحظة_سلامة_مهنية` / `hse_observed_protective_equipment_use_percent`
- `فحوص_معدات_سلامة_شهر_سلامة_مهنية` / `hse_monthly_equipment_safety_checks`
- `نسبة_فحوص_معدات_ناجحة_سلامة_مهنية` / `hse_passed_equipment_checks_percent`
- `معدات_خارج_خدمة_سلامة_مهنية` / `hse_out_of_service_equipment`
- `نسبة_ضوضاء_قيمة_مرجعية_سلامة_مهنية` / `hse_noise_percent_of_reference_value`
- `مؤشر_حرارة_عمل_تقريبي_سلامة_مهنية` / `hse_approx_workplace_heat_index`
- `هواء_نقي_لازم_سلامة_مهنية_متر_مكعب_ساعة` / `hse_fresh_air_needed_m3_hour`
- `تبديلات_هواء_مكان_عمل_سلامة_مهنية_ساعة` / `hse_workplace_air_changes_per_hour`
- `إضاءة_مكان_عمل_سلامة_مهنية_لوكس` / `hse_workplace_illuminance_lux`
- `نسبة_إضاءة_مكان_عمل_هدف_سلامة_مهنية` / `hse_workplace_lighting_target_percent`
- `نسبة_مخزون_مواد_خطرة_سعة_سلامة_مهنية` / `hse_hazardous_material_stock_capacity_percent`
- `تفتيش_سلامة_سنوي_لازم_سلامة_مهنية` / `hse_annual_safety_inspections_needed`
- `تكلفة_برنامج_سلامة_مهنية_سلامة_مهنية` / `hse_safety_program_cost`
- `متوسط_زمن_إغلاق_ملاحظات_قائمة_سلامة_مهنية` / `hse_average_observation_closure_list`
- `وصف_معدل_تكرار_إصابات_سلامة_مهنية` / `hse_describe_injury_frequency_rate`
- `هل_معدل_تكرار_إصابات_سلامة_مهنية_مرتفع` / `hse_injury_frequency_rate_high`
