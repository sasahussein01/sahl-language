#!/usr/bin/env python3
# اختبارات موجة EJ (أندرويد وتصميم): 24 مكوناً جديداً.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس فعلي ولا تتبع تدريب،
# ورمز أمين المكتبة تنسيق شكلي، وطول السلم يدوي.
# غير مختبر على Galaxy A72 الحقيقي.
import io
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.wave_ej_android import ANDROID_EJ_COMPONENTS, palace_courtyards_fountains_budget_total, palace_courtyards_fountains_budget_share, palace_courtyards_fountains_budget_label, atlas_great_peaks_diff, atlas_great_peaks_percent, atlas_great_peaks_direction, high_peaks_clarity_gain, high_peaks_clarity_level, high_peaks_clarity_average, rural_ney_training_day_total, rural_ney_drill_share, rural_ney_training_day_state, antique_manuscripts_hall_width_dp, summer_figs_festival_card_radius_dp, rare_wax_seals_gallery_padding_dp, mountain_trains_station_icon_size_dp, normalize_manuscripts_librarian_code, is_valid_manuscripts_librarian_code, manuscripts_librarian_code_number, high_gardens_wooden_ladder_length_label, high_gardens_wooden_ladder_length_left, thuluth_calligraphy_sessions_left, thuluth_calligraphy_session_price, winter_stars_kit_missing, winter_stars_kit_percent, shadow_rehearsals_hall_total, shadow_rehearsals_hall_share, antique_buttons_shelves_missing, antique_buttons_shelves_percent, scented_candles_sessions_left, scented_candles_session_price, market_spices_baskets_missing, market_spices_baskets_percent, metal_lanterns_making_sessions_left, metal_lanterns_making_session_price, constellations_stars_names_missing, constellations_stars_names_percent, morning_snorkeling_trip_total, morning_snorkeling_trip_balance, beaches_sand_samples_missing, beaches_sand_samples_percent, ice_skating_rink_total, ice_skating_rink_player_share, butterflies_photography_kit_missing, butterflies_photography_kit_percent, audio_stories_recording_studio_total, audio_stories_recording_studio_share, mines_elevators_wires_checks_overdue, mines_elevator_wire_check_next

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
    assert palace_courtyards_fountains_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert palace_courtyards_fountains_budget_share(30, 24) == 100
    assert palace_courtyards_fountains_budget_label(10, 24) == "مهيمن"
    assert palace_courtyards_fountains_budget_label(2, 24) == "صغير"
    assert atlas_great_peaks_percent(0, 10) == 100
    assert atlas_great_peaks_percent(0, 0) == 0
    assert atlas_great_peaks_direction(25, 25) == "مطابق"
    assert high_peaks_clarity_level(80) == "جيد"
    assert high_peaks_clarity_level(30) == "ضعيف"
    assert rural_ney_training_day_state(5.5, 1) == "طويل"
    assert rural_ney_training_day_state(2, 0.5) == "قصير جداً"
    assert rural_ney_drill_share(0, 0) == 0
    assert antique_manuscripts_hall_width_dp("عملاقة") == -1
    assert normalize_manuscripts_librarian_code("xy-٩٨٧٦") == "XY9876"
    assert normalize_manuscripts_librarian_code("ABC123") == ""
    assert normalize_manuscripts_librarian_code("AB0123") == ""
    assert is_valid_manuscripts_librarian_code("AB1234")
    assert manuscripts_librarian_code_number("غلط") == -1
    assert high_gardens_wooden_ladder_length_label(200) == "قصير"
    assert high_gardens_wooden_ladder_length_label(240) == "متوازن"
    assert high_gardens_wooden_ladder_length_label(300) == "طويل جداً"
    assert high_gardens_wooden_ladder_length_label(100) == "غير محسوبة"
    assert len(ANDROID_EJ_COMPONENTS) == 24
    assert len(set(ANDROID_EJ_COMPONENTS)) == 24
    from sahl_lang.wave_dy_android import ANDROID_DY_COMPONENTS
    from sahl_lang.wave_dt_android import ANDROID_DT_COMPONENTS
    from sahl_lang.wave_do_android import ANDROID_DO_COMPONENTS
    assert not set(ANDROID_EJ_COMPONENTS) & set(ANDROID_DY_COMPONENTS)
    assert not set(ANDROID_EJ_COMPONENTS) & set(ANDROID_DT_COMPONENTS)
    assert not set(ANDROID_EJ_COMPONENTS) & set(ANDROID_DO_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات EJ", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير ميزانية = رسم_ميزانية_ترميم_نوافير_ساحات_قصرية([["مضخات", 320], ["أنابيب", 240], ["زجاج", 420]],
    دالة(قيم) { ضيف(سجل, "ميزانية") })
اطبع أكبر_بند_ترميم_نوافير_ساحات(ميزانية)["اسم"]
اطبع قيمة_ميزانية_ترميم_نوافير_ساحات(ميزانية)[1]["تراكمي"]
حدث_ميزانية_ترميم_نوافير_ساحات(ميزانية, [["مضخات", 300], ["أنابيب", 260], ["زجاج", 400]])
اطبع أكبر_بند_ترميم_نوافير_ساحات(ميزانية)["نسبة"]
اطبع طول(سجل)
متغير قمم = رسم_هدف_حفظ_أسماء_قمم_الأطلس_الكبرى([["توبقال", 60, 72], ["مكون", 40, 34]])
اطبع أكبر_فرق_قمة_أطلسية(قمم)["اسم"]
اطبع قيمة_هدف_قمم_الأطلس(قمم)[1]["اتجاه"]
متغير صفاء = رسم_مؤشر_صفاء_أجواء_قمم_عالية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_صفاء_أجواء_قمم(صفاء)["مستوى"]
اطبع قيمة_صفاء_أجواء_قمم(صفاء)[1]["تغير_عن_أول"]
متغير عزف = رسم_ساعات_تدريب_عزف_ناي_ريفي([["السبت", 4, 1], ["الأحد", 3.5, 0.5]])
اطبع أعلى_تدريب_عزف_ناي_يوم(عزف)["اسم"]
اطبع قيمة_تدريب_عزف_ناي_يوم(عزف)[0]["حالة"]
متغير عرض = منتقي_عرض_واجهة_قاعة_مخطوطات_عتيقة("عرض القاعة", "مريحة")
اطبع قيمة_عرض_قاعة_مخطوطات(عرض)
اطبع عرض_قاعة_مخطوطات_منتقي(عرض)
عين_عرض_قاعة_مخطوطات(عرض, "مدمجة")
اطبع عرض_قاعة_مخطوطات_منتقي(عرض)
متغير رمز = حقل_رمز_أمين_مكتبة_مخطوطات("رمز الأمين", "1234ab")
اطبع قيمة_رمز_أمين_مكتبة(رمز)
اطبع هل_رمز_أمين_مكتبة_صحيح(رمز)
عين_رمز_أمين_مكتبة(رمز, "9876xy")
اطبع قيمة_رمز_أمين_مكتبة(رمز)
متغير سلم = حقل_طول_سلم_خشبي_حدائق_مرتفعة("طول السلم", 260)
اطبع قيمة_طول_سلم_خشبي(سلم)["وصف"]
اطبع وصف_طول_سلم_خشبي_حقل(سلم)
عين_طول_سلم_خشبي(سلم, 240)
اطبع قيمة_طول_سلم_خشبي(سلم)["باقي"]
""")
    for needle in ("زجاج", "57.1", "41.7", "توبقال", "تحت الهدف",
                   "ممتاز", "36", "السبت", "متوازن", "مريحة", "380",
                   "300", "AB1234", "صح", "XY9876", "طويل", "10"):
        assert needle in out, (needle, out)
check("مفسر: رسوم ومنتقيات وحقول وردود EJ", _interp)


def _interp_cards_boards():
    out = run("""
متغير خط = بطاقة_حصص_تعليم_خط_ثلث_مزخرف("خط ثلث", 14, 5, 1400)
احضر_حصة_خط_ثلث(خط)
اطبع باقي_خط_ثلث_بطاقة(خط)
اطبع قيمة_خط_ثلث(خط)["سعر_حصة"]
متغير عدة = لوحة_تجهيز_عدة_رسم_خرائط_نجوم_شتوية([{"اسم": "مسطرة", "عدد": 4, "جاهز": 3}])
جهز_غرض_خرائط_نجوم(عدة, "مسطرة", 1)
اطبع ناقص_عدة_خرائط_نجوم_لوحة(عدة)
متغير قاعة = بطاقة_استئجار_قاعة_بروفات_خيال_ظل("قاعة بروفات", 4, 90, 2)
اطبع إجمالي_قاعة_بروفات_ظل_بطاقة(قاعة)
اطبع بدل_جاهزية_قاعة_بروفات(قاعة)
متغير رحلة = بطاقة_رحلة_غوص_سطحي_صباحية_هادئة("رحلة غوص", 4, 650, 1000)
اطبع باقي_رحلة_غوص_بطاقة(رحلة)
اطبع قيمة_رحلة_غوص(رحلة)["نسبة_عربون"]
متغير تزلج = بطاقة_حجز_مضمار_تزلج_جليدي_داخلي("تزلج", 8, 120, 3, 80)
اطبع إجمالي_مضمار_تزلج_بطاقة(تزلج)
متغير أسلاك = لوحة_فحص_أسلاك_مصاعد_مناجم_قديمة([["مصعد أ", -4], ["مصعد ب", 18]])
اطبع متأخرات_فحص_أسلاك_مصاعد_لوحة(أسلاك)
بدل_تم_فحص_سلك_مصعد(أسلاك, "مصعد أ")
اطبع متأخرات_فحص_أسلاك_مصاعد_لوحة(أسلاك)
اطبع طول(مكونات_أندرويد_إي_جي())
""")
    lines = [l.strip() for l in out.strip().splitlines()
             if l.strip() and not l.startswith("[")]
    assert lines[-11:] == ["8", "100", "0", "720", "صح", "1600",
                           "38.5", "1200", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات EJ وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_ترميم_نوافير_ساحات_قصرية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_مؤشر_صفاء_أجواء_قمم_عالية([["أ", 120], ["ب", 50]])',
                 "0..100")
    expect_error('متغير س = منتقي_عرض_واجهة_قاعة_مخطوطات_عتيقة("عرض", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_أمين_مكتبة_مخطوطات("رمز", "ABC123")',
                 "AB1234")
    expect_error('متغير س = حقل_طول_سلم_خشبي_حدائق_مرتفعة("سلم", 100)',
                 "180..320")
    expect_error('متغير س = بطاقة_رحلة_غوص_سطحي_صباحية_هادئة("رحلة", 9, 100, 0)',
                 "1..6")
    expect_error('متغير س = لوحة_تجهيز_عدة_رسم_خرائط_نجوم_شتوية([{"اسم": "أ", "عدد": 2, "جاهز": 5}])',
                 "لازم موجب")
check("أخطاء: بيانات EJ غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_صفاء_أجواء_قمم_عالية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_عرض_واجهة_قاعة_مخطوطات_عتيقة("عنوان", "عملاقة") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_أمين_مكتبة_مخطوطات("رمز", "غلط!") } }',
                 "AB1234")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_غوص_سطحي_صباحية_هادئة("رحلة", 9, 650) } }',
                 "1..6")
check("دلالي: حرفيات EJ الخاطئة", _semantic)


def _english():
    out = run("""
متغير budget = palace_courtyards_fountains_restoration_budget_chart([["a", 300], ["b", 100]])
اطبع palace_courtyards_fountains_budget_biggest(budget)["اسم"]
متغير code = manuscripts_librarian_code_input("code", "1234ab")
اطبع manuscripts_librarian_code_value(code)
اطبع normalize_manuscripts_librarian_code("9876xy")
اطبع طول(android_ej_components())
""")
    for needle in ("a", "AB1234", "XY9876", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء EJ المقابلة", _english)


def _codegen():
    code = """
تطبيق "فحص EJ" {
    صفحة "الرئيسية" {
        متغير ميزانية = رسم_ميزانية_ترميم_نوافير_ساحات_قصرية([["أ", 300], ["ب", 100]])
        متغير قمم = رسم_هدف_حفظ_أسماء_قمم_الأطلس_الكبرى([["توبقال", 60, 72]])
        متغير صفاء = رسم_مؤشر_صفاء_أجواء_قمم_عالية([["أ", 54], ["ب", 90]])
        متغير عزف = رسم_ساعات_تدريب_عزف_ناي_ريفي([["السبت", 4, 1]])
        متغير عرض = منتقي_عرض_واجهة_قاعة_مخطوطات_عتيقة("عرض", "مريحة")
        متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_تين_صيفي("استدارة", "مستديرة")
        متغير حشوة = منتقي_حشوة_قائمة_معرض_أختام_شمعية_نادرة("حشوة", "مريحة")
        متغير أيقونة = منتقي_حجم_أيقونة_لوحة_محطة_قطارات_جبلية("أيقونة", "كبير")
        متغير رمز = حقل_رمز_أمين_مكتبة_مخطوطات("رمز", "AB1234")
        متغير سلم = حقل_طول_سلم_خشبي_حدائق_مرتفعة("سلم", 260)
        متغير خط = بطاقة_حصص_تعليم_خط_ثلث_مزخرف("خط", 14, 5, 1400)
        متغير عدة = لوحة_تجهيز_عدة_رسم_خرائط_نجوم_شتوية([["مسطرة", 4, 3]])
        متغير قاعة = بطاقة_استئجار_قاعة_بروفات_خيال_ظل("قاعة", 4, 90, 2)
        متغير أزرار = لوحة_تنظيم_أرفف_أزرار_عتيقة_ملونة([["أرفف", 6, 4]])
        متغير شموع = بطاقة_ورش_صناعة_شموع_عطرية_طبيعية("شموع", 18, 7, 1800)
        متغير توابل = لوحة_جرد_سلال_توابل_سوق_قديم([["سلال", 6, 5]])
        متغير فوانيس = بطاقة_ورش_صناعة_فوانيس_معدنية_يدوية("فوانيس", 22, 4, 2200)
        متغير كوكبات = لوحة_متابعة_حفظ_أسماء_نجوم_كوكبات_شمالية([["أسماء", 32, 21]])
        متغير رحلة = بطاقة_رحلة_غوص_سطحي_صباحية_هادئة("رحلة", 4, 650, 1000)
        متغير رمال = لوحة_ترتيب_عينات_رمال_شواطئ_بعيدة([["عينات", 48, 36]])
        متغير تزلج = بطاقة_حجز_مضمار_تزلج_جليدي_داخلي("تزلج", 8, 120, 3, 80)
        متغير فراشات = لوحة_تجهيز_عدة_تصوير_فراشات_ملونة_نهارية([["عدة", 8, 6]])
        متغير حكايات = بطاقة_حجز_استوديو_تسجيل_حكايات_صوتية("حكايات", 3, 300, 2)
        متغير أسلاك = لوحة_فحص_أسلاك_مصاعد_مناجم_قديمة([["مصعد", -4]])
        اطبع(قيمة_تدريب_عزف_ناي_يوم(عزف))
        اطبع(نظف_رمز_أمين_مكتبة("AB1234"))
        اطبع(طول(مكونات_أندرويد_إي_جي()))
    }
}
"""
    java, _app, _perms = transpile(code)
    for needle in ("SahlWaveEJ.palaceCourtyardsFountainsRestorationBudgetChart(", "SahlWaveEJ.atlasGreatPeaksNamesGoalChart(", "SahlWaveEJ.highPeaksAirClarityChart(", "SahlWaveEJ.nubianFolkloreDanceTrainingChart(", "SahlWaveEJ.antiqueManuscriptsHallFacadeWidthPicker(", "SahlWaveEJ.summerFigsFestivalCardRadiusPicker(", "SahlWaveEJ.rareWaxSealsGalleryListPaddingPicker(", "SahlWaveEJ.mountainTrainsStationPanelIconSizePicker(", "SahlWaveEJ.manuscriptsLibrarianCodeInput(", "SahlWaveEJ.highGardensWoodenLadderLengthInput(", "SahlWaveEJ.ornateThuluthCalligraphyLessonsCard(", "SahlWaveEJ.winterStarsMapsKitBoard(", "SahlWaveEJ.shadowPlayRehearsalsHallCard(", "SahlWaveEJ.colorfulAntiqueButtonsShelvesBoard(", "SahlWaveEJ.naturalScentedCandlesWorkshopsCard(", "SahlWaveEJ.oldMarketSpicesBasketsBoard(", "SahlWaveEJ.handmadeMetalLanternsWorkshopsCard(", "SahlWaveEJ.northernConstellationsStarsNamesBoard(", "SahlWaveEJ.calmMorningSnorkelingTripCard(", "SahlWaveEJ.distantBeachesSandSamplesBoard(", "SahlWaveEJ.indoorIceSkatingRinkCard(", "SahlWaveEJ.colorfulDayButterfliesPhotographyKitBoard(", "SahlWaveEJ.audioStoriesRecordingStudioCard(", "SahlWaveEJ.oldMinesElevatorsWiresCheckBoard(",
                   "SahlWaveEJ.ruralNeyTrainingValue(",
                   "SahlWaveEJ.normalizeCoastalLighthouseKeeperCode(",
                   "import com.sahl.runtime.SahlWaveEJ;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة EJ", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-ej-studio")
    for rel in ("sahl.json", "src/main.sahl",
                "src/screens/home.sahl",
                "src/screens/charts.sahl",
                "src/screens/forms.sahl",
                "src/screens/life.sahl",
                "src/screens/market.sahl",
                "assets/images/gallery-dunes.jpg",
                "assets/images/gallery-mountain.jpg",
                "assets/images/gallery-city.jpg",
                "assets/fonts/noto-arabic.ttf",
                "assets/fonts/noto-arabic-semibold.ttf",
                "assets/lottie/success.json",
                "tests/smoke.sahl"):
        assert os.path.exists(os.path.join(base, rel)), rel
    src = ""
    for dirpath, _dirs, files in os.walk(
            os.path.join(base, "src")):
        for name in files:
            if name.endswith(".sahl"):
                with open(os.path.join(dirpath, name),
                          encoding="utf-8") as fh:
                    src += fh.read()
    for comp in ANDROID_EJ_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال EJ: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_إي_جي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_ترميم_نوافير_ساحات([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_ترميم_نوافير_ساحات(6, 24)))
    ضيف(أجزاء, وصف_بند_ترميم_نوافير_ساحات(7, 24))
    ضيف(أجزاء, نص(فرق_قمم_الأطلس(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_قمة_أطلسية(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_قمة_أطلسية(40, 34))
    ضيف(أجزاء, نص(تغير_صفاء_أجواء_قمم(54, 90)))
    ضيف(أجزاء, مستوى_صفاء_أجواء_قمم(92))
    ضيف(أجزاء, نص(متوسط_صفاء_أجواء_قمم([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_تدريب_عزف_ناي_يوم(4, 1)))
    ضيف(أجزاء, نص(حصة_تدريب_عزف_ناي(4, 1)))
    ضيف(أجزاء, حالة_تدريب_عزف_ناي_يوم(4, 1))
    ضيف(أجزاء, نص(عرض_قاعة_مخطوطات_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_مهرجان_تين_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_قائمة_معرض_أختام_شمعية_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_لوحة_محطة_قطارات_قيمة("كبير")))
    ضيف(أجزاء, نص(نظف_رمز_أمين_مكتبة("1234ab")))
    ضيف(أجزاء, هل_رمز_أمين_مكتبة_شكلي("AB1234"))
    ضيف(أجزاء, نص(رقم_رمز_أمين_مكتبة("XY9876")))
    ضيف(أجزاء, وصف_طول_سلم_خشبي(260))
    ضيف(أجزاء, نص(باقي_عن_مرجع_سلم_خشبي(260)))
    ضيف(أجزاء, نص(خط_ثلث_باقية(14, 5)))
    ضيف(أجزاء, نص(سعر_خط_ثلث(1400, 14)))
    ضيف(أجزاء, نص(عدة_خرائط_نجوم_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_عدة_خرائط_نجوم([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_قاعة_بروفات_ظل(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_قاعة_بروفات_ظل(4, 90, 2)))
    ضيف(أجزاء, نص(أرفف_أزرار_عتيقة_ناقصة([{"أرفف": 6, "مرتبة": 4}, {"أرفف": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_أرفف_أزرار_عتيقة([{"أرفف": 6, "مرتبة": 3}, {"أرفف": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(شموع_عطرية_باقية(18, 7)))
    ضيف(أجزاء, نص(سعر_شموع_عطرية(1800, 18)))
    ضيف(أجزاء, نص(سلال_توابل_سوق_ناقصة([{"سلال": 6, "متوفر": 5}, {"سلال": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_سلال_توابل_سوق([{"سلال": 6, "متوفر": 3}, {"سلال": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(فوانيس_معدنية_باقية(22, 4)))
    ضيف(أجزاء, نص(سعر_فوانيس_معدنية(2200, 22)))
    ضيف(أجزاء, نص(أسماء_نجوم_كوكبات_ناقصة([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_أسماء_نجوم_كوكبات([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_غوص(4, 650)))
    ضيف(أجزاء, نص(باقي_حساب_رحلة_غوص(4, 650, 1000)))
    ضيف(أجزاء, نص(عينات_رمال_شواطئ_ناقصة([{"عينات": 48, "مرتبة": 36}, {"عينات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_عينات_رمال_شواطئ([{"عينات": 48, "مرتبة": 24}, {"عينات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_مضمار_تزلج(8, 120, 3, 80)))
    ضيف(أجزاء, نص(نصيب_متزلج_جليد(8, 120, 3, 80)))
    ضيف(أجزاء, نص(عدة_تصوير_فراشات_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_عدة_تصوير_فراشات([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_استوديو_حكايات_صوتية(3, 300, 2)))
    ضيف(أجزاء, نص(نصيب_استوديو_حكايات_صوتية(3, 300, 2)))
    ضيف(أجزاء, نص(فحوص_أسلاك_مصاعد_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_سلك_مصعد([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_إي_جي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = '14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§5§80§متوازن§380§22§18§26§AB1234§صح§9876§طويل§-10§9§100§3§83.3§720§360§4§70§11§100§1§85§18§100§26§71.4§2600§1600§19§65.7§1200§150§2§80§1800§900§1§-4§24'


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_إي_جي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_إي_جي",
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
        print("  ✓ تطابق Java فعلي: دوال EJ النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
