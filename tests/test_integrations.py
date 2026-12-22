#!/usr/bin/env python3
# اختبارات تكاملات سهل — شغلها: python3 tests/test_integrations.py
# بتتحقق من: ترجمة Java ضد android.jar، وجود الكتالوج واكتماله،
# تحليل الأمثلة والوحدات نحوياً، تشغيل المنطق الصافي فعلياً في
# المفسر، غياب الإيموجي، وتوثيق الصلاحية لكل تكامل.
import glob
import io
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from sahl_lang import Interpreter, Parser, tokenize  # noqa: E402

passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  OK {name}")
    else:
        failed += 1
        print(f"  FAIL {name} {detail}")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------- 1) كود Java بيترجم ضد android.jar ----------
java_files = sorted(glob.glob(
    "integrations/android/com/sahl/integrations/*.java"))
expected_java = {
    "SahlNet", "SahlJson", "SahlDb", "SahlSensors", "SahlLocation",
    "SahlCamera", "SahlCharts", "SahlImage", "SahlWeather",
}
found_java = {os.path.splitext(os.path.basename(p))[0] for p in java_files}
check("كلاسات Java التسعة موجودة", found_java == expected_java,
      f"found={sorted(found_java)}")

javac = os.path.join(".toolchain", "jdk", "bin", "javac")
android_jar = os.path.join(
    ".toolchain", "android-sdk", "platforms", "android-34", "android.jar")
check("أدوات الترجمة موجودة (.toolchain)",
      os.path.isfile(javac) and os.path.isfile(android_jar))
if os.path.isfile(javac) and os.path.isfile(android_jar) and java_files:
    with tempfile.TemporaryDirectory() as out_dir:
        proc = subprocess.run(
            [javac, "-encoding", "UTF-8", "-cp", android_jar,
             "-d", out_dir] + java_files,
            capture_output=True, text=True)
        classes = glob.glob(os.path.join(
            out_dir, "com", "sahl", "integrations", "*.class"))
        check("Java بيترجم ضد android.jar من غير أخطاء",
              proc.returncode == 0 and len(classes) >= len(java_files),
              proc.stderr.strip()[:400])
        check("مفيش تبعيات خارجية في Java (imports أندرويد/جافا بس)",
              all(re.match(r"(android|java|org\.json)\.",
                           line.split()[1].rstrip(";"))
                  for path in java_files
                  for line in read(path).splitlines()
                  if line.startswith("import ")))

# ---------- 2) الكتالوج موجود وكامل ----------
catalog_path = "integrations/CATALOG.md"
check("الكتالوج موجود", os.path.isfile(catalog_path))
catalog = read(catalog_path) if os.path.isfile(catalog_path) else ""
for topic in ["HTTP/JSON", "صور", "خرائط", "موقع", "كاميرا", "حساسات",
              "إشعارات", "SQLite", "رسوم بيانية", "Lottie",
              "Material", "Supabase", "Appwrite", "PocketBase", "MQTT",
              "Open-Meteo", "RSS", "Frankfurter", "MyMemory",
              "LibreTranslate"]:
    check(f"الكتالوج بيغطي: {topic}", topic in catalog)
for status in ["شغال دلوقتي", "تجريبي", "خارطة"]:
    check(f"الكتالوج بيستخدم حالة: {status}", status in catalog)
for license_name in ["Apache-2.0", "MIT", "BSD", "CC BY 4.0", "AGPL"]:
    check(f"الكتالوج بيذكر ترخيص: {license_name}", license_name in catalog)

# ---------- 3) الصلاحيات موثقة لكل تكامل ----------
for perm in ["android.permission.INTERNET",
             "android.permission.ACCESS_FINE_LOCATION",
             "android.permission.CAMERA",
             "android.permission.POST_NOTIFICATIONS",
             "android.permission.READ_MEDIA_IMAGES",
             "android.permission.VIBRATE"]:
    check(f"صلاحية موثقة في الكتالوج: {perm}", perm in catalog)
for arabic_perm in ['صلاحية "انترنت"', 'صلاحية "موقع"',
                    'صلاحية "كاميرا"', 'صلاحية "اشعارات"']:
    check(f"صلاحية سهل موثقة: {arabic_perm}", arabic_perm in catalog)
for path in java_files:
    check(f"صلاحية موثقة في {os.path.basename(path)}",
          "الصلاحية" in read(path))
sahl_modules = sorted(glob.glob("integrations/sahl/*.sahl"))
check("وحدات سهل موجودة (12)", len(sahl_modules) == 12,
      f"found={len(sahl_modules)}")
for path in sahl_modules:
    text = read(path)
    check(f"صلاحية وحالة موثقين في {os.path.basename(path)}",
          "الصلاحية" in text
          and ("[شغال دلوقتي]" in text or "[محتاج builtin]" in text
               or "[تجريبي]" in text))

# ---------- 4) مواصفة الـbuiltins كاملة ----------
builtins_doc = read("integrations/BUILTINS.md")
for name in ["اجلب_رابط", "اجلب_رابط_بهيدرز", "ابعت_رابط",
             "ابعت_رابط_بهيدرز", "حلل_json", "نص_json", "رمز_رابط",
             "طقس_الان", "سعر_عملة", "اسعار_عملات", "ترجم_نص",
             "موقعي_الان", "موقعي_بدقة", "حساسات_الان", "نسبة_البطارية",
             "التقط_صورة", "اختار_صورة", "صورة_من_رابط",
             "رسم_اعمدة", "رسم_خط", "افتح_قاعدة", "قاعدة_انشئ_جدول",
             "قاعدة_ضيف", "قاعدة_كل", "قاعدة_عدل", "قاعدة_احذف",
             "قاعدة_عين", "قاعدة_هات", "خريطة_عرض",
             "mqtt_انشر", "mqtt_اشترك"]:
    check(f"builtin موثقة: {name}", name in builtins_doc)

# ---------- 5) الأمثلة والوحدات بتتحلل نحوياً ----------
examples = sorted(glob.glob("integrations/examples/*.sahl"))
check("أمثلة التكاملات موجودة (6)", len(examples) == 6,
      f"found={len(examples)}")
for path in sahl_modules + examples:
    try:
        ast = Parser(tokenize(read(path))).parse()
        check(f"بيتحلل نحوياً: {path}", len(ast) > 0)
    except Exception as e:  # noqa: BLE001
        check(f"بيتحلل نحوياً: {path}", False, str(e))

# ---------- 6) المنطق الصافي بيشتغل فعلياً في المفسر ----------
pure_code = """
استورد "integrations/sahl/طقس.sahl"
استورد "integrations/sahl/اخبار.sahl"
استورد "integrations/sahl/عملات.sahl"
استورد "integrations/sahl/حساسات.sahl"
استورد "integrations/sahl/رسوم_بيانية.sahl"
استورد "integrations/sahl/موقع_وخرائط.sahl"
استورد "integrations/sahl/شبكة.sahl"
استورد "integrations/sahl/صور_وكاميرا.sahl"
اطبع وصف_كود_الطقس(0)
اطبع وصف_كود_الطقس(95)
اطبع عناوين_من_rss("<rss><channel><title>قناة</title><item><title>خبر أول</title></item><item><title><![CDATA[خبر تاني]]></title></item></channel></rss>"، 5)
اطبع حول_بمبلغ_وسعر(100، 48.5)
اطبع وصف_الاضاءة(50)
اطبع وصف_اتجاه_الهاتف(0، 9.8)
اطبع نسب_مئوية([25، 75])
اطبع اكبر_قيمة([3، 9، 4])
اطبع وصف_حالة_http(404)
اطبع هل_رابط_صورة("https://x.test/a.JPG")
اطبع يحتوي(رابط_الطقس(30.0444، 31.2357)، "api.open-meteo.com")
"""
out = io.StringIO()
try:
    Interpreter(out=out).run(pure_code)
    lines = out.getvalue().strip().splitlines()
except Exception as e:  # noqa: BLE001
    lines = []
    check("المنطق الصافي بيشتغل في المفسر", False, str(e))
expected_lines = ["صافي", "عاصفة رعدية", "[خبر أول، خبر تاني]", "4850",
                  "إضاءة خافتة", "واقف", "[25، 75]", "9",
                  "مش موجود", "صح", "صح"]
check("نتائج المنطق الصافي صح", lines == expected_lines,
      f"got={lines}")

# ---------- 7) مفيش إيموجي في أي ملف تكاملات ----------
emoji_re = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")
all_files = [p for p in glob.glob("integrations/**/*", recursive=True)
             if os.path.isfile(p)]
check("ملفات التكاملات موجودة", len(all_files) >= 30,
      f"found={len(all_files)}")
for path in all_files:
    check(f"من غير إيموجي: {path}", not emoji_re.search(read(path)))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
