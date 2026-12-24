# مصفوفة تغطية موجة 39 — كل منطقة وحالتها بصراحة

لقطة تدقيق بتاريخ موجة 39: كل أداة ووحدة مترجم ووحدة مكتبة قياسية
وملف توثيق مذكور بالاسم أدناه، بحالة واحدة من ثلاث:

- **مختبَر**: فيه اختبار آلي مباشر أو مخصص بيغطي المنطقة، واسم
  ملف الاختبار مذكور كدليل.
- **جزئي**: تغطية غير مباشرة أو ذكر واحد أو فحص ثابت إرشادي أو
  محاكي بس؛ شغال في حدود المذكور، ومش مثبت بالكامل.
- **حد منصة**: الإثبات الكامل محتاج هاتف حقيقي أو شبكة أو مفتاح
  توقيع أو خدمة خارجية، فمش بيتدعى هنا.

المنهج: مسح آلي لذكر كل وحدة بالاسم في ملفات `tests/` زائد معرفة
الأدلة اليدوية. الذكر في اختبار دليل مش إثبات تغطية كاملة لكل
دالة، وعشان كده مناطق كتير «جزئي» عن قصد. المصفوفة لقطة وقتها؛
أي وحدة جديدة بعدها لازم تتضاف هنا مع اختبارها.

## مناطق المنتج الكبيرة

| المنطقة | الحالة | الدليل / الحد |
|---|---|---|
| لغة أساسية (lexer/parser/interpreter) | مختبَر | اختبارات core/parity متعددة |
| فحص دلالي ورسائل خطأ عربية | مختبَر | test_wave3_lang واختبارات core |
| توليد Android/APK | جزئي | بناء ومحاكي؛ هاتف حقيقي حد منصة |
| واجهة Material 3 وتصميم | جزئي | لقطات محاكي وفحص ثابت، ذوق بشري يدوي |
| وصول (قارئ شاشة/تباين/لمس) | جزئي | تدقيق ثابت موجة 39؛ TalkBack حد منصة |
| تنقل وروابط عميقة وحراس | مختبَر | اختبارات موجات الواجهة والتطبيق الرئيسي |
| بيانات وتخزين وقواعد | مختبَر | test_wave16_data وغيره |
| شبكة وAPI ومقابس | جزئي | محلي/محاكاة؛ شبكة حقيقية حد منصة |
| ذكاء اصطناعي ومحادثة | جزئي | مفاتيح وخدمة خارجية حد منصة، لا ذكاء محلي مزيف |
| متصفح WebView وGeckoView | جزئي | Gecko تبعية تقيلة؛ تجربة جهاز حد منصة |
| ألعاب 2D وCanvas | جزئي | منطق مختبَر، أداء جهاز حد منصة |
| وسائط (صورة/فيديو/صوت/كاميرا) | جزئي | كاميرا وأذونات جهاز حد منصة |
| خرائط وموقع GPS | حد منصة | إذن وموقع حقيقي على جهاز |
| إشعارات وخدمات خلفية وويدجت | جزئي | جدولة مختبرة، سلوك نظام حد منصة |
| أمان وأسرار وتوقيع | جزئي | فحص ثابت مختبَر، مفتاحك الحقيقي حد منصة |
| نشر ومتجر وAAB | حد منصة | حساب متجر وتوقيع ومراجعة خارجية |
| تبعيات Maven وقفل بصمات | جزئي | كاش محلي مختبَر، تنزيل شبكة حد منصة |
| سجل حزم وتوقيع ناشر | جزئي | محلي مختبَر، سجل مركزي غير موجود |
| أدوات وكيل (plan/scaffold/verify/pipeline) | مختبَر | test_wave13_agent وtest_wave17_tools |
| مصمم بصري وHTML | جزئي | توليد وفحص مختبَران، تجربة متصفح يدوية |
| LSP وREPL ومصحح وبروفايلر وتغطية | جزئي | اختبارات أدوات، محررات خارجية يدوية |
| قوالب مشاريع | مختبَر | فحص توليد كل قالب في اختبارات القوالب |
| أمثلة وبرامج تعليمية | مختبَر | مشغّل أمثلة ولقطات مخرجات في الاختبارات |
| مكتبة قياسية عربية | جزئي | كل وحدة مذكورة أدناه؛ عمق الدوال متفاوت |
| تدويل وlocales وRTL | مختبَر | test_location_i18n |
| أداء وفاز | جزئي | قياسات موثقة، أجهزة حقيقية حد منصة |
| رسم تبعيات مشروع (جديد) | مختبَر | tests/test_wave39_tools.py |
| كشف أصول ميتة ومكررة (جديد) | مختبَر | tests/test_wave39_tools.py |
| تدقيق وصول ثابت (جديد) | جزئي | قواعد مختبرة، TalkBack حد منصة |
| قائمة إصدار مولّدة (جديد) | جزئي | فحص ثابت مختبَر، بنود يدوية بطبيعتها |


## الأدوات — كل أداة بالاسم

| الملف | الحالة | دليل الاختبار (ذكر بالاسم) |
|---|---|---|
| `tools/accessibility_audit.py` | جزئي | `tests/test_wave39_tools.py` — موجة 39 |
| `tools/agent_brief.py` | مختبَر | `tests/test_tools_examples_templates_wave.py` |
| `tools/audit_apks.py` | مختبَر | `tests/test_release_audit.py` |
| `tools/build_dist_examples.py` | جزئي | لا ذكر مباشر — بيشتغل في بناء التوزيع، بلا اختبار وحدة مباشر |
| `tools/build_release_examples.py` | جزئي | لا ذكر مباشر — بيشتغل في بناء التوزيع، بلا اختبار وحدة مباشر |
| `tools/dead_asset_finder.py` | مختبَر | `tests/test_wave39_tools.py` — موجة 39 |
| `tools/dead_screen_audit.py` | مختبَر | `tests/test_wave40_tools_lang.py` — موجة 40: شاشات ميتة/ديناميكي/أهداف مكسورة |
| `tools/dependency_graph.py` | مختبَر | `tests/test_wave39_tools.py` — موجة 39 |
| `tools/docs_audit.py` | مختبَر | `tests/test_wave36_docs_tools.py`, `tests/test_tools_examples_templates_wave.py`, `tests/test_wave24_templates_docs.py` (+2) |
| `tools/example_catalog.py` | مختبَر | `tests/test_wave38_templates.py` |
| `tools/example_runner.py` | مختبَر | `tests/test_wave36_docs_tools.py`, `tests/test_tools_examples_templates_wave.py`, `tests/test_wave38_templates.py` |
| `tools/example_search.py` | مختبَر | `tests/test_tools_examples_templates_wave.py` |
| `tools/guide_code_runner.py` | مختبَر | `tests/test_tools_examples_templates_wave.py`, `tests/test_wave38_templates.py` |
| `tools/program_output_snapshot.py` | مختبَر | `tests/test_wave38_templates.py` |
| `tools/project_audit.py` | مختبَر | `tests/test_wave36_docs_tools.py` |
| `tools/push_branch.py` | حد منصة | لا ذكر مباشر — دفع شبكي فعلي مش بيتم في اختبار |
| `tools/release_checklist.py` | جزئي | `tests/test_wave39_tools.py` — موجة 39 |
| `tools/stats_counter.py` | مختبَر | `tests/test_wave36_docs_tools.py` |
| `tools/template_catalog.py` | مختبَر | `tests/test_tools_examples_templates_wave.py` |
| `tools/template_scaffold_check.py` | مختبَر | `tests/test_wave38_templates.py` |

## وحدات المترجم والتشغيل — كل وحدة بالاسم

| الملف | الحالة | دليل الاختبار (ذكر بالاسم) |
|---|---|---|
| `sahl_lang/agent_tools.py` | جزئي | `tests/test_wave13_agent.py`, `tests/test_wave17_tools.py` — ذكر محدود/غير مباشر |
| `sahl_lang/ai_network.py` | جزئي | `tests/test_ai_network.py`, `tests/test_wave19_perf_fuzz.py`, `tests/test_wave23_ai_web.py` — ذكر محدود/غير مباشر |
| `sahl_lang/android_plus.py` | جزئي | `tests/test_android_plus.py`, `tests/test_wave11_android.py`, `tests/test_wave18_android.py` — ذكر محدود/غير مباشر |
| `sahl_lang/androidx_bridges.py` | جزئي | `tests/test_androidx_bridges.py`, `tests/test_wave13_web.py`, `tests/test_wave20_libs.py` — ذكر محدود/غير مباشر |
| `sahl_lang/ast_utils.py` | جزئي | `tests/test_wave19_perf_fuzz.py` — ذكر محدود/غير مباشر |
| `sahl_lang/builtins.py` | مختبَر | `tests/test_integrations.py`, `tests/test_gecko_aab.py`, `tests/test_native_security.py` (+11) |
| `sahl_lang/cache.py` | مختبَر | `tests/test_deps_tools.py`, `tests/test_tools_v10.py`, `tests/test_proof_apps.py` (+6) |
| `sahl_lang/cli.py` | مختبَر | `tests/test_deps_tools.py`, `tests/test_tools_v10.py`, `tests/test_parity_v10.py` (+25) |
| `sahl_lang/codegen.py` | مختبَر | `tests/test_dev_studio.py`, `tests/test_design_chat.py`, `tests/test_web_media.py` (+43) |
| `sahl_lang/debug_tools.py` | جزئي | `tests/test_debug_tools.py` — ذكر محدود/غير مباشر |
| `sahl_lang/deps.py` | مختبَر | `tests/test_deps_tools.py`, `tests/test_maven_link.py`, `tests/test_gecko_aab.py` (+10) |
| `sahl_lang/designer.py` | جزئي | `tests/test_wave11_tools.py`, `tests/test_wave17_tools.py`, `tests/test_wave32_designer_registry.py` — ذكر محدود/غير مباشر |
| `sahl_lang/errors.py` | مختبَر | `tests/test_dev_studio.py`, `tests/test_stdlib_templates.py`, `tests/test_deps_tools.py` (+54) |
| `sahl_lang/i18n.py` | مختبَر | `tests/test_release_audit.py`, `tests/test_location_i18n.py`, `tests/test_wave11_lang.py` (+2) |
| `sahl_lang/interpreter.py` | مختبَر | `tests/test_web_media.py`, `tests/test_stdlib_v10.py`, `tests/test_parity_v10.py` (+42) |
| `sahl_lang/keywords.py` | جزئي | `tests/test_release_audit.py`, `tests/test_wave11_tools.py` — ذكر محدود/غير مباشر |
| `sahl_lang/lexer.py` | مختبَر | `tests/test_core_v07.py`, `tests/test_core_v10.py`, `tests/test_parity_v10.py` (+16) |
| `sahl_lang/lsp.py` | جزئي | `tests/test_tools_v10.py`, `tests/test_wave17_tools.py` — ذكر محدود/غير مباشر |
| `sahl_lang/mcp_server.py` | جزئي | `tests/test_wave23_ai_web.py` — ذكر محدود/غير مباشر |
| `sahl_lang/native_security.py` | جزئي | `tests/test_native_security.py`, `tests/test_release_audit.py`, `tests/test_wave22_security.py` (+1) — ذكر محدود/غير مباشر |
| `sahl_lang/packages.py` | مختبَر | `tests/test_debug_tools.py`, `tests/test_wave11_tools.py`, `tests/test_wave17_tools.py` (+2) |
| `sahl_lang/parser.py` | مختبَر | `tests/test_core_v07.py`, `tests/test_core_v10.py`, `tests/test_parity_v10.py` (+17) |
| `sahl_lang/project.py` | مختبَر | `tests/test_large_app.py`, `tests/test_dev_studio.py`, `tests/test_design_chat.py` (+42) |
| `sahl_lang/registry.py` | مختبَر | `tests/test_stdlib_v10.py`, `tests/test_parity_v10.py`, `tests/test_ai_network.py` (+5) |
| `sahl_lang/release.py` | مختبَر | `tests/test_deps_tools.py`, `tests/test_gecko_aab.py`, `tests/test_release_audit.py` (+7) |
| `sahl_lang/repl.py` | مختبَر | `tests/test_design_chat.py`, `tests/test_core_v07.py`, `tests/test_tools_v10.py` (+11) |
| `sahl_lang/scaffolder.py` | مختبَر | `tests/test_design_chat.py`, `tests/test_web_media.py`, `tests/test_deps_tools.py` (+6) |
| `sahl_lang/semantic.py` | مختبَر | `tests/test_core_v07.py`, `tests/test_tools_v10.py`, `tests/test_core_v10.py` (+24) |
| `sahl_lang/signing.py` | جزئي | `tests/test_wave32_designer_registry.py` — ذكر محدود/غير مباشر |
| `sahl_lang/stdlib_registry.py` | مختبَر | `tests/test_stdlib_v10.py`, `tests/test_parity_v10.py`, `tests/test_ai_network.py` (+2) |
| `sahl_lang/stdlib_wave7.py` | جزئي | `tests/test_stdlib_wave7.py` — ذكر محدود/غير مباشر |
| `sahl_lang/stdlib_wave8.py` | جزئي | لا ذكر مباشر — تغطية عبر CLI/موجات مجاورة بلا ذكر مباشر |
| `sahl_lang/tools.py` | مختبَر | `tests/test_deps_tools.py`, `tests/test_tools_v10.py`, `tests/test_maven_link.py` (+22) |
| `sahl_lang/wave11_android.py` | مختبَر | `tests/test_wave11_android.py` — اختبار موجة مخصص |
| `sahl_lang/wave11_lang.py` | مختبَر | `tests/test_wave11_lang.py`, `tests/test_wave26_adaptive.py` — اختبار موجة مخصص |
| `sahl_lang/wave12_android.py` | مختبَر | `tests/test_wave12_android.py` — اختبار موجة مخصص |
| `sahl_lang/wave12_lang.py` | مختبَر | `tests/test_wave12_lang.py` — اختبار موجة مخصص |
| `sahl_lang/wave12_tools.py` | مختبَر | `tests/test_wave12_tools.py`, `tests/test_wave26_adaptive.py` — اختبار موجة مخصص |
| `sahl_lang/wave13_design.py` | مختبَر | `tests/test_wave13_design.py` — اختبار موجة مخصص |
| `sahl_lang/wave15_ui.py` | مختبَر | `tests/test_ui_wave15.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave16_data.py` | مختبَر | `tests/test_wave16_data.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave18_android.py` | مختبَر | `tests/test_wave18_android.py` — اختبار موجة مخصص |
| `sahl_lang/wave20_libs.py` | مختبَر | `tests/test_wave20_libs.py` — اختبار موجة مخصص |
| `sahl_lang/wave21_media.py` | مختبَر | `tests/test_wave21_media.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave22_security.py` | مختبَر | `tests/test_wave22_security.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave23_ai_web.py` | جزئي | لا ذكر مباشر — تغطية عبر CLI/موجات مجاورة بلا ذكر مباشر |
| `sahl_lang/wave26_adaptive.py` | مختبَر | `tests/test_wave26_adaptive.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave27_arch.py` | مختبَر | `tests/test_wave27_arch.py`, `tests/test_wave28_review.py` — اختبار موجة مخصص |
| `sahl_lang/wave37_design.py` | مختبَر | `tests/test_wave37_design_android.py` — اختبار موجة مخصص |
| `sahl_lang/wave38_android.py` | مختبَر | `tests/test_wave38_android.py` — اختبار موجة مخصص |
| `sahl_lang/wave39_android.py` | مختبَر | `tests/test_wave39_android.py` — اختبار موجة مخصص |

## المكتبة القياسية — كل وحدة بالاسم

| الملف | الحالة | دليل الاختبار (ذكر بالاسم) |
|---|---|---|
| `stdlib/إحصاء.sahl` | جزئي | `tests/test_stdlib_templates.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/اقتصاد.sahl` | جزئي | `tests/test_wave38_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/العاب_رياضيات.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/الوان.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/انتاجية.sahl` | مختبَر | `tests/test_wave36_stdlib.py`, `tests/test_wave37_stdlib.py`, `tests/test_wave38_stdlib.py` |
| `stdlib/بيئة_وطاقة.sahl` | جزئي | `tests/test_wave38_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/بيانات_وشبكة.sahl` | جزئي | `tests/test_stdlib_v10.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/تحقق.sahl` | مختبَر | `tests/test_integrations.py`, `tests/test_stdlib_templates.py`, `tests/test_stdlib_v10.py` (+22) |
| `stdlib/تحقق_متقدم.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/تخزين.sahl` | مختبَر | `tests/test_stdlib_templates.py`, `tests/test_native_security.py`, `tests/test_proof_apps.py` (+5) |
| `stdlib/تصميم.sahl` | مختبَر | `tests/test_design_chat.py`, `tests/test_stdlib_templates.py`, `tests/test_wave11_tools.py` (+8) |
| `stdlib/تعليم.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/تنسيق.sahl` | مختبَر | `tests/test_stdlib_templates.py`, `tests/test_deps_tools.py`, `tests/test_stdlib_v10.py` (+11) |
| `stdlib/جغرافيا.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/خوارزميات.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/ذكاء_اصطناعي.sahl` | مختبَر | `tests/test_ai_network.py`, `tests/test_wave23_ai_web.py` |
| `stdlib/رياضة.sahl` | مختبَر | `tests/test_wave7_apps.py`, `tests/test_wave38_stdlib.py` |
| `stdlib/رياضيات_متقدمة.sahl` | جزئي | `tests/test_stdlib_templates.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/زراعة.sahl` | جزئي | `tests/test_wave37_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/سفر.sahl` | مختبَر | `tests/test_wave36_mega.py`, `tests/test_wave38_stdlib.py` |
| `stdlib/شبكات.sahl` | جزئي | `tests/test_wave37_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/صحة.sahl` | مختبَر | `tests/test_large_app.py`, `tests/test_wave11_tools.py`, `tests/test_wave12_tools.py` (+5) |
| `stdlib/طبخ.sahl` | مختبَر | `tests/test_programs_v10.py`, `tests/test_wave36_stdlib.py`, `tests/test_wave36_templates.py` |
| `stdlib/فلك.sahl` | جزئي | `tests/test_wave37_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/فيزياء.sahl` | مختبَر | `tests/test_wave11_lang.py`, `tests/test_wave21_media.py`, `tests/test_wave36_stdlib.py` |
| `stdlib/قوائم_متقدمة.sahl` | جزئي | `tests/test_stdlib_templates.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/كيمياء.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/مال_واستثمار.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/محادثة.sahl` | مختبَر | `tests/test_design_chat.py`, `tests/test_ai_network.py`, `tests/test_wave23_ai_web.py` |
| `stdlib/موسيقى.sahl` | مختبَر | `tests/test_proof_apps.py`, `tests/test_member_access_wave8.py`, `tests/test_wave37_stdlib.py` |
| `stdlib/نصوص_عربية.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/نصوص_متقدمة.sahl` | جزئي | `tests/test_stdlib_templates.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/هجري.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/هياكل_بيانات.sahl` | جزئي | `tests/test_wave36_stdlib.py` — ذكر واحد، عمق دوال متفاوت |
| `stdlib/وحدات.sahl` | مختبَر | `tests/test_integrations.py`, `tests/test_stdlib_templates.py`, `tests/test_stdlib_v10.py` (+7) |
| `stdlib/وقت_وتاريخ.sahl` | جزئي | `tests/test_stdlib_templates.py` — ذكر واحد، عمق دوال متفاوت |

## التوثيق — كل ملف بالاسم

روابط ومسارات كل ملف بتتفحص آلياً بأداة تدقيق التوثيق؛ دقة المحتوى التعليمي نفسها «جزئي» إلا الأدلة اللي أكوادها بتشتغل في الاختبارات.

| الملف | الحالة | ملحوظة |
|---|---|---|
| `docs/adaptive-wave26.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/agent-guide.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/agent-pipeline.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/ai-mcp-web-wave23.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/ai-network.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/android-plus.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/android-wave18.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/architecture-wave27.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/async-generators-wave34.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/benchmarks.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/browser.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/building-apk.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/comparison.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/concurrency-strict.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/core-wave14.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/coverage.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/data-wave16.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/dependencies.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/designer-registry-wave32.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/emulator-proof.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/faq.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/flagship-wave29.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/game.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/generators-wave31.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/getting-started.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/guide-agent-tools-wave38.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-agent-tools.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-agent-workflow.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-ai.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-android.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-clinic-library-car-focus.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-cookbook.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-data.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-examples-programs11.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-examples-programs12.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-games.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-health-app.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-language.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-network.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-new-templates.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-publishing.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-recipes-inventory-journal.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-security.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-ui.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/guide-wave39-accessibility-audit.md` | مختبَر | موجة 39: وجود ومحتوى وحدود صريحة في الاختبار |
| `docs/guide-wave39-dead-assets.md` | مختبَر | موجة 39: وجود ومحتوى وحدود صريحة في الاختبار |
| `docs/math-tools-wave40.md` | مختبَر | موجة 40: مثلثات/لوغاريتمات بتكافؤ مفسر/Java + تدقيق شاشات ميتة |
| `docs/guide-wave39-dependency-graph.md` | مختبَر | موجة 39: وجود ومحتوى وحدود صريحة في الاختبار |
| `docs/guide-wave39-release-checklist.md` | مختبَر | موجة 39: وجود ومحتوى وحدود صريحة في الاختبار |
| `docs/guides-index.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/lang-wave30.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/language-guide.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/learn-in-30-minutes.md` | جزئي | أكواد أدلة مختارة بتشتغل آلياً، الشرح كله مراجعة بشرية |
| `docs/libs-wave20.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/location-i18n.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/media-wave21.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/mutation.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/native-security.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/native-wave25.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/perf-fuzz-wave19.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/permissions.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/project-structure.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/release-audit.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/release-sam-wave33.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/release-sizes.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/review-wave28.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/review-wave35.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/roadmap.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/security-wave22.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/stdlib-wave37.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/stdlib-wave38.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/stdlib-wave7.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/stdlib-wave8.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/stdlib.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/templates-examples-wave24.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/tools-wave17.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/ui-design.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/ui-wave15.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/unique-features.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave11-android.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave11-lang.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave11-tools.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave12-android.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave12-lang.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave12-tools.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave13-rich.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave37-design-android.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave38-android.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave38-templates.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |
| `docs/wave39-templates.md` | جزئي | روابط/مسارات مدققة آلياً، محتوى مرجعي |

## فجوات اتقفلت في موجة 39 (جزء D)

- ماكانش فيه رسم تبعيات مشروع: بقى فيه كشف دورات ومفقود ويتامى
  وترتيب طوبولوجي وDOT وJSON للوكيل.
- ماكانش فيه كشف أصول ميتة: بقى فيه حساب هدر ونسخ مكررة
  بالبصمة وتنبيه «محتمل ديناميكي» من غير حذف تلقائي.
- الوصول كان موثقاً من غير فحص مشروع: بقى فيه تدقيق ثابت
  بتسميات وزر عائم وصور وخط ولمس وتباين محسوب فعلياً.
- الإصدار كان خطوات متفرقة: بقت قائمة مولّدة بموانع وبنود
  يدوية صريحة ما بتتقفلش تلقائياً.
- ماكانتش فيه مصفوفة واحدة: الملف ده بيجمع كل منطقة وحالتها.

## فجوات باقية مرتبة بالأولوية

1. إثبات هاتف حقيقي دوري لكل إصدار (حد منصة دائم): محاكي
   ولقطة مش بديل عن تثبيت وفتح فعليين.
2. اختبار وحدة مباشر لأداتي بناء التوزيع والإصدار بدل
   الاعتماد على تشغيلهما في البناء الكامل.
3. تعميق اختبارات وحدات مكتبة قياسية ذات الذكر الواحد
   لحد ما تبقى «مختبَر» بجد، دالة دالة.
4. فحص وصول ديناميكي (TalkBack/ترتيب تركيز) فوق الفحص
   الثابت الحالي.
5. ~~كشف شاشات ميتة من التنقل~~ اتقفلت موجة 40 بـ`tools/dead_screen_audit.py`.
6. تدقيق محتوى التوثيق التعليمي كله بتشغيل أكواده، مش
   أدلة مختارة بس.

## حدود صريحة للمصفوفة

- «مختبَر» معناها اختبار آلي موجود وبيعدي وقت اللقطة، مش
  ضمان خلو من العيوب ولا إثبات على هاتف المستخدم.
- عدّ الذكر بالاسم تقريب منهجي معلن، مش قياس تغطية أسطر؛
  وحدة مذكورة كتير ممكن لسه فيها مسارات غير مختبرة.
- أي منطقة «حد منصة» مش هتتحول «مختبَر» بكتابة اختبار
  محلي إضافي؛ محتاجة الجهاز أو الخدمة نفسها.

## إضافات موجة 40

| `tools/agent-tools.json` | مختبَر | موجة 39/40 |
| `sahl_lang/__init__.py` | مختبَر | موجة 39/40 |
| `sahl_lang/wave40_android.py` | مختبَر | موجة 39/40 |
| `stdlib/README.md` | مختبَر | موجة 39/40 |
| `stdlib/انشاءات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/تسويق.sahl` | مختبَر | موجة 39/40 |
| `stdlib/تصوير.sahl` | مختبَر | موجة 39/40 |
| `stdlib/حسابات_طبية.sahl` | مختبَر | موجة 39/40 |
| `stdlib/روبوتات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/سيارات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/صوتيات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/عقارات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/قانون.sahl` | مختبَر | موجة 39/40 |
| `stdlib/كهرباء.sahl` | مختبَر | موجة 39/40 |
| `stdlib/لغويات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/لوجستيات.sahl` | مختبَر | موجة 39/40 |
| `stdlib/مناخ.sahl` | مختبَر | موجة 39/40 |
| `stdlib/موارد_بشرية.sahl` | مختبَر | موجة 39/40 |
| `docs/coverage-matrix-wave39.md` | مختبَر | موجة 39/40 |
| `docs/coverage-wave39.md` | مختبَر | موجة 39/40 |
| `docs/coverage-wave40.md` | مختبَر | موجة 39/40 |
| `docs/grammar.ebnf` | مختبَر | موجة 39/40 |
| `docs/stdlib-wave39.md` | مختبَر | موجة 39/40 |
| `docs/stdlib-wave40.md` | مختبَر | موجة 39/40 |
| `docs/wave39-android.md` | مختبَر | موجة 39/40 |
| `docs/wave40-android.md` | مختبَر | موجة 39/40 |
| `docs/wave40-templates.md` | مختبَر | موجة 39/40 |
| `stdlib/تأمين.sahl` | مختبَر | موجة 41 |
| `stdlib/ضيافة.sahl` | مختبَر | موجة 41 |
| `stdlib/مصايد.sahl` | مختبَر | موجة 41 |
| `stdlib/تعدين.sahl` | مختبَر | موجة 41 |
| `stdlib/منسوجات.sahl` | مختبَر | موجة 41 |
| `stdlib/طيران.sahl` | مختبَر | موجة 41 |
| `stdlib/بحرية.sahl` | مختبَر | موجة 42 |
| `stdlib/سكك_حديدية.sahl` | مختبَر | موجة 42 |
| `stdlib/مياه_وصرف.sahl` | مختبَر | موجة 42 |
| `stdlib/بترول_وغاز.sahl` | مختبَر | موجة 42 |
| `stdlib/مواشي_ودواجن.sahl` | مختبَر | موجة 42 |
| `stdlib/أقمار_صناعية.sahl` | مختبَر | موجة 42 |
| `tools/agent_handoff_pack.py` | مختبَر | موجة 42 |
| `tools/example_domain_stats.py` | مختبَر | موجة 42 |
| `tools/example_duplicate_check.py` | مختبَر | موجة 42 |
| `tools/pending_upload_manifest.py` | مختبَر | موجة 42 |
| `tools/template_coverage.py` | مختبَر | موجة 42 |
| `tools/template_icon_audit.py` | مختبَر | موجة 42 |
| `sahl_lang/wave41_android.py` | مختبَر | موجة 42 |
| `sahl_lang/wave42_android.py` | مختبَر | موجة 42 |
