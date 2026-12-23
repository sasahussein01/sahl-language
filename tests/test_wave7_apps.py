#!/usr/bin/env python3
# اختبارات سهل موجة 7 — 10 برامج جديدة (examples/programs2) بمخرجاتها
# المتوقعة بالظبط + تطبيقين (notes-pro بحث/وسوم/تخزين آمن، weather-app
# Open-Meteo حقيقي من غير مفتاح + GPS + رسوم) فحص وdoctor ودخان وAPK
# + انحدارات أخطاء اتصلحت (قسم/طول/فهرسة بين المفسر وAPK).
# شغلها: python3 tests/test_wave7_apps.py
# ملحوظة: مفيش شبكة في الاختبارات — رد Open-Meteo محاكى بشكل الرد الحقيقي
# في دخان الطقس، والجلب الحي اتتحقق يدوياً وقت البناء.
import io
import os
import subprocess
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  \u2713 {name}")
    except Exception as e:
        failed += 1
        print(f"  \u2717 {name}: {e}")


def eq(got, want):
    assert got == want, f"expected {want!r} got {got!r}"


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue().strip()


def run_cli(*args):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "sahlc.py"), *args],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, f"{args}: {r.stdout} {r.stderr}"
    return r.stdout.strip()


# ============ 1) برامج programs2 العشرة بمخرجاتها المتوقعة ============
EXPECTED = {'chess_moves.sahl': 'حصان على e4: c3، c5، d2، d6، f2، f6، g3، g5\nعدد حركاته: 8\nحصان على a1: b3، c2\nملك على e4: 8 حركات\nرخ على e4 (رقعة فاضية): 14 حركة\nرخ على e4 مع عائقين e7 وb4: b4، c4، d4، e1، e2، e3، e5، e6، e7، f4، g4، h4\nعدد حركاته: 12\nفيل على e4: 13 حركة\nوزير على e4: 27 حركة\nعسكري e2 وعدو على d3: d3، e3، e4\nعسكري e4 من غير أعداء: e5', 'expense_chart.sahl': 'مصروفات الشهر حسب الفئة (الإجمالي 1170 جنيه):\nدروس: ██████████████████████████████ 600 جنيه (51٪)\nأكل: ████████████████████ 400 جنيه (34٪)\nمواصلات: ██████ 120 جنيه (10٪)\nأخرى: ██ 50 جنيه (4٪)\nأكبر فئة: دروس بـ 600 جنيه\nعدد المصروفات: 8، متوسط المصروف: 146 جنيه\nمن ميزانية 1500 فاضل 330 جنيه', 'flash_cards.sahl': 'يوم 0: 4 بطاقة مستحقة\n  صح: عاصمة اليابان؟ -> طوكيو (صندوق 2، مراجعة جاية يوم 2)\n  صح: جذر 144؟ -> 12 (صندوق 2، مراجعة جاية يوم 2)\n  غلط: رمز الذهب الكيميائي؟ -> Au (صندوق 1، مراجعة جاية يوم 1)\n  صح: أكبر محيط؟ -> الهادي (صندوق 2، مراجعة جاية يوم 2)\nيوم 1: 1 بطاقة مستحقة\n  غلط: رمز الذهب الكيميائي؟ -> Au (صندوق 1، مراجعة جاية يوم 2)\nيوم 2: 4 بطاقة مستحقة\n  صح: عاصمة اليابان؟ -> طوكيو (صندوق 3، مراجعة جاية يوم 6)\n  صح: جذر 144؟ -> 12 (صندوق 3، مراجعة جاية يوم 6)\n  صح: رمز الذهب الكيميائي؟ -> Au (صندوق 2، مراجعة جاية يوم 4)\n  غلط: أكبر محيط؟ -> الهادي (صندوق 1، مراجعة جاية يوم 3)\nيوم 3: 1 بطاقة مستحقة\n  صح: أكبر محيط؟ -> الهادي (صندوق 2، مراجعة جاية يوم 5)\nيوم 4: 1 بطاقة مستحقة\n  صح: رمز الذهب الكيميائي؟ -> Au (صندوق 3، مراجعة جاية يوم 8)\nإجمالي المراجعات: 11، صح منها: 8 (72٪)\nعاصمة اليابان؟ -> طوكيو (صندوق 3، مراجعة جاية يوم 6)\nجذر 144؟ -> 12 (صندوق 3، مراجعة جاية يوم 6)\nرمز الذهب الكيميائي؟ -> Au (صندوق 3، مراجعة جاية يوم 8)\nأكبر محيط؟ -> الهادي (صندوق 2، مراجعة جاية يوم 5)', 'habit_tracker.sahl': 'مذاكرة: ██░████░██████ 12/14 (85٪)\n  سلسلة حالية: 6 أيام، أطول سلسلة: 6 أيام\nرياضة: █░█░█░█░█░█░█░ 7/14 (50٪)\n  سلسلة حالية: 0 أيام، أطول سلسلة: 1 أيام\nقراءة: ░░██░████░████ 10/14 (71٪)\n  سلسلة حالية: 4 أيام، أطول سلسلة: 4 أيام\nأفضل عادة: مذاكرة بنسبة 85٪\nعادة منقطعة النهارده سلسلتها: 0', 'json_formatter.sahl': 'منسق بمفاتيح مرتبة:\n{\n  "الاسم": "مصطفى",\n  "العمر": 19,\n  "عنوان": {\n    "رمز": 11511,\n    "مدينة": "القاهرة"\n  },\n  "ملاحظات": null,\n  "مهارات": [\n    "سهل",\n    "بايثون"\n  ],\n  "نشط": true\n}\nعدد العقد: 11\nالمدينة من مسار: القاهرة\nمهارة تانية: بايثون\nمفتاح مش موجود: مش مسجل\nرايح جاي ثابت: صح\nهل ده جيسون صالح؟ صح\nجيسون فاسد اترفض: سطر 32: نص جيسون غلط: Expecting value: line 1 column 9 (char 8)', 'markdown_parser.sahl': '<h1>لغة سهل</h1>\n<p>لغة <strong>عربية</strong> بتكتب بيها <em>تطبيقات</em> حقيقية.</p>\n<h2>المميزات</h2>\n<ul>\n<li>واجهة <code>Material 3</code> هادية</li>\n<li>أيقونات رسمية</li>\n<li>شوف <a href="https://example.com/docs">التوثيق</a></li>\n</ul>\n<h3>ملحوظة</h3>\n<p>علامات زي &lt;b&gt; و &amp; بتتهرب مش بتتنفذ.</p>', 'pomodoro.sahl': 'البداية: تركيز، فاضل 25 دقيقة\nدقيقة 25: خلصت الجلسة 1 — راحة 5 دقائق\nدقيقة 30: الراحة خلصت — جلسة تركيز جديدة 25 دقيقة\nإيقاف مؤقت عند الدقيقة 31 (تركيز، فاضل 25 دقيقة)\nاستئناف عند الدقيقة 41\nدقيقة 65: خلصت الجلسة 2 — راحة 5 دقائق\nدقيقة 70: الراحة خلصت — جلسة تركيز جديدة 25 دقيقة\nدقيقة 95: خلصت الجلسة 3 — راحة 5 دقائق\nدقيقة 100: الراحة خلصت — جلسة تركيز جديدة 25 دقيقة\nدقيقة 125: خلصت الجلسة 4 — راحة طويلة 15 دقيقة\nالحالة الأخيرة: راحة طويلة، فاضل 10 دقيقة\nجلسات منتهية: 4\nدقائق تركيز كلية: 100', 'regex_tester.sahl': 'بريد: mostafa@example.com — صالح\nبريد: مش-بريد@ — مش صالح\nبريد: a@b.c — مش صالح\nموبايل: 01012345678 — صالح\nموبايل: 01312345678 — مش صالح\nموبايل: 0101234567 — مش صالح\nالأرقام في الجملة: 250، 75، 1200\nالتاريخ: 15/01/2027\nاليوم 15، الشهر 01، السنة 2027\nبحث من غير نتيجة بيرجع فاضي\nبعد الإخفاء: كلمني على 01********* أو 01********* بعد الدرس\nقلب الاسم: Hussein Mostafa\nتقسيم: أكل / مواصلات / دروس / أخرى\nنمط فاسد اترفض: سطر 55: نمط تعبيري غلط «([0-9]+»: missing ), unterminated subpattern at position 0', 'sudoku_solver.sahl': 'اللغز:\n5 3 . | . 7 . | . . .\n6 . . | 1 9 5 | . . .\n. 9 8 | . . . | . 6 .\n------+-------+------\n8 . . | . 6 . | . . 3\n4 . . | 8 . 3 | . . 1\n7 . . | . 2 . | . . 6\n------+-------+------\n. 6 . | . . . | 2 8 .\n. . . | 4 1 9 | . . 5\n. . . | . 8 . | . 7 9\nالحل:\n5 3 4 | 6 7 8 | 9 1 2\n6 7 2 | 1 9 5 | 3 4 8\n1 9 8 | 3 4 2 | 5 6 7\n------+-------+------\n8 5 9 | 7 6 1 | 4 2 3\n4 2 6 | 8 5 3 | 7 9 1\n7 1 3 | 9 2 4 | 8 5 6\n------+-------+------\n9 6 1 | 5 3 7 | 2 8 4\n2 8 7 | 4 1 9 | 6 3 5\n3 4 5 | 2 8 6 | 1 7 9\nالحل سليم: كل صف وعمود مجموعه 45\nاللغز المستحيل اترفض صح', 'unit_test_framework.sahl': 'تشغيل مجموعة حساب:\n  ناجح: ضعف 21 يساوي 42\n  ناجح: قسمة 10 على 4\n  ناجح: قسمة على صفر ترمي\n  ناجح: قائمة مرتبة\nمجموعة «حساب»: 4/4 ناجح\nتشغيل مجموعة تجريبية (فيها فشل مقصود):\n  ناجح: واحد زائد واحد\n  فاشل: فشل مقصود — كنت مستني 5 بس جالي 4\n  ناجح: تأكد صح\nمجموعة «تجريبية»: 2/3 ناجح\nالإطار عدّ النجاح والفشل صح'}


programs_dir = os.path.join(ROOT, "examples", "programs2")
on_disk = sorted(f for f in os.listdir(programs_dir) if f.endswith(".sahl"))


def _programs_list():
    eq(on_disk, sorted(EXPECTED))
    eq(len(on_disk), 10)
check("10 برامج في examples/programs2", _programs_list)

for fname in sorted(EXPECTED):
    def _one(fname=fname):
        with open(os.path.join(programs_dir, fname), encoding="utf-8") as fh:
            eq(run(fh.read()), EXPECTED[fname])
    check(f"برنامج {fname}", _one)


# ============ 2) تطبيقا notes-pro وweather-app ============
NOTES_SMOKE = 'شغل،مهم،أفكار\nالعدد: 3\nكل الوسوم: أفكار،شخصي،شغل،مهم\nبحث فيديو: 1 — فكرة فيديو\nوسم شغل: 1 — اجتماع الشغل\nالمثبتة الأول: فكرة فيديو\nاتحذفت ملاحظة: قائمة شراء\nمفيش ملاحظة بالعنوان ده\nالعدد بعد الحذف: 2\nناجح: الرمز التجريبي\nناجح: رفض رمز غلط\nناجح: تغيير الرمز\nالتطبيق مقفل — افتحه بالرمز أو البصمة عشان تشوف ملاحظاتك.\n[مثبتة] فكرة فيديو  #أفكار\n    شرح لغة سهل للمبتدئين'
WEATHER_SMOKE = 'صح\nصافي، مطر، عاصفة رعدية\nالقاهرة: 11.1°C — غائم (ليل)\nمحسوسة 9.2°C، رطوبة 56٪، رياح 1.8 كم/س\nآخر تحديث: 2026-12-23T04:00 (Africa/Cairo)\n04:00  11.1°C  مطر 10٪\n05:00  12.5°C  مطر 0٪\n06:00  14°C  مطر 20٪\nحرارة الساعات: 11.1،12.5،14\nمطر الساعات: 10،0،20\n2026-12-23: غائم، عظمى 20.5°C، صغرى 9°C\n2026-12-24: صافي، عظمى 21°C، صغرى 10°C\nبالفهرنهايت: 212°F\nرد ناقص بيرجع فاضي'


def _notes_smoke():
    eq(run_cli("run", "examples/notes-pro/tests/smoke.sahl"), NOTES_SMOKE)
check("notes-pro: دخان بحث/وسوم/تثبيت/حذف/رمز/قفل", _notes_smoke)


def _weather_smoke():
    eq(run_cli("run", "examples/weather-app/tests/smoke.sahl"), WEATHER_SMOKE)
check("weather-app: دخان تحليل رد Open-Meteo (من غير شبكة)", _weather_smoke)


def _doctor_check(app):
    out = run_cli("doctor", f"examples/{app}")
    assert "سليم" in out, out
    out = run_cli("check", f"examples/{app}")
    assert "سليم" in out, out
check("notes-pro: doctor + check", lambda: _doctor_check("notes-pro"))
check("weather-app: doctor + check", lambda: _doctor_check("weather-app"))


def _apk(app, apk_name, package, permissions, dex_needles):
    apk = os.path.join(ROOT, "dist", apk_name)
    assert os.path.isfile(apk), f"APK مش موجود: {apk} (ابنيه بـ sahlc all)"
    size = os.path.getsize(apk)
    assert 50_000 < size < 1_000_000, f"حجم APK غريب: {size}"
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        assert "classes.dex" in names and "AndroidManifest.xml" in names, names
        dex = z.read("classes.dex")
    for needle in dex_needles:
        assert needle.encode("utf-8") in dex, f"{needle!r} مش في dex"
    aapt2 = os.path.join(ROOT, ".toolchain", "android-sdk", "build-tools",
                         "34.0.0", "aapt2")
    if os.path.isfile(aapt2):
        r = subprocess.run([aapt2, "dump", "permissions", apk],
                           capture_output=True, text=True)
        assert f"package: {package}" in r.stdout, r.stdout
        for perm in permissions:
            assert perm in r.stdout, f"{perm} مش في صلاحيات {apk_name}: {r.stdout}"


def _notes_apk():
    _apk("notes-pro", "SahlNotesPro.apk", "com.mostafa.notespro",
         ["USE_BIOMETRIC", "VIBRATE"],
         ["notespro_", "ملاحظاتي برو"])
check("notes-pro: APK في dist بصلاحيات بصمة واهتزاز", _notes_apk)


def _weather_apk():
    _apk("weather-app", "SahlWeather.apk", "com.mostafa.weatherapp",
         ["INTERNET", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"],
         ["api.open-meteo.com/v1/forecast", "geocoding-api.open-meteo.com",
          "Open-Meteo.com"])
check("weather-app: APK في dist بإنترنت وموقع وروابط Open-Meteo", _weather_apk)


def _app_sources():
    # التطبيقين سهل بس: مفيش Java/Kotlin مكتوب يدوياً في src
    for app in ("notes-pro", "weather-app"):
        src = os.path.join(ROOT, "examples", app, "src")
        for base, _dirs, files in os.walk(src):
            for f in files:
                assert f.endswith(".sahl"), f"ملف مش سهل في {app}: {f}"
    notes_src = ""
    for base, _dirs, files in os.walk(os.path.join(
            ROOT, "examples", "notes-pro", "src")):
        for f in files:
            notes_src += open(os.path.join(base, f), encoding="utf-8").read()
    for needle in ("احفظ_آمن", "بصمة_حيوية", "ابحث_ملاحظات", "وسوم_من_نص"):
        assert needle in notes_src, needle
    weather_src = ""
    for base, _dirs, files in os.walk(os.path.join(
            ROOT, "examples", "weather-app", "src")):
        for f in files:
            weather_src += open(os.path.join(base, f), encoding="utf-8").read()
    for needle in ("اجلب_رابط", "موقعي(", "رسم_بياني", "حدث_رسم",
                   "api.open-meteo.com"):
        assert needle in weather_src, needle
check("التطبيقين سهل بس وفيهم المميزات المطلوبة", _app_sources)


# ============ 3) انحدارات أخطاء موجة 7 (مفسر وAPK بنفس الدلالات) ============
def _split_semantics():
    # قسم() على مسافات، والفاصل الأخير بيخلي عنصر فاضي أخير
    eq(run('اطبع طول("a  b\tc".قسم())'), "3")
    eq(run('اطبع طول("   ".قسم())'), "0")
    eq(run('اطبع طول("أ،".قسم("،"))'), "2")
    eq(run('اطبع طول("".قسم(","))'), "1")
    try:
        run('اطبع "a b".قسم("")')
        raise AssertionError("قسم بفاصل فاضي كان لازم يرمي")
    except SahlError as e:
        assert "فاصل" in str(e)
check("قسم: مسافات/فاضي/فاصل أخير/فاصل فاضي", _split_semantics)


def _len_index_semantics():
    eq(run('اطبع طول("a\U0001f600b")'), "3")
    eq(run('اطبع "\U0001f600x"[0]'), "\U0001f600")
    eq(run('اطبع [10، 20][-1]'), "20")
    for bad in ('اطبع طول(5)', 'اطبع [10، 20][1.5]', 'اطبع [10][5]',
                'اطبع {"أ": 1}["ب"]', 'متغير ق = [1] ق[5] = 2'):
        try:
            run(bad)
            raise AssertionError(f"كان لازم يرمي: {bad}")
        except SahlError:
            pass
check("طول/فهرسة: إيموجي حرف واحد وأخطاء عربية", _len_index_semantics)


def _java_parity_sources():
    # نفس الدلالات في Java المولدة والruntime (الإثبات الكامل بناء APK فوق)
    rt = open(os.path.join(ROOT, "runtime", "com", "sahl", "runtime",
                           "SahlRT.java"), encoding="utf-8").read()
    assert "Pattern.quote(separator), -1" in rt, "SahlRT.split من غير حد -1"
    assert "codePointCount" in rt, "SahlRT.len مش بنقاط ترميز"
    assert "containsKey(key)" in rt, "SahlRT.get بيبلع مفتاح ناقص"
    codegen = open(os.path.join(ROOT, "sahl_lang", "codegen.py"),
                   encoding="utf-8").read()
    assert 'trimmed.split(' in codegen, "__sahlColl split مش على مسافات"
    assert "Pattern.quote(sep), -1" in codegen, "__sahlColl split من غير -1"
    assert "codePoints().forEach" in codegen, "__sahlItems مش بنقاط ترميز"
check("تكافؤ Java: قسم/طول/فهرسة زي المفسر", _java_parity_sources)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
