#!/usr/bin/env python3
# اختبارات موجة ED (أندرويد وتصميم): 24 مكوناً جديداً.
# حدود: المفسر حالة ومعاينة؛ الرسم والصور في APK، والبيانات
# المعطاة مش خدمات حقيقية ولا قياس فعلي ولا تتبع تدريب،
# ورمز حارس المنارة تنسيق شكلي، وطول العصا يدوي.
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
from sahl_lang.wave_ed_android import ANDROID_ED_COMPONENTS, village_clock_tower_budget_total, village_clock_tower_budget_share, village_clock_tower_budget_label, africa_great_lakes_diff, africa_great_lakes_percent, africa_great_lakes_direction, rocky_bays_clarity_gain, rocky_bays_clarity_level, rocky_bays_clarity_average, nubian_dance_training_day_total, nubian_dance_drill_share, nubian_dance_training_day_state, old_wooden_toys_museum_width_dp, oasis_dates_festival_card_radius_dp, rare_nautical_maps_library_padding_dp, stone_lighthouse_panel_icon_size_dp, normalize_coastal_lighthouse_keeper_code, is_valid_coastal_lighthouse_keeper_code, coastal_lighthouse_keeper_code_number, narrow_canal_boat_pole_length_label, narrow_canal_boat_pole_length_left, ebony_carving_sessions_left, ebony_carving_session_price, planets_conjunction_kit_missing, planets_conjunction_kit_percent, paper_puppets_theatre_total, paper_puppets_theatre_share, postage_stamps_drawers_missing, postage_stamps_drawers_percent, fayoum_pottery_sessions_left, fayoum_pottery_session_price, mountain_herbs_boxes_missing, mountain_herbs_boxes_percent, silk_carpet_weaving_sessions_left, silk_carpet_weaving_session_price, island_volcanoes_names_missing, island_volcanoes_names_percent, coastal_glider_trip_total, coastal_glider_trip_balance, sea_shells_samples_missing, sea_shells_samples_percent, croquet_court_total, croquet_court_player_share, faint_comets_kit_missing, faint_comets_kit_percent, cartoon_dubbing_studio_total, cartoon_dubbing_studio_share, harbor_crane_ropes_checks_overdue, harbor_crane_rope_check_next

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
    assert village_clock_tower_budget_total([["أ", 7.5], ["ب", 6.25]]) == 13.8
    assert village_clock_tower_budget_share(30, 24) == 100
    assert village_clock_tower_budget_label(10, 24) == "مهيمن"
    assert village_clock_tower_budget_label(2, 24) == "صغير"
    assert africa_great_lakes_percent(0, 10) == 100
    assert africa_great_lakes_percent(0, 0) == 0
    assert africa_great_lakes_direction(25, 25) == "مطابق"
    assert rocky_bays_clarity_level(80) == "جيد"
    assert rocky_bays_clarity_level(30) == "ضعيف"
    assert nubian_dance_training_day_state(5.5, 1) == "طويل"
    assert nubian_dance_training_day_state(2, 0.5) == "قصير جداً"
    assert nubian_dance_drill_share(0, 0) == 0
    assert old_wooden_toys_museum_width_dp("عملاقة") == -1
    assert normalize_coastal_lighthouse_keeper_code("xy-٩٨٧٦") == "XY9876"
    assert normalize_coastal_lighthouse_keeper_code("ABC123") == ""
    assert normalize_coastal_lighthouse_keeper_code("AB0123") == ""
    assert is_valid_coastal_lighthouse_keeper_code("AB1234")
    assert coastal_lighthouse_keeper_code_number("غلط") == -1
    assert narrow_canal_boat_pole_length_label(200) == "قصير"
    assert narrow_canal_boat_pole_length_label(240) == "متوازن"
    assert narrow_canal_boat_pole_length_label(300) == "طويل جداً"
    assert narrow_canal_boat_pole_length_label(100) == "غير محسوبة"
    assert len(ANDROID_ED_COMPONENTS) == 24
    assert len(set(ANDROID_ED_COMPONENTS)) == 24
    from sahl_lang.wave_dy_android import ANDROID_DY_COMPONENTS
    from sahl_lang.wave_dt_android import ANDROID_DT_COMPONENTS
    from sahl_lang.wave_do_android import ANDROID_DO_COMPONENTS
    assert not set(ANDROID_ED_COMPONENTS) & set(ANDROID_DY_COMPONENTS)
    assert not set(ANDROID_ED_COMPONENTS) & set(ANDROID_DT_COMPONENTS)
    assert not set(ANDROID_ED_COMPONENTS) & set(ANDROID_DO_COMPONENTS)
check("نقية: رسوم ومنتقيات وحقول وبطاقات ولوحات ED", _pure)


def _interp():
    out = run("""
متغير سجل = []
متغير ميزانية = رسم_ميزانية_ترميم_ساعات_برج_قروية([["عقارب", 320], ["تروس", 240], ["زجاج", 420]],
    دالة(قيم) { ضيف(سجل, "ميزانية") })
اطبع أكبر_بند_ترميم_ساعات_برج(ميزانية)["اسم"]
اطبع قيمة_ميزانية_ترميم_ساعات_برج(ميزانية)[1]["تراكمي"]
حدث_ميزانية_ترميم_ساعات_برج(ميزانية, [["عقارب", 300], ["تروس", 260], ["زجاج", 400]])
اطبع أكبر_بند_ترميم_ساعات_برج(ميزانية)["نسبة"]
اطبع طول(سجل)
متغير بحيرات = رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى([["فيكتوريا", 60, 72], ["تنجانيقا", 40, 34]])
اطبع أكبر_فرق_بحيرة_أفريقية(بحيرات)["اسم"]
اطبع قيمة_هدف_بحيرات_أفريقيا(بحيرات)[1]["اتجاه"]
متغير وضوح = رسم_مؤشر_وضوح_مياه_خلجان_صخرية([["أولى", 54], ["أخيرة", 90]])
اطبع أعلى_وضوح_مياه_خلجان(وضوح)["مستوى"]
اطبع قيمة_وضوح_مياه_خلجان(وضوح)[1]["تغير_عن_أول"]
متغير رقص = رسم_ساعات_تدريب_رقص_فلكلوري_نوبي([["السبت", 4, 1], ["الأحد", 3.5, 0.5]])
اطبع أعلى_تدريب_رقص_نوبي_يوم(رقص)["اسم"]
اطبع قيمة_تدريب_رقص_نوبي_يوم(رقص)[0]["حالة"]
متغير عرض = منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة("عرض المتحف", "مريحة")
اطبع قيمة_عرض_متحف_ألعاب_خشبية(عرض)
اطبع عرض_متحف_ألعاب_خشبية_منتقي(عرض)
عين_عرض_متحف_ألعاب_خشبية(عرض, "مدمجة")
اطبع عرض_متحف_ألعاب_خشبية_منتقي(عرض)
متغير رمز = حقل_رمز_حارس_منارة_ساحلية("رمز الحارس", "1234ab")
اطبع قيمة_رمز_حارس_منارة(رمز)
اطبع هل_رمز_حارس_منارة_صحيح(رمز)
عين_رمز_حارس_منارة(رمز, "9876xy")
اطبع قيمة_رمز_حارس_منارة(رمز)
متغير عصا = حقل_طول_عصا_دفع_قارب_قنوات_ضيقة("طول العصا", 260)
اطبع قيمة_طول_عصا_دفع_قارب(عصا)["وصف"]
اطبع وصف_طول_عصا_دفع_قارب_حقل(عصا)
عين_طول_عصا_دفع_قارب(عصا, 240)
اطبع قيمة_طول_عصا_دفع_قارب(عصا)["باقي"]
""")
    for needle in ("زجاج", "57.1", "41.7", "فيكتوريا", "تحت الهدف",
                   "ممتاز", "36", "السبت", "متوازن", "مريحة", "380",
                   "300", "AB1234", "صح", "XY9876", "طويل", "10"):
        assert needle in out, (needle, out)
check("مفسر: رسوم ومنتقيات وحقول وردود ED", _interp)


def _interp_cards_boards():
    out = run("""
متغير نحت = بطاقة_حصص_تعليم_نحت_خشب_أبنوسي("نحت أبنوسي", 14, 5, 1400)
احضر_حصة_نحت_أبنوسي(نحت)
اطبع باقي_نحت_أبنوسي_بطاقة(نحت)
اطبع قيمة_نحت_أبنوسي(نحت)["سعر_حصة"]
متغير عدة = لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية([{"اسم": "منظار", "عدد": 4, "جاهز": 3}])
جهز_غرض_اقتران_كواكب(عدة, "منظار", 1)
اطبع ناقص_عدة_اقتران_كواكب_لوحة(عدة)
متغير مسرح = بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة("مسرح عرائس", 4, 90, 2)
اطبع إجمالي_مسرح_عرائس_ورقية_بطاقة(مسرح)
اطبع بدل_جاهزية_مسرح_عرائس(مسرح)
متغير رحلة = بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية("رحلة شراعية", 4, 650, 1000)
اطبع باقي_رحلة_شراعية_بطاقة(رحلة)
اطبع قيمة_رحلة_شراعية(رحلة)["نسبة_عربون"]
متغير كروكيه = بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ("كروكيه", 8, 120, 3, 80)
اطبع إجمالي_ملعب_كروكيه_بطاقة(كروكيه)
متغير حبال = لوحة_فحص_حبال_رافعات_موانئ_صغيرة([["رافعة أ", -4], ["رافعة ب", 18]])
اطبع متأخرات_فحص_حبال_رافعات_لوحة(حبال)
بدل_تم_فحص_حبل_رافعة(حبال, "رافعة أ")
اطبع متأخرات_فحص_حبال_رافعات_لوحة(حبال)
اطبع طول(مكونات_أندرويد_إي_دي())
""")
    lines = [l.strip() for l in out.strip().splitlines()
             if l.strip() and not l.startswith("[")]
    assert lines[-11:] == ["8", "100", "0", "720", "صح", "1600",
                           "38.5", "1200", "1", "0", "24"], lines
check("مفسر: بطاقات ولوحات ED وإجراءاتها", _interp_cards_boards)


def _errors():
    expect_error('متغير س = رسم_ميزانية_ترميم_ساعات_برج_قروية([["أ", 0], ["ب", 0]])',
                 "إجمالي موجب")
    expect_error('متغير س = رسم_مؤشر_وضوح_مياه_خلجان_صخرية([["أ", 120], ["ب", 50]])',
                 "0..100")
    expect_error('متغير س = منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة("عرض", "عملاقة")',
                 "اختيار مش معروف")
    expect_error('متغير س = حقل_رمز_حارس_منارة_ساحلية("رمز", "ABC123")',
                 "AB1234")
    expect_error('متغير س = حقل_طول_عصا_دفع_قارب_قنوات_ضيقة("عصا", 100)',
                 "180..320")
    expect_error('متغير س = بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية("رحلة", 9, 100, 0)',
                 "1..6")
    expect_error('متغير س = لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية([{"اسم": "أ", "عدد": 2, "جاهز": 5}])',
                 "لازم موجب")
check("أخطاء: بيانات ED غير صالحة", _errors)


def _semantic():
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = رسم_مؤشر_وضوح_مياه_خلجان_صخرية([["أ", 40], ["ب", 120]]) } }',
                 "0..100")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة("عنوان", "عملاقة") } }',
                 "اختيار مش معروف")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = حقل_رمز_حارس_منارة_ساحلية("رمز", "غلط!") } }',
                 "AB1234")
    expect_error('تطبيق "س" { صفحة "ر" { متغير س = بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية("رحلة", 9, 650) } }',
                 "1..6")
check("دلالي: حرفيات ED الخاطئة", _semantic)


def _english():
    out = run("""
متغير budget = village_clock_tower_restoration_budget_chart([["a", 300], ["b", 100]])
اطبع village_clock_tower_budget_biggest(budget)["اسم"]
متغير code = coastal_lighthouse_keeper_code_input("code", "1234ab")
اطبع coastal_lighthouse_keeper_code_value(code)
اطبع normalize_coastal_lighthouse_keeper_code("9876xy")
اطبع طول(android_ed_components())
""")
    for needle in ("a", "AB1234", "XY9876", "24"):
        assert needle in out, (needle, out)
check("إنجليزي: أسماء ED المقابلة", _english)


def _codegen():
    code = """
تطبيق "فحص ED" {
    صفحة "الرئيسية" {
        متغير ميزانية = رسم_ميزانية_ترميم_ساعات_برج_قروية([["أ", 300], ["ب", 100]])
        متغير بحيرات = رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى([["فيكتوريا", 60, 72]])
        متغير وضوح = رسم_مؤشر_وضوح_مياه_خلجان_صخرية([["أ", 54], ["ب", 90]])
        متغير رقص = رسم_ساعات_تدريب_رقص_فلكلوري_نوبي([["السبت", 4, 1]])
        متغير عرض = منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة("عرض", "مريحة")
        متغير استدارة = منتقي_استدارة_بطاقة_مهرجان_تمر_واحات("استدارة", "مستديرة")
        متغير حشوة = منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة("حشوة", "مريحة")
        متغير أيقونة = منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية("أيقونة", "كبير")
        متغير رمز = حقل_رمز_حارس_منارة_ساحلية("رمز", "AB1234")
        متغير عصا = حقل_طول_عصا_دفع_قارب_قنوات_ضيقة("عصا", 260)
        متغير نحت = بطاقة_حصص_تعليم_نحت_خشب_أبنوسي("نحت", 14, 5, 1400)
        متغير عدة = لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية([["منظار", 4, 3]])
        متغير مسرح = بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة("مسرح", 4, 90, 2)
        متغير طوابع = لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية([["أدراج", 6, 4]])
        متغير فخار = بطاقة_ورش_صناعة_فخار_فيومي("فخار", 18, 7, 1800)
        متغير أعشاب = لوحة_جرد_صناديق_أعشاب_طبية_جبلية([["صناديق", 6, 5]])
        متغير سجاد = بطاقة_ورش_نسج_سجاد_حريري_يدوي("سجاد", 22, 4, 2200)
        متغير براكين = لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية([["أسماء", 32, 21]])
        متغير رحلة = بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية("رحلة", 4, 650, 1000)
        متغير أصداف = لوحة_ترتيب_عينات_أصداف_بحرية_ملونة([["عينات", 48, 36]])
        متغير كروكيه = بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ("كروكيه", 8, 120, 3, 80)
        متغير مذنبات = لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة([["عدة", 8, 6]])
        متغير دوبلاج = بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة("دوبلاج", 3, 300, 2)
        متغير حبال = لوحة_فحص_حبال_رافعات_موانئ_صغيرة([["رافعة", -4]])
        اطبع(قيمة_تدريب_رقص_نوبي_يوم(رقص))
        اطبع(نظف_رمز_حارس_منارة("AB1234"))
        اطبع(طول(مكونات_أندرويد_إي_دي()))
    }
}
"""
    java, _app, _perms = transpile(code)
    for needle in ("SahlWaveED.villageClockTowerRestorationBudgetChart(", "SahlWaveED.africaGreatLakesNamesGoalChart(", "SahlWaveED.rockyBaysWaterClarityChart(", "SahlWaveED.nubianFolkloreDanceTrainingChart(", "SahlWaveED.oldWoodenToysMuseumFacadeWidthPicker(", "SahlWaveED.oasisDatesFestivalCardRadiusPicker(", "SahlWaveED.rareNauticalMapsLibraryListPaddingPicker(", "SahlWaveED.stoneCoastalLighthousePanelIconSizePicker(", "SahlWaveED.coastalLighthouseKeeperCodeInput(", "SahlWaveED.narrowCanalBoatPoleLengthInput(", "SahlWaveED.ebonyWoodCarvingLessonsCard(", "SahlWaveED.dawnPlanetsConjunctionKitBoard(", "SahlWaveED.colorfulPaperPuppetsTheatreCard(", "SahlWaveED.commemorativePostageStampsDrawersBoard(", "SahlWaveED.fayoumPotteryMakingWorkshopsCard(", "SahlWaveED.mountainMedicinalHerbsBoxesBoard(", "SahlWaveED.handmadeSilkCarpetWeavingWorkshopsCard(", "SahlWaveED.remoteIslandVolcanoesNamesBoard(", "SahlWaveED.coastalLightGliderTripCard(", "SahlWaveED.colorfulSeaShellsSamplesBoard(", "SahlWaveED.quietGrassCroquetCourtCard(", "SahlWaveED.faintDistantCometsTrackingKitBoard(", "SahlWaveED.cartoonDubbingStudioCard(", "SahlWaveED.smallHarborsCraneRopesCheckBoard(",
                   "SahlWaveED.nubianDanceTrainingValue(",
                   "SahlWaveED.normalizeCoastalLighthouseKeeperCode(",
                   "import com.sahl.runtime.SahlWaveED;"):
        assert needle in java, needle
check("توليد Java: حاويات وأسماء موجة ED", _codegen)


def _example():
    base = os.path.join(root, "examples", "wave-ed-studio")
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
    for comp in ANDROID_ED_COMPONENTS:
        assert comp in src, comp
    with open(os.path.join(base, "src", "main.sahl"),
              encoding="utf-8") as fh:
        main = fh.read()
    assert main.count('صفحة "') == 5, main.count('صفحة "')
check("مثال ED: شجرة كاملة وكل المكونات مستخدمة", _example)


PARITY = """
استورد نصوص
دالة فحص_موجة_إي_دي() {
    متغير أجزاء = []
    ضيف(أجزاء, نص(إجمالي_ميزانية_ترميم_ساعات_برج([["مترو", 8], ["تاكسي", 6]])))
    ضيف(أجزاء, نص(حصة_بند_ترميم_ساعات_برج(6, 24)))
    ضيف(أجزاء, وصف_بند_ترميم_ساعات_برج(7, 24))
    ضيف(أجزاء, نص(فرق_بحيرات_أفريقيا(60, 72)))
    ضيف(أجزاء, نص(نسبة_انحراف_بحيرة_أفريقية(60, 72)))
    ضيف(أجزاء, اتجاه_انحراف_بحيرة_أفريقية(40, 34))
    ضيف(أجزاء, نص(تغير_وضوح_مياه_خلجان(54, 90)))
    ضيف(أجزاء, مستوى_وضوح_مياه_خلجان(92))
    ضيف(أجزاء, نص(متوسط_وضوح_مياه_خلجان([["أ", 40], ["ب", 80]])))
    ضيف(أجزاء, نص(مجموع_تدريب_رقص_نوبي_يوم(4, 1)))
    ضيف(أجزاء, نص(حصة_تدريب_رقص_نوبي(4, 1)))
    ضيف(أجزاء, حالة_تدريب_رقص_نوبي_يوم(4, 1))
    ضيف(أجزاء, نص(عرض_متحف_ألعاب_خشبية_قيمة("مريحة")))
    ضيف(أجزاء, نص(استدارة_بطاقة_مهرجان_تمر_قيمة("مستديرة")))
    ضيف(أجزاء, نص(حشوة_قائمة_مكتبة_خرائط_بحرية_قيمة("مريحة")))
    ضيف(أجزاء, نص(حجم_أيقونة_لوحة_منارة_حجرية_قيمة("كبير")))
    ضيف(أجزاء, نص(نظف_رمز_حارس_منارة("1234ab")))
    ضيف(أجزاء, هل_رمز_حارس_منارة_شكلي("AB1234"))
    ضيف(أجزاء, نص(رقم_رمز_حارس_منارة("XY9876")))
    ضيف(أجزاء, وصف_طول_عصا_دفع_قارب(260))
    ضيف(أجزاء, نص(باقي_عن_مرجع_عصا_دفع_قارب(260)))
    ضيف(أجزاء, نص(نحت_أبنوسي_باقية(14, 5)))
    ضيف(أجزاء, نص(سعر_نحت_أبنوسي(1400, 14)))
    ضيف(أجزاء, نص(عدة_اقتران_كواكب_ناقصة([{"عدد": 10, "جاهز": 8}, {"عدد": 6, "جاهز": 5}])))
    ضيف(أجزاء, نص(نسبة_عدة_اقتران_كواكب([{"عدد": 10, "جاهز": 8}, {"عدد": 2, "جاهز": 2}])))
    ضيف(أجزاء, نص(إجمالي_مسرح_عرائس_ورقية(4, 90, 2)))
    ضيف(أجزاء, نص(نصيب_مسرح_عرائس_ورقية(4, 90, 2)))
    ضيف(أجزاء, نص(أدراج_طوابع_بريدية_ناقصة([{"أدراج": 6, "مرتبة": 4}, {"أدراج": 4, "مرتبة": 2}])))
    ضيف(أجزاء, نص(نسبة_أدراج_طوابع_بريدية([{"أدراج": 6, "مرتبة": 3}, {"أدراج": 4, "مرتبة": 4}])))
    ضيف(أجزاء, نص(فخار_فيومي_باقية(18, 7)))
    ضيف(أجزاء, نص(سعر_فخار_فيومي(1800, 18)))
    ضيف(أجزاء, نص(صناديق_أعشاب_جبلية_ناقصة([{"صناديق": 6, "متوفر": 5}, {"صناديق": 8, "متوفر": 8}])))
    ضيف(أجزاء, نص(نسبة_صناديق_أعشاب_جبلية([{"صناديق": 6, "متوفر": 3}, {"صناديق": 14, "متوفر": 14}])))
    ضيف(أجزاء, نص(سجاد_حريري_باقية(22, 4)))
    ضيف(أجزاء, نص(سعر_سجاد_حريري(2200, 22)))
    ضيف(أجزاء, نص(أسماء_براكين_جزر_ناقصة([{"أسماء": 32, "حفظت": 21}, {"أسماء": 24, "حفظت": 9}])))
    ضيف(أجزاء, نص(نسبة_أسماء_براكين_جزر([{"أسماء": 32, "حفظت": 16}, {"أسماء": 24, "حفظت": 24}])))
    ضيف(أجزاء, نص(إجمالي_رحلة_شراعية(4, 650)))
    ضيف(أجزاء, نص(باقي_حساب_رحلة_شراعية(4, 650, 1000)))
    ضيف(أجزاء, نص(عينات_أصداف_بحرية_ناقصة([{"عينات": 48, "مرتبة": 36}, {"عينات": 22, "مرتبة": 15}])))
    ضيف(أجزاء, نص(نسبة_عينات_أصداف_بحرية([{"عينات": 48, "مرتبة": 24}, {"عينات": 22, "مرتبة": 22}])))
    ضيف(أجزاء, نص(إجمالي_ملعب_كروكيه(8, 120, 3, 80)))
    ضيف(أجزاء, نص(نصيب_لاعب_كروكيه(8, 120, 3, 80)))
    ضيف(أجزاء, نص(عدة_تتبع_مذنبات_ناقصة([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(نسبة_عدة_تتبع_مذنبات([{"عدد": 2, "جاهز": 2}, {"عدد": 8, "جاهز": 6}])))
    ضيف(أجزاء, نص(إجمالي_استوديو_دوبلاج_رسوم(3, 300, 2)))
    ضيف(أجزاء, نص(نصيب_استوديو_دوبلاج_رسوم(3, 300, 2)))
    ضيف(أجزاء, نص(فحوص_حبال_رافعات_متأخرة([{"أيام_باقية": -4}, {"أيام_باقية": 18, "تم": صح}])))
    ضيف(أجزاء, نص(أقرب_فحص_حبل_رافعة([{"أيام_باقية": -4}, {"أيام_باقية": 18}])))
    ضيف(أجزاء, نص(طول(مكونات_أندرويد_إي_دي())))
    رجع وصل(أجزاء, "§")
}
"""
EXPECTED = '14§25§كبير§12§20§تحت الهدف§36§ممتاز§60§5§80§متوازن§380§22§18§26§AB1234§صح§9876§طويل§-10§9§100§3§83.3§720§360§4§70§11§100§1§85§18§100§26§71.4§2600§1600§19§65.7§1200§150§2§80§1800§900§1§-4§24'


def _parity_interp():
    out = run(PARITY + "\nاطبع فحص_موجة_إي_دي()")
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
        m = re.search(r"private Object (v_\w+)\(\) \{ // فحص_موجة_إي_دي",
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
        print("  ✓ تطابق Java فعلي: دوال ED النقية على JVM")
    except Exception as e:
        failed += 1
        print(f"  ✗ تطابق Java فعلي: {e}")
else:
    print("  - تخطي تطابق Java: الأدوات مش موجودة")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
