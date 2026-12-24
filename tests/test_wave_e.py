#!/usr/bin/env python3
# اختبارات موجة E (ألعاب/وسائط/ذكاء/ويب): 16 مكوناً جديداً
# مميزاً عن موجة 42، بحالة وردود عند التغيير بس، ودوال نقية
# بنفس الدلالات مفسر/Java. حدود: المفسر حالة ومعاينة نصية؛
# الرسم واللمس والصور في APK، والذكاء/الويب/التحميل حالة
# محلية مش خدمة ولا محرك متصفح ولا تنزيل فعلي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_e import (WAVE_E_COMPONENTS, article_reading_minutes,
                              confidence_level, fill_prompt_template,
                              format_media_time, health_percent,
                              joystick_direction, points_winner,
                              prompt_variables)

root = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn(); passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


def expect_error(code, needle):
    try:
        run(code)
    except SahlError as e:
        assert needle in str(e), f"{needle!r} مش في {e}"
        return
    raise AssertionError(f"كان لازم خطأ فيه {needle!r}")


def _pure():
    assert health_percent(72, 100) == 72
    assert health_percent(1, 3) == 33.3
    assert health_percent(5, 0) == 0
    assert health_percent(150, 100) == 100
    assert points_winner([["أ", 10], ["ب", 30]]) == "ب"
    assert points_winner([]) == ""
    assert joystick_direction(1, -1) == "يمين فوق"
    assert joystick_direction(0, 1) == "تحت"
    assert joystick_direction(-1, 0) == "يسار"
    assert joystick_direction(0.05, 0) == "ثابت"
    assert format_media_time(3723) == "1:02:03"
    assert format_media_time(65) == "1:05"
    assert format_media_time(-5) == "0:00"
    assert fill_prompt_template("أهلا {اسم} {x}",
                                {"اسم": "مصطفى"}) == "أهلا مصطفى {x}"
    assert prompt_variables("{أ} و{ب} و{أ}") == ["أ", "ب"]
    assert confidence_level(96) == "عالية جداً"
    assert confidence_level(82) == "عالية"
    assert confidence_level(60) == "متوسطة"
    assert confidence_level(40) == "منخفضة"
    assert article_reading_minutes(1450) == 8
    assert article_reading_minutes(0) == 0
    assert len(WAVE_E_COMPONENTS) == 16
check("دوال نقية: حياة وفائز واتجاه عصا ووقت وقالب وثقة وقراءة",
      _pure)


def _games():
    out = run("""
متغير سجل = []
متغير لوحة = لوحة_نقاط_لعبة([["مصطفى", 120], ["سارة", 95]],
    دالة(ق) { ضيف(سجل, طول(ق)) })
ضف_نقاط_لعبة(لوحة, "سارة", 40)
اطبع(فائز_لوحة_نقاط(لوحة))
ضف_نقاط_لعبة(لوحة, "سارة", -200)
اطبع(قيمة_نقاط_لعبة(لوحة)[1]["نقاط"])
صفر_نقاط_لعبة(لوحة)
حدث_نقاط_لعبة(لوحة, [["أ", 5], ["ب", 7]])
اطبع(فائز_لوحة_نقاط(لوحة))
متغير حياة = شريط_حياة_لعبة("بطل", 72, 100,
    دالة(ق) { ضيف(سجل, ق["نسبة"]) })
ضرر_لعبة(حياة, 25)
اطبع(قيمة_حياة(حياة)["حالي"])
شفاء_لعبة(حياة, 100)
اطبع(نسبة_حياة_شريط(حياة))
عين_حياة(حياة, 0)
اطبع(هل_حي_لعبة(حياة))
متغير خريطة = خريطة_مستوى_لعبة(["أ", "ب", "ج"], 0, 1)
اكمل_مستوى_لعبة(خريطة, 3)
اطبع(تقدم_مستويات(خريطة))
اطبع(قيمة_مستوى_لعبة(خريطة)["حالي"])
اختر_مستوى_لعبة(خريطة, "أ")
اطبع(قيمة_مستوى_لعبة(خريطة)["مفتوح"])
متغير عصا = عصا_تحكم_افتراضية("حركة", 0.15,
    دالة(ق) { ضيف(سجل, ق["اتجاه"]) })
حرك_عصا_تحكم(عصا, 0.8, -0.8)
اطبع(اتجاه_عصا_حالية(عصا))
اطبع(قيمة_عصا_تحكم(عصا)["قوة"])
صفر_عصا_تحكم(عصا)
اطبع(اتجاه_عصا_حالية(عصا))
اطبع(سجل)
""")
    assert "سارة" in out and "\n0\n" in out, out
    assert "47" in out and "100" in out and "غلط" in out, out
    assert "33.3" in out and "يمين فوق" in out, out
    assert "ثابت" in out, out
check("ألعاب: نقاط بفائز وحياة بضرر وشفاء ومستويات وعصا باتجاه",
      _games)


def _media():
    out = run("""
متغير سجل = []
متغير ترجمة = شريط_ترجمة_فيديو([[0, "أ"], [10, "ب"], [20, "ج"]], 30,
    دالة(ق) { ضيف(سجل, ق["نص"]) })
انتقل_ترجمة_فيديو(ترجمة, 12)
اطبع(قيمة_ترجمة_فيديو(ترجمة)["نص"])
ترجمة_تالية(ترجمة)
اطبع(قيمة_ترجمة_فيديو(ترجمة)["وقت"])
ترجمة_سابقة(ترجمة)
ترجمة_سابقة(ترجمة)
اطبع(قيمة_ترجمة_فيديو(ترجمة)["وقت"])
متغير قص = قص_صوت_تفاعلي("درس", 180, 15, 95,
    دالة(ق) { ضيف(سجل, ق["مدة_مختارة"]) })
اطبع(مدة_قص_صوت(قص))
عين_قص_صوت(قص, 30, 75)
اطبع(قيمة_قص_صوت(قص)["مدة_مختارة"])
متغير مقارنة = مقارنة_صور_قبل_بعد(
    "images/hero.jpg", "images/gallery-coast.jpg", 25,
    دالة(ق) { ضيف(سجل, ق["نسبة"]) })
عين_مقارنة_صور(مقارنة, 130)
اطبع(قيمة_مقارنة_صور(مقارنة)["نسبة"])
متغير فلتر = منتقي_فلتر_صورة(["طبيعي", "دافئ", "بارد"], "دافئ", 70)
اختر_فلتر_صورة(فلتر, "بارد")
عين_شدة_فلتر(فلتر, 40)
اطبع(قيمة_فلتر_صورة(فلتر)["فلتر"] + "|" + نص(قيمة_فلتر_صورة(فلتر)["شدة"]))
اطبع(سجل)
""")
    assert "\nب\n" in out and "\n20\n" in out and "\n0\n" in out, out
    assert "\n80\n" in out and "\n45\n" in out, out
    assert "\n100\n" in out and "بارد|40" in out, out
check("وسائط: ترجمة بتنقل وقص بمدى ومقارنة بنسبة وفلتر بشدة",
      _media)


def _ai():
    out = run("""
متغير سجل = []
متغير نموذج = بطاقة_نموذج_ذكاء("نور", "وصف", 32768, 0.7,
    دالة(ق) { ضيف(سجل, ق["حرارة"]) })
عين_حرارة_نموذج(نموذج, 3)
اطبع(قيمة_نموذج_ذكاء(نموذج)["حرارة"])
اطبع(قيمة_نموذج_ذكاء(نموذج)["سياق"])
متغير طلب = محرر_طلب_ذكاء("اشرح {موضوع} في {عدد} نقاط",
    {"موضوع": "الكسور"}, دالة(ق) { ضيف(سجل, ق) })
اطبع(متغيرات_طلب_ناقصة(طلب))
عين_متغير_طلب(طلب, "عدد", "3")
اطبع(قيمة_طلب_ذكاء(طلب))
اطبع(قالب_طلب_حالي(طلب))
متغير ثقة = مقياس_ثقة_ذكاء("ثقة", 82,
    دالة(ق) { ضيف(سجل, ق["وصف"]) })
اطبع(وصف_ثقة_ذكاء(ثقة))
عين_ثقة_ذكاء(ثقة, 35)
اطبع(قيمة_ثقة_ذكاء(ثقة)["وصف"])
متغير أدوات = قائمة_أدوات_ذكاء([
    {"اسم": "بحث", "وصف": "ملفات", "مفعل": صح},
    {"اسم": "صور", "وصف": "وصف", "مفعل": غلط}])
اطبع(أدوات_مفعلة(أدوات))
بدل_أداة_ذكاء(أدوات, "صور")
عين_أداة_ذكاء(أدوات, "بحث", غلط)
اطبع(أدوات_مفعلة(أدوات))
اطبع(طول(قيمة_أدوات_ذكاء(أدوات)))
اطبع(سجل)
""")
    assert "\n2\n" in out and "32768" in out, out
    assert "[عدد]" in out and "اشرح الكسور في 3 نقاط" in out, out
    assert "عالية" in out and "منخفضة" in out, out
    assert "[بحث]" in out and "[صور]" in out, out
check("ذكاء: نموذج بحرارة وطلب بمتغيرات وثقة بوصف وأدوات بتبديل",
      _ai)


def _web():
    out = run("""
متغير سجل = []
متغير روابط = شريط_روابط_ويب([
    {"عنوان": "سهل", "رابط": "sahl.example.com"},
    {"عنوان": "دروس", "رابط": "http://learn.example.com"}],
    دالة(ر) { ضيف(سجل, ر) })
اطبع(افتح_رابط_محفوظ(روابط, "دروس"))
اطبع(رابط_محفوظ_حالي(روابط))
ضف_رابط_محفوظ(روابط, "طقس", "weather.example.com/cairo")
اطبع(طول(قيمة_روابط_ويب(روابط)))
متغير مدير_ه = مدير_تبويبات_ويب([
    ["أ", "a.example.com"], ["ب", "b.example.com"],
    ["ج", "c.example.com"]], 0)
اختر_تبويب_ويب(مدير_ه, "ج")
اطبع(قيمة_تبويبات_ويب(مدير_ه)["حالي"])
ضف_تبويب_ويب(مدير_ه, "د", "d.example.com")
اطبع(قيمة_تبويبات_ويب(مدير_ه)["حالي"])
اقفل_تبويب_ويب(مدير_ه, "د")
اطبع(طول(قيمة_تبويبات_ويب(مدير_ه)["تبويبات"]))
متغير مقال = بطاقة_مقال_ويب("مقال", "مدونة",
    "blog.example.com/x", 1450, دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_مقال_ويب(مقال)["دقائق"])
بدل_حفظ_مقال(مقال)
اطبع(هل_مقال_محفوظ(مقال))
متغير تحميل = مؤشر_تحميل_ويب("ملف.zip", 35, "جاري",
    دالة(ق) { ضيف(سجل, ق["حالة"]) })
اوقف_تحميل_ويب(تحميل)
اطبع(قيمة_تحميل_ويب(تحميل)["حالة"])
استأنف_تحميل_ويب(تحميل)
حدث_تحميل_ويب(تحميل, 100)
اطبع(قيمة_تحميل_ويب(تحميل)["حالة"])
اطبع(سجل)
""")
    assert "https://learn.example.com" in out, out
    assert "\n3\n" in out and "\n2\n" in out, out
    assert "\n8\n" in out and "صح" in out, out
    assert "متوقف" in out and "مكتمل" in out, out
check("ويب: روابط https وتبويبات ومقال بدقائق وتحميل بحالات",
      _web)


def _errors():
    expect_error('متغير ل = لوحة_نقاط_لعبة([["أ", 1]])',
                 "لوحة_نقاط_لعبة")
    expect_error('متغير ل = لوحة_نقاط_لعبة([["أ", 1], ["أ", 2]])',
                 "مكرر")
    expect_error('متغير ح = شريط_حياة_لعبة("بطل", 10, 0)',
                 "الحد الأقصى")
    expect_error("""
متغير خ = خريطة_مستوى_لعبة(["أ", "ب"], 0, 1)
اختر_مستوى_لعبة(خ, "ب")
""", "مقفول")
    expect_error('متغير ت = شريط_ترجمة_فيديو([[10, "ب"], [5, "أ"]], 30)',
                 "مرتبة")
    expect_error('متغير ق = قص_صوت_تفاعلي("ص", 100, 50, 40)',
                 "النهاية")
    expect_error('متغير ر = شريط_روابط_ويب([["أ", "ftp://a.example.com"]])',
                 "https")
    expect_error("""
متغير ت = مدير_تبويبات_ويب([["أ", "a.example.com"]])
اقفل_تبويب_ويب(ت, "أ")
""", "آخر تبويب")
    expect_error("""
متغير ت = مؤشر_تحميل_ويب("م", 100)
حدث_تحميل_ويب(ت, 50)
""", "مكتمل")
    expect_error('متغير ن = بطاقة_نموذج_ذكاء("ن", "و", 0)',
                 "سياق")
    expect_error('قيمة_حياة(5)', "شريط_حياة_لعبة")
check("أخطاء عربية: لاعبين وحياة ومستوى مقفول وترجمة وروابط وتحميل",
      _errors)


def _semantic_and_codegen():
    # حرفيات غلط بتتلقط دلالياً قبل التشغيل
    try:
        transpile("""
تطبيق "فحص" {
    صفحة "ر" {
        متغير ر = شريط_روابط_ويب([["أ", "ftp://a.example.com"]])
    }
}
""")
        raise AssertionError("كان لازم خطأ دلالي")
    except SahlError as e:
        assert "https" in str(e), e
    java_src, _app, _perms = transpile("""
تطبيق "موجة E" {
    صفحة "الألعاب" {
        متغير لوحة = لوحة_نقاط_لعبة([["أ", 10], ["ب", 20]])
        متغير حياة = شريط_حياة_لعبة("بطل", 72, 100)
        متغير خريطة = خريطة_مستوى_لعبة(["أ", "ب"], 0, 1)
        متغير عصا = عصا_تحكم_افتراضية("حركة")
        متغير ترجمة = شريط_ترجمة_فيديو([[0, "أ"]], 30)
        متغير قص = قص_صوت_تفاعلي("درس", 180, 15, 95)
        متغير مقارنة = مقارنة_صور_قبل_بعد("images/hero.jpg", "images/gallery-coast.jpg")
        متغير فلتر = منتقي_فلتر_صورة(["دافئ", "بارد"])
        متغير نموذج = بطاقة_نموذج_ذكاء("نور", "وصف")
        متغير طلب = محرر_طلب_ذكاء("اشرح {موضوع}")
        متغير ثقة = مقياس_ثقة_ذكاء("ثقة", 82)
        متغير أدوات = قائمة_أدوات_ذكاء(["بحث"])
        متغير روابط = شريط_روابط_ويب([["سهل", "sahl.example.com"]])
        متغير مدير_ه = مدير_تبويبات_ويب([["أ", "a.example.com"]])
        متغير مقال = بطاقة_مقال_ويب("م", "مدونة", "blog.example.com/x", 400)
        متغير تحميل = مؤشر_تحميل_ويب("ملف.zip", 35)
        ضف_نقاط_لعبة(لوحة, "أ", 5)
        ضرر_لعبة(حياة, 10)
        حرك_عصا_تحكم(عصا, 1, -1)
        اطبع(مكونات_ألعاب_وسائط_ذكاء_ويب())
    }
}
""")
    for needle in ("SahlWaveE.gameScoreboard", "SahlWaveE.gameHealthBar",
                   "SahlWaveE.gameLevelMap",
                   "SahlWaveE.virtualJoystick",
                   "SahlWaveE.videoSubtitleTrack",
                   "SahlWaveE.audioTrimmer",
                   "SahlWaveE.beforeAfterImage",
                   "SahlWaveE.imageFilterPicker",
                   "SahlWaveE.aiModelCard",
                   "SahlWaveE.aiPromptEditor",
                   "SahlWaveE.aiConfidenceMeter",
                   "SahlWaveE.aiToolList",
                   "SahlWaveE.webBookmarkRail",
                   "SahlWaveE.webTabManager",
                   "SahlWaveE.webArticleCard",
                   "SahlWaveE.webDownloadIndicator",
                   "SahlWaveE.addGamePoints",
                   "SahlWaveE.damageGame",
                   "SahlWaveE.moveJoystick",
                   "SahlWaveE.waveEComponents"):
        assert needle in java_src, needle
check("دلالي + توليد Java: الستة عشر مكوناً مربوطين بـSahlWaveE",
      _semantic_and_codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_ه() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(نسبة_حياة(1, 3)))
    ضيف(أجزاء, فائز_نقاط([["أ", 10], ["ب", 30]]))
    ضيف(أجزاء, اتجاه_عصا(1, -1))
    ضيف(أجزاء, اتجاه_عصا(0, 1))
    ضيف(أجزاء, اتجاه_عصا(0.05, 0))
    ضيف(أجزاء, تنسيق_وقت_وسائط(3723))
    ضيف(أجزاء, تنسيق_وقت_وسائط(65))
    ضيف(أجزاء, ملء_قالب_طلب("أهلا {اسم} {x}", {"اسم": "مصطفى"}))
    ضيف(أجزاء, نص(طول(متغيرات_قالب_طلب("{أ} و{ب} و{أ}"))))
    ضيف(أجزاء, مستوى_ثقة(96))
    ضيف(أجزاء, مستوى_ثقة(40))
    ضيف(أجزاء, نص(وقت_قراءة_مقال(1450)))
    ضيف(أجزاء, نص(وقت_قراءة_مقال(0)))
    ضيف(أجزاء, نص(طول(مكونات_ألعاب_وسائط_ذكاء_ويب())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("33.3§ب§يمين فوق§تحت§ثابت§1:02:03§1:05§"
            "أهلا مصطفى {x}§2§عالية جداً§منخفضة§8§0§16")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_ه()")
    assert out.strip() == EXPECTED, f"{out.strip()!r} != {EXPECTED!r}"
check("تطابق: نتيجة المفسر للدوال النقية", _parity_interp)

javac = os.path.join(root, ".toolchain", "jdk", "bin", "javac")
java_bin = os.path.join(root, ".toolchain", "jdk", "bin", "java")
android_jar = os.path.join(
    root, ".toolchain", "android-sdk", "platforms", "android-34",
    "android.jar")
if os.path.exists(javac) and os.path.exists(java_bin) \
        and os.path.exists(android_jar):
    try:
        java_src, _app, _perms = transpile(PARITY)
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_ه",
                      java_src)
        assert m, "دالة الفحص المولدة مش موجودة"
        harness = """
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class Harness {
  public static void main(String[] a) throws Exception {
    Field f = Unsafe.class.getDeclaredField("theUnsafe");
    f.setAccessible(true);
    Unsafe u = (Unsafe) f.get(null);
    Class<?> c = Class.forName("com.mostafa.sahlapp.MainActivity");
    Object inst = u.allocateInstance(c);
    Method m = c.getDeclaredMethod(a[0]);
    m.setAccessible(true);
    System.out.println(m.invoke(inst));
  }
}
"""
        runtime = []
        for dirpath, _dirs, files in os.walk(
                os.path.join(root, "runtime")):
            runtime += [os.path.join(dirpath, f) for f in files
                        if f.endswith(".java")]
        with tempfile.TemporaryDirectory() as tmp:
            pkg = os.path.join(tmp, "com", "mostafa", "sahlapp")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "MainActivity.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(java_src)
            with open(os.path.join(tmp, "Harness.java"), "w",
                      encoding="utf-8") as fh:
                fh.write(harness)
            classes = os.path.join(tmp, "classes")
            os.makedirs(classes)
            proc = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", classes] + runtime
                + [os.path.join(pkg, "MainActivity.java"),
                   os.path.join(tmp, "Harness.java")],
                capture_output=True, text=True, timeout=600)
            assert proc.returncode == 0, \
                "javac فشل:\n" + proc.stderr[:3000]
            proc = subprocess.run(
                [java_bin, "-cp", classes + os.pathsep + android_jar,
                 "Harness", m.group(1)],
                capture_output=True, text=True, timeout=120)
            assert proc.returncode == 0, \
                "تشغيل Java فشل:\n" + proc.stderr[:2000]
            got = proc.stdout.strip()
            assert got == EXPECTED, \
                f"Java {got!r} != متوقع {EXPECTED!r}"
        passed += 1
        print("  ✓ تطابق Java فعلي: دوال موجة E النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
