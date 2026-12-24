#!/usr/bin/env python3
# اختبارات موجة Y (أندرويد وتصميم): رسوم سداسيات كثافة وأقواس
# ارتباط ومنحنى نبض ومصفوفة أوقات، منتقيات وضع تركيز وحجم
# بطاقة واستدارة زوايا وكثافة واجهة، حقلا رقم طلب ومسار ملف،
# بطاقات زجاجية مترو وملعب ودراجة ودرس موسيقى وقهوة وسينما،
# ولوحات مزاج وروتين صباحي وشرب ماء وجلسات تركيز.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK بس.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_y import (ANDROID_Y_COMPONENTS, arc_share,
                              bike_service_due, card_height_dp,
                              coffee_total, corner_radius_dp,
                              density_padding_dp, file_path_extension,
                              file_path_name, focus_minutes,
                              focus_session_percent, hex_share,
                              is_valid_order_code,
                              metro_trips_affordable,
                              mood_score, music_lesson_remaining,
                              normalize_file_path,
                              normalize_order_code, order_code_prefix,
                              pulse_average, pulse_peaks,
                              routine_percent, seat_row,
                              stadium_fill_percent, time_cell_level,
                              water_percent)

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
    assert hex_share(25, 100) == 25
    assert hex_share(1, 3) == 33.3
    assert hex_share(5, 0) == 0
    assert arc_share(9, 30) == 30
    assert pulse_peaks([1, 5, 2, 6, 3]) == 2
    assert pulse_peaks([1, 2, 3]) == 0
    assert pulse_peaks("مش قائمة") == 0
    assert pulse_average([60, 70, 80]) == 70
    assert pulse_average([]) == 0
    assert time_cell_level(0, 10) == 0
    assert time_cell_level(2, 10) == 1
    assert time_cell_level(10, 10) == 4
    assert time_cell_level(5, 0) == 0
    assert focus_minutes("عميق") == 50
    assert focus_minutes("مراجعة") == 15
    assert focus_minutes("مجهول") == 0
    assert card_height_dp("واسع") == 192
    assert corner_radius_dp("دائرية") == 32
    assert density_padding_dp("مريحة") == 16
    assert normalize_order_code("ab1234") == "AB-1234"
    assert normalize_order_code("xy-9876") == "XY-9876"
    assert normalize_order_code("ABC123") == ""
    assert is_valid_order_code("AB-1234")
    assert not is_valid_order_code("1234")
    assert order_code_prefix("xy9876") == "XY"
    assert order_code_prefix("غلط") == ""
    assert normalize_file_path("assets//images/./hero.JPG") == \
        "assets/images/hero.JPG"
    assert normalize_file_path("assets\\images\\hero.jpg") == \
        "assets/images/hero.jpg"
    assert normalize_file_path("../secret.txt") == ""
    assert normalize_file_path("C:/secret.txt") == ""
    assert file_path_extension("a/b.JPG") == "jpg"
    assert file_path_extension("a/README") == ""
    assert file_path_name("assets/images/hero.jpg") == "hero.jpg"
    assert metro_trips_affordable(40) == 5
    assert metro_trips_affordable(40, 10) == 4
    assert metro_trips_affordable(40, 0) == 0
    assert stadium_fill_percent(7, 14) == 50
    assert stadium_fill_percent(20, 14) == 100
    assert bike_service_due(250, 250)
    assert not bike_service_due(180, 250)
    assert music_lesson_remaining(45, 40) == 27
    assert coffee_total(35, 2) == 70
    assert coffee_total(35, 2, True) == 74
    assert seat_row("c7") == "C"
    assert seat_row("77") == ""
    assert mood_score("سعيد") == 5
    assert mood_score("مجهول") == 0
    assert routine_percent(1, 4) == 25
    assert water_percent(500, 2000) == 25
    assert focus_session_percent(3, 4) == 75
    assert len(ANDROID_Y_COMPONENTS) == 20
    assert len(set(ANDROID_Y_COMPONENTS)) == 20
check("دوال نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _pure)


def _charts():
    out = run("""
متغير سجل = []
متغير سداسيات = رسم_سداسيات_كثافة([["قراءة", 42], ["رياضة", 28],
    {"عنوان": "نوم", "قيمة": 70}], دالة(قيم) { ضيف(سجل, طول(قيم)) })
اطبع(أقوى_خلية_سداسية(سداسيات)["عنوان"] + "|" +
    نص(أقوى_خلية_سداسية(سداسيات)["حصة"]))
حدث_سداسيات(سداسيات, [["أ", 10], ["ب", 30], ["ج", 20]])
اطبع(أقوى_خلية_سداسية(سداسيات)["عنوان"] + "|" + نص(طول(سجل)))
متغير أقواس = رسم_أقواس_ارتباط([["نوم", "تركيز", 9],
    ["رياضة", "نوم", 7], ["قراءة", "تركيز", 6]])
اطبع(أقوى_قوس_ارتباط(أقواس)["من"] + "|" +
    نص(أقوى_قوس_ارتباط(أقواس)["حصة"]))
متغير نبض = رسم_منحنى_نبض([62, 68, 64, 75, 70, 82, 76])
اطبع(نص(قيمة_نبض(نبض)["أعلى"]) + "|" + نص(قمم_منحنى_نبض(نبض)))
حدث_نبض(نبض, [1, 5, 2, 6, 3])
اطبع(قيمة_نبض(نبض)["متوسط"])
متغير أوقات = رسم_مصفوفة_أوقات([["تركيز", [3, 5, 4, 6, 5, 2, 1]],
    ["قراءة", [2, 3, 2, 4, 3, 5, 4]]])
اطبع(أنشط_صف_أوقات(أوقات)["عنوان"] + "|" +
    نص(قيمة_مصفوفة_أوقات(أوقات)[0]["ذروة"]) + "|" +
    نص(قيمة_مصفوفة_أوقات(أوقات)[0]["مستويات"][3]))
اطبع(طول(مكونات_أندرويد_ي()))
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["نوم|50", "ب|1", "نوم|40.9", "82|3", "3.4",
                     "تركيز|3|4", "20"], lines
check("رسوم: سداسيات وأقواس ونبض ومصفوفة ورد عند التحديث", _charts)


def _pickers_inputs():
    out = run("""
متغير سجل = []
متغير تركيز = منتقي_وضع_تركيز("تركيز", "هادئ",
    دالة(ق) { ضيف(سجل, ق) })
اطبع(قيمة_وضع_تركيز(تركيز) + "|" + نص(دقائق_وضع_منتقي(تركيز)))
عين_وضع_تركيز(تركيز, "عميق")
عين_وضع_تركيز(تركيز, "عميق")
اطبع(نص(دقائق_وضع_منتقي(تركيز)) + "|" + نص(طول(سجل)))
متغير حجم = منتقي_حجم_بطاقة("حجم")
اطبع(قيمة_حجم_بطاقة(حجم) + "|" + نص(ارتفاع_بطاقة_منتقي(حجم)))
عين_حجم_بطاقة(حجم, 3)
اطبع(قيمة_حجم_بطاقة(حجم))
متغير استدارة = منتقي_استدارة_زوايا("استدارة", "كبيرة")
اطبع(نصف_قطر_منتقي(استدارة))
متغير كثافة = منتقي_كثافة_واجهة("كثافة", "مدمجة")
اطبع(حشوة_كثافة_منتقي(كثافة))
متغير طلب = حقل_رقم_طلب("طلب", "ab1234")
اطبع(قيمة_رقم_طلب(طلب) + "|" + بادئة_حقل_طلب(طلب) + "|" +
    نص(هل_حقل_رقم_طلب_صحيح(طلب)))
عين_رقم_طلب(طلب, "xy 9876")
اطبع(قيمة_رقم_طلب(طلب))
متغير مسار = حقل_مسار_ملف("مسار", "assets//images/./hero.JPG")
اطبع(قيمة_مسار_ملف(مسار) + "|" + امتداد_حقل_مسار(مسار) + "|" +
    اسم_حقل_مسار(مسار))
عين_مسار_ملف(مسار, "docs\\\\guide.md")
اطبع(قيمة_مسار_ملف(مسار))
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["هادئ|25", "50|1", "متوسط|128", "واسع", "24",
                     "8", "AB-1234|AB|صح", "XY-9876",
                     "assets/images/hero.JPG|jpg|hero.JPG",
                     "docs/guide.md"], lines
check("منتقيات وحقول: قيم ورد عند التغيير بس وتنضيف", _pickers_inputs)


def _glass():
    out = run("""
متغير مترو = بطاقة_اشتراك_مترو("مترو", 40, 5)
اطبع(نص(قيمة_اشتراك_مترو(مترو)["رحلات_ممكنة"]))
استخدم_رحلة_مترو(مترو)
اطبع(نص(قيمة_اشتراك_مترو(مترو)["رصيد"]) + "|" +
    نص(قيمة_اشتراك_مترو(مترو)["رحلات"]))
اشحن_رصيد_مترو(مترو, 50)
اطبع(قيمة_اشتراك_مترو(مترو)["رصيد"])
متغير ملعب = بطاقة_حجز_ملعب("ملعب", "18:30", 8, 14)
ضيف_لاعب_ملعب(ملعب)
اطبع(نص(قيمة_حجز_ملعب(ملعب)["لاعبون"]) + "|" +
    نص(قيمة_حجز_ملعب(ملعب)["أماكن_فاضية"]) + "|" +
    نص(قيمة_حجز_ملعب(ملعب)["امتلاء"]))
اطبع(بدل_تأكيد_ملعب(ملعب))
متغير دراجة = بطاقة_صيانة_دراجة("دراجة", 180, 250)
زود_كيلومترات_دراجة(دراجة, 70)
اطبع(قيمة_صيانة_دراجة(دراجة)["حالة"] + "|" +
    نص(قيمة_صيانة_دراجة(دراجة)["باقي"]))
صفر_صيانة_دراجة(دراجة)
اطبع(قيمة_صيانة_دراجة(دراجة)["كيلومترات"])
متغير درس = بطاقة_درس_موسيقى("بيانو", "منى", 45, 40)
قدم_درس_موسيقى(درس)
اطبع(نص(قيمة_درس_موسيقى(درس)["تقدم"]) + "|" +
    نص(قيمة_درس_موسيقى(درس)["باقي_دقائق"]))
عين_دقائق_درس(درس, 60)
اطبع(قيمة_درس_موسيقى(درس)["باقي_دقائق"])
متغير قهوة = بطاقة_طلب_قهوة("قهوة", 35, 2)
زود_كمية_قهوة(قهوة)
بدل_سكر_قهوة(قهوة)
اطبع(قيمة_طلب_قهوة(قهوة)["إجمالي"])
متغير سينما = بطاقة_تذكرة_سينما("فيلم", "20:15", "c7", 120)
اطبع(قيمة_تذكرة_سينما(سينما)["مقعد"] + "|" +
    قيمة_تذكرة_سينما(سينما)["صف"])
بدل_حجز_سينما(سينما)
عين_مقعد_سينما(سينما, "d9")
اطبع(قيمة_تذكرة_سينما(سينما)["مقعد"] + "|" +
    نص(قيمة_تذكرة_سينما(سينما)["محجوزة"]))
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["5", "32|4", "82", "9|5|64.3", "صح",
                     "صيانة مستحقة|0", "0", "50|22.5", "30", "111",
                     "C7|C", "D9|صح"], lines
check("بطاقات زجاجية: مترو وملعب ودراجة وموسيقى وقهوة وسينما",
      _glass)


def _boards():
    out = run("""
متغير سجل = []
متغير مزاج = لوحة_مزاج_يومي("مزاج", "هادئ",
    دالة(ق) { ضيف(سجل, ق["مزاج"]) })
اطبع(قيمة_مزاج_يومي(مزاج)["مزاج"] + "|" + نص(نقاط_لوحة_مزاج(مزاج)))
عين_مزاج_يومي(مزاج, "سعيد")
عين_مزاج_يومي(مزاج, "سعيد")
اطبع(نص(نقاط_لوحة_مزاج(مزاج)) + "|" + نص(طول(سجل)))
متغير روتين = مخطط_روتين_صباحي("صباحي", ["ماء", "رياضة", "قراءة", "فطار"])
بدل_خطوة_روتين(روتين, "ماء")
بدل_خطوة_روتين(روتين, 1)
اطبع(نص(قيمة_روتين_صباحي(روتين)["تم"]) + "|" +
    نص(نسبة_روتين_صباحي(روتين)))
متغير ماء = متتبع_شرب_ماء(2000, 500)
اشرب_ماء(ماء, 250)
اطبع(نص(قيمة_شرب_ماء(ماء)["حالي_مل"]) + "|" +
    نص(قيمة_شرب_ماء(ماء)["نسبة"]) + "|" +
    نص(قيمة_شرب_ماء(ماء)["باقي_مل"]))
صفر_شرب_ماء(ماء)
اطبع(قيمة_شرب_ماء(ماء)["حالي_مل"])
متغير جلسات = لوحة_جلسات_تركيز(4, 1)
اكمل_جلسة_تركيز(جلسات)
اطبع(نص(قيمة_جلسات_تركيز(جلسات)["تم"]) + "|" +
    نص(قيمة_جلسات_تركيز(جلسات)["نسبة"]))
صفر_جلسات_تركيز(جلسات)
اطبع(قيمة_جلسات_تركيز(جلسات)["تم"])
""")
    lines = [l for l in out.splitlines() if not l.startswith("[")]
    assert lines == ["هادئ|4", "5|1", "2|50", "750|37.5|1250", "0",
                     "2|50", "0"], lines
check("لوحات: مزاج وروتين وماء وجلسات تركيز", _boards)


def _errors():
    expect_error('متغير س = رسم_سداسيات_كثافة([["أ", 1], ["ب", 2]])',
                 "رسم_سداسيات_كثافة بياخد")
    expect_error('متغير س = رسم_سداسيات_كثافة([["أ", 1], ["أ", 2],'
                 ' ["ب", 3]])', "مكرر")
    expect_error('متغير س = رسم_سداسيات_كثافة([["أ", -1], ["ب", 2],'
                 ' ["ج", 3]])', "سالبة")
    expect_error('متغير ق = رسم_أقواس_ارتباط([["أ", "أ", 5],'
                 ' ["ب", "ج", 3]])', "طرفين مختلفين")
    expect_error('متغير ق = رسم_أقواس_ارتباط([["أ", "ب", 0],'
                 ' ["ب", "ج", 3]])', "موجبة")
    expect_error('متغير ن = رسم_منحنى_نبض([1, 2, 3])',
                 "رسم_منحنى_نبض بياخد")
    expect_error('متغير أوقات = رسم_مصفوفة_أوقات([["أ", [1, 2, 3]],'
                 ' ["ب", [1, 2, 3, 4, 5, 6, 7]]])', "7 قيم")
    expect_error('متغير ت = منتقي_وضع_تركيز("ت", "خارق")',
                 "وضع تركيز مش معروف")
    expect_error('متغير ح = منتقي_حجم_بطاقة("ح", "عملاق")',
                 "حجم بطاقة مش معروف")
    expect_error('متغير ط = حقل_رقم_طلب("ط", "ABC123")',
                 "رقم طلب مش صالح")
    expect_error('متغير م = حقل_مسار_ملف("م", "../secret")',
                 "مسار مش صالح")
    expect_error('متغير م = بطاقة_اشتراك_مترو("م", -5, 3)',
                 "سالبة")
    expect_error('متغير م = بطاقة_حجز_ملعب("م", "25:99", 3, 14)',
                 "HH:MM")
    expect_error('متغير م = بطاقة_حجز_ملعب("م", "18:30", 20, 14)',
                 "السعة")
    expect_error('متغير د = بطاقة_صيانة_دراجة("د", 10, 0)',
                 "موجب")
    expect_error('متغير س = بطاقة_تذكرة_سينما("ف", "20:15", "77", 100)',
                 "مقعد")
    expect_error('متغير ر = مخطط_روتين_صباحي("ر", ["أ", "أ", "ب"])',
                 "مخطط_روتين_صباحي")
    expect_error('متغير م = متتبع_شرب_ماء(0)', "موجباً")
    expect_error('متغير ج = لوحة_جلسات_تركيز(0)', "موجباً")
    expect_error('متغير م = لوحة_مزاج_يومي("م", "طاير")',
                 "مزاج مش معروف")
    expect_error('اطبع(قيمة_اشتراك_مترو("مش بطاقة"))',
                 "محتاجة مكون")
check("أخطاء عربية: رسوم ومنتقيات وحقول وبطاقات ولوحات", _errors)


def _semantic():
    # حرفيات غلط بتتلقط دلالياً قبل التشغيل (transpile بيفحص)
    for code, needle in (
            ('تطبيق "أ" { صفحة "ر" { متغير س = '
             'رسم_سداسيات_كثافة([["أ", 1]]) } }',
             "رسم_سداسيات_كثافة"),
            ('تطبيق "أ" { صفحة "ر" { متغير ت = '
             'منتقي_وضع_تركيز("ت", "خارق") } }',
             "وضع تركيز مش معروف"),
            ('تطبيق "أ" { صفحة "ر" { متغير ط = '
             'حقل_رقم_طلب("ط", "ABC123") } }',
             "رقم طلب مش صالح"),
            ('تطبيق "أ" { صفحة "ر" { متغير م = '
             'بطاقة_حجز_ملعب("م", "25:99", 3, 14) } }',
             "HH:MM"),
            ('تطبيق "أ" { صفحة "ر" { متغير ر = '
             'مخطط_روتين_صباحي("ر", ["أ", "أ", "ب"]) } }',
             "مخطط_روتين_صباحي")):
        try:
            transpile(code)
        except SahlError as e:
            assert needle in str(e), f"{needle!r} مش في {e}"
        else:
            raise AssertionError(f"كان لازم خطأ دلالي فيه {needle!r}")
check("فحص دلالي للحرفيات قبل البناء", _semantic)


def _codegen():
    java, _app, _perms = transpile("""
تطبيق "موجة Y" {
    صفحة "الرئيسية" {
        متغير سداسيات = رسم_سداسيات_كثافة([["أ", 1], ["ب", 2], ["ج", 3]])
        متغير أقواس = رسم_أقواس_ارتباط([["أ", "ب", 5], ["ب", "ج", 3]])
        متغير نبض = رسم_منحنى_نبض([1, 5, 2, 6, 3])
        متغير أوقات = رسم_مصفوفة_أوقات([["أ", [1, 2, 3, 4, 5, 6, 7]],
            ["ب", [7, 6, 5, 4, 3, 2, 1]]])
        متغير تركيز = منتقي_وضع_تركيز("تركيز")
        متغير حجم = منتقي_حجم_بطاقة("حجم")
        متغير استدارة = منتقي_استدارة_زوايا("استدارة")
        متغير كثافة = منتقي_كثافة_واجهة("كثافة")
        متغير طلب = حقل_رقم_طلب("طلب")
        متغير مسار = حقل_مسار_ملف("مسار")
        متغير مترو = بطاقة_اشتراك_مترو("مترو", 40, 5)
        متغير ملعب = بطاقة_حجز_ملعب("ملعب", "18:30", 8, 14)
        متغير دراجة = بطاقة_صيانة_دراجة("دراجة", 180, 250)
        متغير درس = بطاقة_درس_موسيقى("بيانو", "منى", 45, 40)
        متغير قهوة = بطاقة_طلب_قهوة("قهوة", 35, 2)
        متغير سينما = بطاقة_تذكرة_سينما("فيلم", "20:15", "C7", 120)
        متغير مزاج = لوحة_مزاج_يومي("مزاج")
        متغير روتين = مخطط_روتين_صباحي("صباحي", ["ماء", "رياضة", "قراءة"])
        متغير ماء = متتبع_شرب_ماء(2000)
        متغير جلسات = لوحة_جلسات_تركيز(4)
        اطبع(قيمة_اشتراك_مترو(مترو))
        اطبع(نظف_رقم_طلب("ab1234"))
        اطبع(طول(مكونات_أندرويد_ي()))
    }
}
""")
    for needle in ("SahlWaveY.hexDensity(", "SahlWaveY.arcLinks(",
                   "SahlWaveY.pulseCurve(", "SahlWaveY.timeMatrix(",
                   "SahlWaveY.focusModePicker(",
                   "SahlWaveY.cardSizePicker(",
                   "SahlWaveY.cornerPicker(",
                   "SahlWaveY.densityPicker(",
                   "SahlWaveY.orderCodeInput(",
                   "SahlWaveY.filePathInput(",
                   "SahlWaveY.metroCard(", "SahlWaveY.stadiumCard(",
                   "SahlWaveY.bikeCard(", "SahlWaveY.musicLessonCard(",
                   "SahlWaveY.coffeeCard(", "SahlWaveY.cinemaCard(",
                   "SahlWaveY.moodBoard(", "SahlWaveY.morningRoutine(",
                   "SahlWaveY.waterTracker(",
                   "SahlWaveY.focusSessionsBoard(",
                   "SahlWaveY.metroValue(",
                   "SahlWaveY.normalizeOrderCode(",
                   "import com.sahl.runtime.SahlWaveY;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة Y", _codegen)


PARITY = """
استورد نصوص
دالة فحص_موجة_ي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(حصة_خلية_سداسية(1, 3)))
    ضيف(أجزاء, نص(حصة_قوس_ارتباط(9, 30)))
    ضيف(أجزاء, نص(عدد_قمم_نبض([1, 5, 2, 6, 3])))
    ضيف(أجزاء, نص(متوسط_نبض([60, 70, 80])))
    ضيف(أجزاء, نص(مستوى_خلية_وقت(2, 10)))
    ضيف(أجزاء, نص(دقائق_وضع_تركيز("عميق")))
    ضيف(أجزاء, نص(ارتفاع_حجم_بطاقة("واسع")))
    ضيف(أجزاء, نص(نصف_قطر_استدارة("دائرية")))
    ضيف(أجزاء, نص(حشوة_كثافة_واجهة("مريحة")))
    ضيف(أجزاء, نظف_رقم_طلب("ab1234"))
    ضيف(أجزاء, نص(هل_صيغة_رقم_طلب("ABC123")))
    ضيف(أجزاء, بادئة_رقم_طلب("xy9876"))
    ضيف(أجزاء, نظف_مسار_ملف("assets//images/./hero.JPG"))
    ضيف(أجزاء, امتداد_مسار_ملف("a/b.JPG"))
    ضيف(أجزاء, اسم_ملف_مسار("assets/images/hero.jpg"))
    ضيف(أجزاء, نص(رحلات_مترو_ممكنة(40, 10)))
    ضيف(أجزاء, نص(نسبة_امتلاء_ملعب(9, 14)))
    ضيف(أجزاء, نص(هل_صيانة_دراجة_مستحقة(250, 250)))
    ضيف(أجزاء, نص(دقائق_درس_باقية(45, 40)))
    ضيف(أجزاء, نص(إجمالي_طلب_قهوة(35, 2, صح)))
    ضيف(أجزاء, صف_مقعد_سينما("c7"))
    ضيف(أجزاء, نص(نقاط_مزاج("سعيد")))
    ضيف(أجزاء, نص(نسبة_إنجاز_روتين(1, 4)))
    ضيف(أجزاء, نص(نسبة_شرب_ماء(500, 2000)))
    ضيف(أجزاء, نص(نسبة_جلسات_تركيز(3, 4)))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_ي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = ("33.3§30§2§70§1§50§192§32§16§AB-1234§غلط§XY§"
            "assets/images/hero.JPG§jpg§hero.jpg§4§64.3§صح§27§74§"
            "C§5§25§25§75§20")


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_ي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_ي",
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
        print("  ✓ تطابق Java فعلي: رسوم وحقول وبطاقات ولوحات على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
