# اختبار الطفرات — عوامل المفسر ومولد الكود (wave6)

عينة طفرات عامل واحد في كل مرة (استبدال عامل بغيره) على
`sahl_lang/interpreter.py` و`sahl_lang/codegen.py`، في نسخة
معزولة مؤقتة، وبيتشتغل عليها اختبار النواة الحقيقي
`tests/test_core_v10.py` (من غير javac — الأدوات مش في النسخة
المعزولة). الطفرة «مقتولة» لو النواة فشلت أو علّقت، و«ناجية»
لو عدّت كلها. خط الأساس من غير طفرة ناجح قبل القياس.
إعادة التوليد:
`SAHL_MUTATION_REPORT=docs/mutation.md python3 tests/test_quality_v10.py`

**النتيجة: 52/52 مقتولة (100.0%)** — مفسر: 34/34، مولد كود: 18/18.

| الملف | الطفرة | النتيجة |
|---|---|---|
| interpreter.py | جمع رقمي + → - | مقتولة |
| interpreter.py | طرح رقمي - → + | مقتولة |
| interpreter.py | ضرب رقمي * → + | مقتولة |
| interpreter.py | أصغر < → > | مقتولة |
| interpreter.py | أكبر > → < | مقتولة |
| interpreter.py | أصغر أو يساوي <= → < | مقتولة |
| interpreter.py | أكبر أو يساوي >= → > | مقتولة |
| interpreter.py | مساواة == → != | مقتولة |
| interpreter.py | عدم مساواة != → == | مقتولة |
| interpreter.py | باقي % → // | مقتولة |
| interpreter.py | قسمة صحيحة // → % | مقتولة |
| interpreter.py | قسمة / → // | مقتولة |
| interpreter.py | قوة ** → * | مقتولة |
| interpreter.py | تجميع نصوص يعكس الترتيب | مقتولة |
| interpreter.py | و يعكس الشرط | مقتولة |
| interpreter.py | او يعكس الشرط | مقتولة |
| interpreter.py | في/مش في يتبدلوا | مقتولة |
| interpreter.py | مش تتشال | مقتولة |
| interpreter.py | شرطي ? : يبدل الفرعين | مقتولة |
| interpreter.py | إلفيس ?: يعكس الفراغ | مقتولة |
| interpreter.py | كبير → صغير | مقتولة |
| interpreter.py | صغير → كبير | مقتولة |
| interpreter.py | قص بلا تشذيب | مقتولة |
| interpreter.py | صفي يعكس الشرط | مقتولة |
| interpreter.py | مرتبة بمفتاح تعكس الاتجاه | مقتولة |
| interpreter.py | معكوسة بلا عكس | مقتولة |
| interpreter.py | مجموع يطرح | مقتولة |
| interpreter.py | اول/اخر يتبدلوا | مقتولة |
| interpreter.py | وصل بلا فاصل | مقتولة |
| interpreter.py | فيه يعكس | مقتولة |
| interpreter.py | حول بلا تحويل | مقتولة |
| interpreter.py | فريدة بلا إزالة تكرار | مقتولة |
| interpreter.py | متوسط يضرب بدل يقسم | مقتولة |
| interpreter.py | عدد يعد صفر | مقتولة |
| codegen.py | Java: + → sub | مقتولة |
| codegen.py | Java: - → add | مقتولة |
| codegen.py | Java: * → add | مقتولة |
| codegen.py | Java: ** → mul | مقتولة |
| codegen.py | Java: / → idiv | مقتولة |
| codegen.py | Java: // → div | مقتولة |
| codegen.py | Java: % → div | مقتولة |
| codegen.py | Java: == ينفي | مقتولة |
| codegen.py | Java: != بلا نفي | مقتولة |
| codegen.py | Java: < → > | مقتولة |
| codegen.py | Java: > → < | مقتولة |
| codegen.py | Java: <= → < | مقتولة |
| codegen.py | Java: >= → > | مقتولة |
| codegen.py | Java: و → || | مقتولة |
| codegen.py | Java: او → && | مقتولة |
| codegen.py | Java: في ينفي | مقتولة |
| codegen.py | Java: مش في بلا نفي | مقتولة |
| codegen.py | Java: سالب أحادي → truthy | مقتولة |

## قراءة صريحة

- دي عينة عوامل مختارة، مش طفرات كل سطر في المشروع؛
  المعدل بيقيس قوة اختبار النواة على العوامل دي بس.
- طفرات مولد الكود بتتقتل بفحص نص Java المولد في النواة
  (كل عامل ونداؤه)، مش بتشغيل Java — التشغيل الفعلي
  متغطي في اختبارات التكافؤ والمحاكي.
- أي طفرة ناجية فوق معناها ثغرة تغطية حقيقية في النواة
  تستاهل حالة اختبار، مش رقم يتخبى.
