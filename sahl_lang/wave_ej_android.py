"""موجة EJ — أندرويد وتصميم: 24 مكوناً جديداً (4 رسوم Canvas،
4 منتقيات تصميم، حقلان، 7 بطاقات و7 لوحات زجاجية) بمواضيع
جديدة: نوافير ساحات قصرية وقمم الأطلس وصفاء أجواء قمم وعزف
ناي ريفي وقاعة مخطوطات ومهرجان تين وأختام شمعية ومحطة قطارات
وأمين مكتبة وسلم خشبي وخط ثلث وخرائط نجوم شتوية وبروفات
خيال ظل وأزرار عتيقة وشموع عطرية وتوابل سوق وفوانيس معدنية
ونجوم كوكبات وغوص سطحي ورمال شواطئ وتزلج جليدي وفراشات
ملونة وحكايات صوتية وأسلاك مصاعد مناجم.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveEJ.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول — بيحتفظ
بحالة المكون وبينادي الرد عند التغيير وبيطبع سطر معاينة؛ الرسم
واللمس والصور الحقيقية في APK بس. البطاقات واللوحات حالة وردود
من بيانات معطاة، مش حجز ولا تأجير ولا فحص ولا خدمة حقيقية،
ومؤشر صفاء الأجواء وساعات التدريب أرقام معطاة مش قياس فعلي ولا
تتبع تدريب. المنتقيات قيم dp معلنة تطبقها على مكوناتك، ورمز
أمين المكتبة تنسيق شكلي AB1234 مش عضوية ولا تحقق من جهة، وطول
سلم خشبي رقم مدخل يدوياً بالسنتيمتر ومرجع معلن 250 سم
للمقارنة بس. الزجاج تدرج شفاف بلمعة وحدود، والضبابية الخلفية
الحقيقية في زجاج_سائل (موجة 13) على API 31+.
لم يتم اختبار هذه الموجة على هاتف Galaxy A72 الحقيقي؛ الإثبات
بناء APK واختبارات مفسر وتطابق Java على JVM فقط.
"""
import copy
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_EJ_ARITY", "WAVE_EJ_CONTAINER", "check_wave_ej",
           "make_wave_ej_builtins", "ANDROID_EJ_COMPONENTS",
           "validate_wave_ej"] + ['palace_courtyards_fountains_budget_total', 'palace_courtyards_fountains_budget_share', 'palace_courtyards_fountains_budget_label', 'atlas_great_peaks_diff', 'atlas_great_peaks_percent', 'atlas_great_peaks_direction', 'high_peaks_clarity_gain', 'high_peaks_clarity_level', 'high_peaks_clarity_average', 'rural_ney_training_day_total', 'rural_ney_drill_share', 'rural_ney_training_day_state', 'antique_manuscripts_hall_width_dp', 'summer_figs_festival_card_radius_dp', 'rare_wax_seals_gallery_padding_dp', 'mountain_trains_station_icon_size_dp', 'normalize_manuscripts_librarian_code', 'is_valid_manuscripts_librarian_code', 'manuscripts_librarian_code_number', 'high_gardens_wooden_ladder_length_label', 'high_gardens_wooden_ladder_length_left', 'thuluth_calligraphy_sessions_left', 'thuluth_calligraphy_session_price', 'winter_stars_kit_missing', 'winter_stars_kit_percent', 'shadow_rehearsals_hall_total', 'shadow_rehearsals_hall_share', 'antique_buttons_shelves_missing', 'antique_buttons_shelves_percent', 'scented_candles_sessions_left', 'scented_candles_session_price', 'market_spices_baskets_missing', 'market_spices_baskets_percent', 'metal_lanterns_making_sessions_left', 'metal_lanterns_making_session_price', 'constellations_stars_names_missing', 'constellations_stars_names_percent', 'morning_snorkeling_trip_total', 'morning_snorkeling_trip_balance', 'beaches_sand_samples_missing', 'beaches_sand_samples_percent', 'ice_skating_rink_total', 'ice_skating_rink_player_share', 'butterflies_photography_kit_missing', 'butterflies_photography_kit_percent', 'audio_stories_recording_studio_total', 'audio_stories_recording_studio_share', 'mines_elevators_wires_checks_overdue', 'mines_elevator_wire_check_next']

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                               "01234567890123456789")


def _text(v):
    if v is None:
        return ""
    if v is True:
        return "صح"
    if v is False:
        return "غلط"
    if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
        return str(int(v))
    return str(v)


def _num(v):
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip().translate(_ARABIC_DIGITS))
    except (ValueError, TypeError):
        return 0.0


def _norm(v):
    return int(v) if float(v) == int(v) and abs(v) < 9e15 else float(v)


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100)


def _percent(done, total):
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(done)))
                   / _num(total) * 100)


def _table(table, name):
    wanted = _text(name).strip()
    for label, value in table:
        if label == wanted:
            return value
    return -1


def _named_rows(items, fields):
    words = []
    if isinstance(items, (list, tuple)):
        for item in items:
            if isinstance(item, dict):
                words.append({ar: item.get(ar, item.get(en, default))
                              for ar, en, default in fields})
            elif isinstance(item, (list, tuple)):
                row = {}
                for i, (ar, _en, default) in enumerate(fields):
                    row[ar] = item[i + 1] if i + 1 < len(item) else default
                words.append(row)
    return words


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def _p_share_total(field):
    def fn(items):
        words = _named_rows(items, [(field[0], field[1], 0)])
        return _round1(sum(max(0, _num(r[field[0]])) for r in words))
    return fn


def _p_share(count, total):
    if _num(total) <= 0:
        return 0
    return _round1(max(0.0, min(_num(total), _num(count)))
                   / _num(total) * 100)


def _p_share_label(count, total):
    share = _p_share(count, total)
    if share >= 40:
        return "مهيمن"
    if share >= 25:
        return "كبير"
    if share >= 12:
        return "متوسط"
    return "صغير"


def _p_diff(goal, done):
    return _round2(_num(done) - _num(goal))


def _p_goal_percent(goal, done):
    if _num(goal) == 0:
        return 100 if _num(done) > 0 else 0
    return _round1((_num(done) - _num(goal)) / abs(_num(goal)) * 100)


def _p_direction(goal, done):
    if _num(done) > _num(goal):
        return "فوق الهدف"
    if _num(done) < _num(goal):
        return "تحت الهدف"
    return "مطابق"


def _p_gain(first, current):
    return _round1(_num(current) - _num(first))


def _p_level(index):
    v = _num(index)
    if v >= 90:
        return "ممتاز"
    if v >= 75:
        return "جيد"
    if v >= 55:
        return "متوسط"
    return "ضعيف"


def _p_average(field):
    def fn(items):
        words = _named_rows(items, [(field[0], field[1], 0)])
        if not words:
            return 0
        return _round1(sum(max(0.0, min(100.0, _num(r[field[0]])))
                           for r in words) / len(words))
    return fn


def _p_total2(a, b):
    return _round1(max(0.0, _num(a)) + max(0.0, _num(b)))


def _p_share2(a, b):
    total = _p_total2(a, b)
    if total <= 0:
        return 0
    return _round1(max(0.0, _num(a)) / total * 100)


def _p_state2(thresholds):
    def fn(a, b):
        total = _p_total2(a, b)
        if total >= thresholds[0]:
            return "طويل"
        if total >= thresholds[1]:
            return "متوازن"
        if total >= thresholds[2]:
            return "قصير"
        return "قصير جداً"
    return fn


def _p_dp(table):
    return lambda name: _table(table, name)


def _p_normalize(value):
    """رمز أمين مكتبة شكلي AB1234؛ مش عضوية ولا تحقق من جهة."""
    text = _text(value).strip().translate(_ARABIC_DIGITS).upper()
    text = re.sub(r"[\s_-]+", "", text)
    m = re.fullmatch(r"([A-Z]{2})(\d{4})", text)
    if not m:
        m2 = re.fullmatch(r"(\d{4})([A-Z]{2})", text)
        if not m2:
            return ""
        letter, number = m2.group(2), int(m2.group(1))
    else:
        letter, number = m.group(1), int(m.group(2))
    if number < 1000 or number > 9999:
        return ""
    return f"{letter}{number}"


def _p_valid(value):
    return _p_normalize(value) != ""


def _p_code_number(value):
    code = _p_normalize(value)
    return int(code[2:]) if code else -1


def _p_length_label(comp):
    def fn(centimeters):
        v = _num(centimeters)
        if v < comp["lo"] or v > comp["hi"]:
            return "غير محسوبة"
        if v <= comp["bands"][0]:
            return "قصير"
        if v <= comp["bands"][1]:
            return "متوازن"
        if v <= comp["bands"][2]:
            return "طويل"
        return "طويل جداً"
    return fn


def _p_length_left(comp):
    return lambda cm: _round1(comp["ref"] - _num(cm))


def _p_left(total, done):
    return max(0, int(_num(total)) - int(_num(done)))


def _p_price(total_price, total):
    if _num(total) <= 0:
        return 0
    return _round2(max(0.0, _num(total_price)) / _num(total))


def _left_percent(items, fields):
    (tf, te), (df, de) = fields
    words = _named_rows(items, [(tf, te, 0), (df, de, 0)])
    total = sum(max(0, int(_num(r[tf]))) for r in words)
    done = sum(max(0, min(int(_num(r[tf])), int(_num(r[df]))))
               for r in words)
    return total - done, _percent(done, total)


def _p_missing(fields):
    return lambda items: _left_percent(items, fields)[0]


def _p_board_percent(fields):
    return lambda items: _left_percent(items, fields)[1]


def _p_total3(amount, price, units):
    return _round2(max(0.0, _num(amount)) * max(0.0, _num(price))
                   * max(0, int(_num(units))))


def _p_share3(amount, price, units):
    if _num(units) <= 0:
        return 0
    return _round2(_p_total3(amount, price, units) / _num(units))


def _p_trip_total(people, price):
    return _round2(max(0, int(_num(people))) * max(0.0, _num(price)))


def _p_trip_balance(people, price, deposit):
    return _round2(max(0.0, _p_trip_total(people, price)
                       - max(0.0, _num(deposit))))


def _p_total4(people, price, rounds, round_price):
    return _round2(max(0, int(_num(people))) * max(0.0, _num(price))
                   + max(0, int(_num(rounds)))
                   * max(0.0, _num(round_price)))


def _p_share4(people, price, rounds, round_price):
    if _num(people) <= 0:
        return 0
    return _round2(_p_total4(people, price, rounds, round_price)
                   / _num(people))


def _due_rows(items):
    return _named_rows(items, [("أيام_باقية", "days_left", 30),
                               ("تم", "done", False)])


def _p_overdue(items):
    return sum(1 for r in _due_rows(items)
               if int(_num(r["أيام_باقية"])) < 0 and not r["تم"])


def _p_next_due(items):
    pending = [int(_num(r["أيام_باقية"]))
               for r in _due_rows(items) if not r["تم"]]
    return min(pending) if pending else -1


_COMPONENTS = [{'kind': 'share', 'key': 'courtyards_fountains', 'ar': 'رسم_ميزانية_ترميم_نوافير_ساحات_قصرية', 'en': 'palace_courtyards_fountains_restoration_budget_chart', 'java': 'palaceCourtyardsFountainsRestorationBudgetChart', 'title': 'ميزانية ترميم نوافير ساحات قصرية', 'icon': 'water_drop', 'field': ('مبلغ', 'amount'), 'value': ('قيمة_ميزانية_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_value', 'palaceCourtyardsFountainsBudgetValue'), 'action': ('حدث_ميزانية_ترميم_نوافير_ساحات', 'update_palace_courtyards_fountains_budget', 'updateVillageClockTowerBudget'), 'metric': ('أكبر_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_biggest', 'palaceCourtyardsFountainsBudgetBiggest'), 'pure': [('إجمالي_ميزانية_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_total', 'palaceCourtyardsFountainsBudgetTotal', 1, 'share_total'), ('حصة_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_share', 'palaceCourtyardsFountainsBudgetShare', 2, 'share'), ('وصف_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_label', 'palaceCourtyardsFountainsBudgetLabel', 2, 'share_label')]}, {'kind': 'goal', 'key': 'atlas_peaks', 'ar': 'رسم_هدف_حفظ_أسماء_قمم_الأطلس_الكبرى', 'en': 'atlas_great_peaks_names_goal_chart', 'java': 'atlasGreatPeaksNamesGoalChart', 'title': 'هدف حفظ أسماء قمم الأطلس الكبرى', 'icon': 'terrain', 'value': ('قيمة_هدف_قمم_الأطلس', 'atlas_great_peaks_goal_value', 'atlasGreatPeaksGoalValue'), 'action': ('حدث_هدف_قمم_الأطلس', 'update_atlas_great_peaks_goal', 'updateAfricaGreatLakesGoal'), 'metric': ('أكبر_فرق_قمة_أطلسية', 'atlas_great_peaks_goal_best', 'atlasGreatPeaksGoalBest'), 'pure': [('فرق_قمم_الأطلس', 'atlas_great_peaks_diff', 'atlasGreatPeaksDiff', 2, 'diff'), ('نسبة_انحراف_قمة_أطلسية', 'atlas_great_peaks_percent', 'atlasGreatPeaksPercent', 2, 'goal_percent'), ('اتجاه_انحراف_قمة_أطلسية', 'atlas_great_peaks_direction', 'atlasGreatPeaksDirection', 2, 'direction')]}, {'kind': 'index', 'key': 'high_peaks', 'ar': 'رسم_مؤشر_صفاء_أجواء_قمم_عالية', 'en': 'high_peaks_air_clarity_chart', 'java': 'highPeaksAirClarityChart', 'title': 'مؤشر صفاء أجواء قمم عالية', 'icon': 'air', 'field': ('مؤشر', 'index'), 'value': ('قيمة_صفاء_أجواء_قمم', 'high_peaks_clarity_value', 'highPeaksClarityValue'), 'action': ('حدث_صفاء_أجواء_قمم', 'update_high_peaks_clarity', 'updateRockyBaysClarity'), 'metric': ('أعلى_صفاء_أجواء_قمم', 'high_peaks_clarity_top', 'highPeaksClarityTop'), 'pure': [('تغير_صفاء_أجواء_قمم', 'high_peaks_clarity_gain', 'highPeaksClarityGain', 2, 'gain'), ('مستوى_صفاء_أجواء_قمم', 'high_peaks_clarity_level', 'highPeaksClarityLevel', 1, 'level'), ('متوسط_صفاء_أجواء_قمم', 'high_peaks_clarity_average', 'highPeaksClarityAverage', 1, 'average')]}, {'kind': 'stack', 'key': 'rural_ney', 'ar': 'رسم_ساعات_تدريب_عزف_ناي_ريفي', 'en': 'rural_ney_playing_training_chart', 'java': 'nubianFolkloreDanceTrainingChart', 'title': 'ساعات تدريب عزف ناي ريفي', 'icon': 'music_note', 'fields': [('تدريب_عزف', 'playing_drill'), ('تدريب_مقام', 'maqam_drill')], 'share_key': 'حصة_تدريب_عزف_ناي', 'thresholds': [6, 4.5, 3], 'value': ('قيمة_تدريب_عزف_ناي_يوم', 'rural_ney_training_value', 'ruralNeyTrainingValue'), 'action': ('حدث_تدريب_عزف_ناي', 'update_rural_ney_training', 'updateNubianDanceTraining'), 'metric': ('أعلى_تدريب_عزف_ناي_يوم', 'rural_ney_training_peak_day', 'ruralNeyTrainingPeakDay'), 'pure': [('مجموع_تدريب_عزف_ناي_يوم', 'rural_ney_training_day_total', 'ruralNeyTrainingDayTotal', 2, 'total2'), ('حصة_تدريب_عزف_ناي', 'rural_ney_drill_share', 'ruralNeyDrillShare', 2, 'share2'), ('حالة_تدريب_عزف_ناي_يوم', 'rural_ney_training_day_state', 'ruralNeyTrainingDayState', 2, 'state2')]}, {'kind': 'picker', 'key': 'manuscripts_hall', 'ar': 'منتقي_عرض_واجهة_قاعة_مخطوطات_عتيقة', 'en': 'antique_manuscripts_hall_facade_width_picker', 'java': 'antiqueManuscriptsHallFacadeWidthPicker', 'title': 'عرض واجهة قاعة مخطوطات عتيقة', 'icon': 'tune', 'table': [('مدمجة', 300), ('متوازنة', 340), ('مريحة', 380), ('طويلة', 420)], 'value': ('قيمة_عرض_قاعة_مخطوطات', 'antique_manuscripts_hall_width_value', 'antiqueManuscriptsHallWidthValue'), 'action': ('عين_عرض_قاعة_مخطوطات', 'set_antique_manuscripts_hall_width', 'setOldWoodenToysMuseumWidth'), 'metric': ('عرض_قاعة_مخطوطات_منتقي', 'antique_manuscripts_hall_width_of', 'antiqueManuscriptsHallWidthOf'), 'pure': [('عرض_قاعة_مخطوطات_قيمة', 'antique_manuscripts_hall_width_dp', 'antiqueManuscriptsHallWidthDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'summer_figs_festival', 'ar': 'منتقي_استدارة_بطاقة_مهرجان_تين_صيفي', 'en': 'summer_figs_festival_card_radius_picker', 'java': 'summerFigsFestivalCardRadiusPicker', 'title': 'استدارة بطاقة مهرجان تين صيفي', 'icon': 'celebration', 'table': [('هادئة', 10), ('متوازنة', 16), ('مستديرة', 22), ('دائرية', 28)], 'value': ('قيمة_استدارة_بطاقة_مهرجان_تين', 'summer_figs_festival_card_radius_value', 'summerFigsFestivalCardRadiusValue'), 'action': ('عين_استدارة_بطاقة_مهرجان_تين', 'set_summer_figs_festival_card_radius', 'setOasisDatesFestivalCardRadius'), 'metric': ('استدارة_بطاقة_مهرجان_تين_منتقي', 'summer_figs_festival_card_radius_of', 'summerFigsFestivalCardRadiusOf'), 'pure': [('استدارة_بطاقة_مهرجان_تين_قيمة', 'summer_figs_festival_card_radius_dp', 'summerFigsFestivalCardRadiusDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'wax_seals_gallery', 'ar': 'منتقي_حشوة_قائمة_معرض_أختام_شمعية_نادرة', 'en': 'rare_wax_seals_gallery_list_padding_picker', 'java': 'rareWaxSealsGalleryListPaddingPicker', 'title': 'حشوة قائمة معرض أختام شمعية نادرة', 'icon': 'map', 'table': [('مدمجة', 10), ('متوازنة', 14), ('مريحة', 18), ('طويلة', 22)], 'value': ('قيمة_حشوة_قائمة_معرض_أختام_شمعية', 'rare_wax_seals_gallery_padding_value', 'rareWaxSealsGalleryPaddingValue'), 'action': ('عين_حشوة_قائمة_معرض_أختام_شمعية', 'set_rare_wax_seals_gallery_padding', 'setRareNauticalMapsLibraryPadding'), 'metric': ('حشوة_قائمة_معرض_أختام_شمعية_منتقي', 'rare_wax_seals_gallery_padding_of', 'rareWaxSealsGalleryPaddingOf'), 'pure': [('حشوة_قائمة_معرض_أختام_شمعية_قيمة', 'rare_wax_seals_gallery_padding_dp', 'rareWaxSealsGalleryPaddingDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'trains_station_panel', 'ar': 'منتقي_حجم_أيقونة_لوحة_محطة_قطارات_جبلية', 'en': 'mountain_trains_station_panel_icon_size_picker', 'java': 'mountainTrainsStationPanelIconSizePicker', 'title': 'حجم أيقونة لوحة محطة قطارات جبلية', 'icon': 'lightbulb', 'table': [('صغير', 18), ('متوازن', 22), ('كبير', 26), ('ضخم', 30)], 'value': ('قيمة_حجم_أيقونة_لوحة_محطة_قطارات', 'mountain_trains_station_icon_size_value', 'mountainTrainsStationIconSizeValue'), 'action': ('عين_حجم_أيقونة_لوحة_محطة_قطارات', 'set_mountain_trains_station_icon_size', 'setStoneLighthousePanelIconSize'), 'metric': ('حجم_أيقونة_لوحة_محطة_قطارات_منتقي', 'mountain_trains_station_icon_size_of', 'mountainTrainsStationIconSizeOf'), 'pure': [('حجم_أيقونة_لوحة_محطة_قطارات_قيمة', 'mountain_trains_station_icon_size_dp', 'mountainTrainsStationIconSizeDp', 1, 'dp')]}, {'kind': 'code', 'key': 'manuscripts_librarian', 'ar': 'حقل_رمز_أمين_مكتبة_مخطوطات', 'en': 'manuscripts_librarian_code_input', 'java': 'manuscriptsLibrarianCodeInput', 'title': 'رمز أمين مكتبة مخطوطات', 'icon': 'key', 'value': ('قيمة_رمز_أمين_مكتبة', 'manuscripts_librarian_code_value', 'manuscriptsLibrarianCodeValue'), 'action': ('عين_رمز_أمين_مكتبة', 'set_manuscripts_librarian_code', 'setCoastalLighthouseKeeperCode'), 'metric': ('هل_رمز_أمين_مكتبة_صحيح', 'manuscripts_librarian_code_valid', 'manuscriptsLibrarianCodeValid'), 'pure': [('نظف_رمز_أمين_مكتبة', 'normalize_manuscripts_librarian_code', 'normalizeCoastalLighthouseKeeperCode', 1, 'normalize'), ('هل_رمز_أمين_مكتبة_شكلي', 'is_valid_manuscripts_librarian_code', 'isValidCoastalLighthouseKeeperCode', 1, 'valid'), ('رقم_رمز_أمين_مكتبة', 'manuscripts_librarian_code_number', 'manuscriptsLibrarianCodeNumber', 1, 'code_number')]}, {'kind': 'length', 'key': 'garden_ladder', 'ar': 'حقل_طول_سلم_خشبي_حدائق_مرتفعة', 'en': 'high_gardens_wooden_ladder_length_input', 'java': 'highGardensWoodenLadderLengthInput', 'title': 'طول سلم خشبي حدائق مرتفعة', 'icon': 'straighten', 'lo': 180, 'hi': 320, 'ref': 250, 'bands': [210, 250, 290], 'value': ('قيمة_طول_سلم_خشبي', 'high_gardens_wooden_ladder_length_value', 'highGardensWoodenLadderLengthValue'), 'action': ('عين_طول_سلم_خشبي', 'set_high_gardens_wooden_ladder_length', 'setNarrowCanalBoatPoleLength'), 'metric': ('وصف_طول_سلم_خشبي_حقل', 'high_gardens_wooden_ladder_length_label_of', 'highGardensWoodenLadderLengthLabelOf'), 'pure': [('وصف_طول_سلم_خشبي', 'high_gardens_wooden_ladder_length_label', 'highGardensWoodenLadderLengthLabel', 1, 'length_label'), ('باقي_عن_مرجع_سلم_خشبي', 'high_gardens_wooden_ladder_length_left', 'highGardensWoodenLadderLengthLeft', 1, 'length_left')]}, {'kind': 'session', 'key': 'thuluth_calligraphy', 'ar': 'بطاقة_حصص_تعليم_خط_ثلث_مزخرف', 'en': 'ornate_thuluth_calligraphy_lessons_card', 'java': 'ornateThuluthCalligraphyLessonsCard', 'title': 'حصص تعليم خط ثلث مزخرف', 'icon': 'carpenter', 'defaults': [14, 0, 0], 'value': ('قيمة_خط_ثلث', 'thuluth_calligraphy_value', 'thuluthCalligraphyValue'), 'action': ('احضر_حصة_خط_ثلث', 'attend_thuluth_calligraphy', 'attendEbonyCarving'), 'metric': ('باقي_خط_ثلث_بطاقة', 'thuluth_calligraphy_left_of', 'thuluthCalligraphyLeftOf'), 'pure': [('خط_ثلث_باقية', 'thuluth_calligraphy_sessions_left', 'thuluthCalligraphySessionsLeft', 2, 'left'), ('سعر_خط_ثلث', 'thuluth_calligraphy_session_price', 'thuluthCalligraphySessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'winter_stars', 'ar': 'لوحة_تجهيز_عدة_رسم_خرائط_نجوم_شتوية', 'en': 'winter_stars_maps_kit_board', 'java': 'winterStarsMapsKitBoard', 'title': 'عدة رسم خرائط نجوم شتوية', 'icon': 'telescope', 'fields': [('عدد', 'count'), ('جاهز', 'ready')], 'default_total': 5, 'value': ('قيمة_عدة_خرائط_نجوم', 'winter_stars_kit_value', 'winterStarsKitValue'), 'action': ('جهز_غرض_خرائط_نجوم', 'advance_winter_stars_kit', 'advancePlanetsConjunctionKit'), 'metric': ('ناقص_عدة_خرائط_نجوم_لوحة', 'winter_stars_kit_missing_of', 'winterStarsKitMissingOf'), 'pure': [('عدة_خرائط_نجوم_ناقصة', 'winter_stars_kit_missing', 'winterStarsKitMissing', 1, 'missing'), ('نسبة_عدة_خرائط_نجوم', 'winter_stars_kit_percent', 'winterStarsKitPercent', 1, 'board_percent')]}, {'kind': 'rent', 'key': 'shadow_rehearsals', 'ar': 'بطاقة_استئجار_قاعة_بروفات_خيال_ظل', 'en': 'shadow_play_rehearsals_hall_card', 'java': 'shadowPlayRehearsalsHallCard', 'title': 'قاعة بروفات خيال ظل', 'icon': 'theater_comedy', 'unit': ('قاعات', 'halls'), 'toggle': 'جاهز', 'hours_max': 10, 'value': ('قيمة_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_value', 'shadowRehearsalsHallValue'), 'action': ('بدل_جاهزية_قاعة_بروفات', 'toggle_shadow_rehearsals_hall_ready', 'togglePaperPuppetsTheatreReady'), 'metric': ('إجمالي_قاعة_بروفات_ظل_بطاقة', 'shadow_rehearsals_hall_total_of', 'shadowRehearsalsHallTotalOf'), 'pure': [('إجمالي_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_total', 'shadowRehearsalsHallTotal', 3, 'total3'), ('نصيب_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_share', 'shadowRehearsalsHallShare', 3, 'share3')]}, {'kind': 'board', 'key': 'buttons_shelves', 'ar': 'لوحة_تنظيم_أرفف_أزرار_عتيقة_ملونة', 'en': 'colorful_antique_buttons_shelves_board', 'java': 'colorfulAntiqueButtonsShelvesBoard', 'title': 'أرفف أزرار عتيقة ملونة', 'icon': 'mail', 'fields': [('أرفف', 'shelves'), ('مرتبة', 'sorted')], 'default_total': 6, 'value': ('قيمة_أرفف_أزرار_عتيقة', 'antique_buttons_shelves_value', 'antiqueButtonsShelvesValue'), 'action': ('رتب_رف_أزرار_عتيقة', 'advance_antique_buttons_shelves', 'advancePostageStampsDrawers'), 'metric': ('ناقص_أرفف_أزرار_عتيقة_لوحة', 'antique_buttons_shelves_missing_of', 'antiqueButtonsShelvesMissingOf'), 'pure': [('أرفف_أزرار_عتيقة_ناقصة', 'antique_buttons_shelves_missing', 'antiqueButtonsShelvesMissing', 1, 'missing'), ('نسبة_أرفف_أزرار_عتيقة', 'antique_buttons_shelves_percent', 'antiqueButtonsShelvesPercent', 1, 'board_percent')]}, {'kind': 'session', 'key': 'scented_candles', 'ar': 'بطاقة_ورش_صناعة_شموع_عطرية_طبيعية', 'en': 'natural_scented_candles_workshops_card', 'java': 'naturalScentedCandlesWorkshopsCard', 'title': 'ورش صناعة شموع عطرية طبيعية', 'icon': 'palette', 'defaults': [18, 0, 0], 'value': ('قيمة_شموع_عطرية', 'scented_candles_value', 'scentedCandlesValue'), 'action': ('احضر_ورشة_شموع_عطرية', 'attend_scented_candles', 'attendFayoumPottery'), 'metric': ('باقي_شموع_عطرية_بطاقة', 'scented_candles_left_of', 'scentedCandlesLeftOf'), 'pure': [('شموع_عطرية_باقية', 'scented_candles_sessions_left', 'scentedCandlesSessionsLeft', 2, 'left'), ('سعر_شموع_عطرية', 'scented_candles_session_price', 'scentedCandlesSessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'market_spices', 'ar': 'لوحة_جرد_سلال_توابل_سوق_قديم', 'en': 'old_market_spices_baskets_board', 'java': 'oldMarketSpicesBasketsBoard', 'title': 'سلال توابل سوق قديم', 'icon': 'eco', 'fields': [('سلال', 'baskets'), ('متوفر', 'available')], 'default_total': 12, 'value': ('قيمة_سلال_توابل_سوق', 'market_spices_baskets_value', 'marketSpicesBasketsValue'), 'action': ('وفر_سلة_توابل_سوق', 'advance_market_spices_baskets', 'advanceMountainHerbsBoxes'), 'metric': ('ناقص_سلال_توابل_سوق_لوحة', 'market_spices_baskets_missing_of', 'marketSpicesBasketsMissingOf'), 'pure': [('سلال_توابل_سوق_ناقصة', 'market_spices_baskets_missing', 'marketSpicesBasketsMissing', 1, 'missing'), ('نسبة_سلال_توابل_سوق', 'market_spices_baskets_percent', 'marketSpicesBasketsPercent', 1, 'board_percent')]}, {'kind': 'session', 'key': 'metal_lanterns', 'ar': 'بطاقة_ورش_صناعة_فوانيس_معدنية_يدوية', 'en': 'handmade_metal_lanterns_workshops_card', 'java': 'handmadeMetalLanternsWorkshopsCard', 'title': 'ورش صناعة فوانيس معدنية يدوية', 'icon': 'grid_view', 'defaults': [22, 0, 0], 'value': ('قيمة_فوانيس_معدنية', 'metal_lanterns_making_value', 'metalLanternsMakingValue'), 'action': ('احضر_ورشة_صناعة_فوانيس_معدنية', 'attend_metal_lanterns_making', 'attendSilkCarpetWeaving'), 'metric': ('باقي_فوانيس_معدنية_بطاقة', 'metal_lanterns_making_left_of', 'metalLanternsMakingLeftOf'), 'pure': [('فوانيس_معدنية_باقية', 'metal_lanterns_making_sessions_left', 'metalLanternsMakingSessionsLeft', 2, 'left'), ('سعر_فوانيس_معدنية', 'metal_lanterns_making_session_price', 'metalLanternsMakingSessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'constellations_stars', 'ar': 'لوحة_متابعة_حفظ_أسماء_نجوم_كوكبات_شمالية', 'en': 'northern_constellations_stars_names_board', 'java': 'northernConstellationsStarsNamesBoard', 'title': 'حفظ أسماء نجوم كوكبات شمالية', 'icon': 'volcano', 'fields': [('أسماء', 'names'), ('حفظت', 'mastered')], 'default_total': 28, 'value': ('قيمة_أسماء_نجوم_كوكبات', 'constellations_stars_names_value', 'constellationsStarsNamesValue'), 'action': ('تقدم_اسم_نجم_كوكبة', 'advance_constellations_stars_names', 'advanceIslandVolcanoesNames'), 'metric': ('ناقص_أسماء_نجوم_كوكبات_لوحة', 'constellations_stars_names_missing_of', 'constellationsStarsNamesMissingOf'), 'pure': [('أسماء_نجوم_كوكبات_ناقصة', 'constellations_stars_names_missing', 'constellationsStarsNamesMissing', 1, 'missing'), ('نسبة_أسماء_نجوم_كوكبات', 'constellations_stars_names_percent', 'constellationsStarsNamesPercent', 1, 'board_percent')]}, {'kind': 'trip', 'key': 'snorkeling_trip', 'ar': 'بطاقة_رحلة_غوص_سطحي_صباحية_هادئة', 'en': 'calm_morning_snorkeling_trip_card', 'java': 'calmMorningSnorkelingTripCard', 'title': 'رحلة غوص سطحي صباحية هادئة', 'icon': 'flight', 'people_max': 6, 'value': ('قيمة_رحلة_غوص', 'morning_snorkeling_trip_value', 'morningSnorkelingTripValue'), 'action': ('بدل_تأكيد_رحلة_غوص', 'toggle_morning_snorkeling_trip_confirm', 'toggleCoastalGliderTripConfirm'), 'metric': ('باقي_رحلة_غوص_بطاقة', 'morning_snorkeling_trip_balance_of', 'morningSnorkelingTripBalanceOf'), 'pure': [('إجمالي_رحلة_غوص', 'morning_snorkeling_trip_total', 'morningSnorkelingTripTotal', 2, 'trip_total'), ('باقي_حساب_رحلة_غوص', 'morning_snorkeling_trip_balance', 'morningSnorkelingTripBalance', 3, 'trip_balance')]}, {'kind': 'board', 'key': 'beaches_sand', 'ar': 'لوحة_ترتيب_عينات_رمال_شواطئ_بعيدة', 'en': 'distant_beaches_sand_samples_board', 'java': 'distantBeachesSandSamplesBoard', 'title': 'عينات رمال شواطئ بعيدة', 'icon': 'waves', 'fields': [('عينات', 'samples'), ('مرتبة', 'sorted')], 'default_total': 24, 'value': ('قيمة_عينات_رمال_شواطئ', 'beaches_sand_samples_value', 'beachesSandSamplesValue'), 'action': ('رتب_عينة_رمل_شاطئ', 'advance_beaches_sand_samples', 'advanceSeaShellsSamples'), 'metric': ('ناقص_عينات_رمال_شواطئ_لوحة', 'beaches_sand_samples_missing_of', 'beachesSandSamplesMissingOf'), 'pure': [('عينات_رمال_شواطئ_ناقصة', 'beaches_sand_samples_missing', 'beachesSandSamplesMissing', 1, 'missing'), ('نسبة_عينات_رمال_شواطئ', 'beaches_sand_samples_percent', 'beachesSandSamplesPercent', 1, 'board_percent')]}, {'kind': 'composite', 'key': 'ice_skating_rink', 'ar': 'بطاقة_حجز_مضمار_تزلج_جليدي_داخلي', 'en': 'indoor_ice_skating_rink_card', 'java': 'indoorIceSkatingRinkCard', 'title': 'مضمار تزلج جليدي داخلي', 'icon': 'sports_tennis', 'people_max': 16, 'value': ('قيمة_مضمار_تزلج', 'ice_skating_rink_value', 'iceSkatingRinkValue'), 'action': ('بدل_جاهزية_مضمار_تزلج', 'toggle_ice_skating_rink_ready', 'toggleCroquetCourtReady'), 'metric': ('إجمالي_مضمار_تزلج_بطاقة', 'ice_skating_rink_total_of', 'iceSkatingRinkTotalOf'), 'pure': [('إجمالي_مضمار_تزلج', 'ice_skating_rink_total', 'iceSkatingRinkTotal', 4, 'total4'), ('نصيب_متزلج_جليد', 'ice_skating_rink_player_share', 'iceSkatingRinkPlayerShare', 4, 'share4')]}, {'kind': 'board', 'key': 'butterflies_kit', 'ar': 'لوحة_تجهيز_عدة_تصوير_فراشات_ملونة_نهارية', 'en': 'colorful_day_butterflies_photography_kit_board', 'java': 'colorfulDayButterfliesPhotographyKitBoard', 'title': 'عدة تصوير فراشات ملونة نهارية', 'icon': 'nightlight', 'fields': [('عدد', 'count'), ('جاهز', 'ready')], 'default_total': 8, 'value': ('قيمة_عدة_تصوير_فراشات', 'butterflies_photography_kit_value', 'butterfliesPhotographyKitValue'), 'action': ('جهز_غرض_تصوير_فراشات', 'advance_butterflies_photography_kit', 'advanceFaintCometsKit'), 'metric': ('ناقص_عدة_تصوير_فراشات_لوحة', 'butterflies_photography_kit_missing_of', 'butterfliesPhotographyKitMissingOf'), 'pure': [('عدة_تصوير_فراشات_ناقصة', 'butterflies_photography_kit_missing', 'butterfliesPhotographyKitMissing', 1, 'missing'), ('نسبة_عدة_تصوير_فراشات', 'butterflies_photography_kit_percent', 'butterfliesPhotographyKitPercent', 1, 'board_percent')]}, {'kind': 'rent', 'key': 'audio_stories', 'ar': 'بطاقة_حجز_استوديو_تسجيل_حكايات_صوتية', 'en': 'audio_stories_recording_studio_card', 'java': 'audioStoriesRecordingStudioCard', 'title': 'استوديو تسجيل حكايات صوتية', 'icon': 'mic', 'unit': ('غرف', 'rooms'), 'toggle': 'مؤكد', 'hours_max': 10, 'value': ('قيمة_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_value', 'audioStoriesRecordingStudioValue'), 'action': ('بدل_تأكيد_استوديو_حكايات', 'toggle_audio_stories_recording_studio_ready', 'toggleCartoonDubbingStudioReady'), 'metric': ('إجمالي_استوديو_حكايات_صوتية_بطاقة', 'audio_stories_recording_studio_total_of', 'audioStoriesRecordingStudioTotalOf'), 'pure': [('إجمالي_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_total', 'audioStoriesRecordingStudioTotal', 3, 'total3'), ('نصيب_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_share', 'audioStoriesRecordingStudioShare', 3, 'share3')]}, {'kind': 'due', 'key': 'mines_wires', 'ar': 'لوحة_فحص_أسلاك_مصاعد_مناجم_قديمة', 'en': 'old_mines_elevators_wires_check_board', 'java': 'oldMinesElevatorsWiresCheckBoard', 'title': 'فحص أسلاك مصاعد مناجم قديمة', 'icon': 'anchor', 'value': ('قيمة_لوحة_أسلاك_مصاعد', 'mines_elevators_wires_check_value', 'minesElevatorsWiresCheckValue'), 'action': ('بدل_تم_فحص_سلك_مصعد', 'toggle_mines_elevator_wire_done', 'toggleHarborCraneRopeDone'), 'metric': ('متأخرات_فحص_أسلاك_مصاعد_لوحة', 'mines_elevators_wires_overdue_of', 'minesElevatorsWiresOverdueOf'), 'pure': [('فحوص_أسلاك_مصاعد_متأخرة', 'mines_elevators_wires_checks_overdue', 'minesElevatorsWiresChecksOverdue', 1, 'overdue'), ('أقرب_فحص_سلك_مصعد', 'mines_elevator_wire_check_next', 'minesElevatorWireCheckNext', 1, 'next_due')]}]
_BY_AR = {c["ar"]: c for c in _COMPONENTS}
_BY_EN = {c["en"]: c for c in _COMPONENTS}
ANDROID_EJ_COMPONENTS = [c["ar"] for c in _COMPONENTS]

_PURE_FACTORIES = {
    "share_total": lambda c: _p_share_total(c["field"]),
    "share": lambda c: _p_share,
    "share_label": lambda c: _p_share_label,
    "diff": lambda c: _p_diff,
    "goal_percent": lambda c: _p_goal_percent,
    "direction": lambda c: _p_direction,
    "gain": lambda c: _p_gain,
    "level": lambda c: _p_level,
    "average": lambda c: _p_average(c["field"]),
    "total2": lambda c: _p_total2,
    "share2": lambda c: _p_share2,
    "state2": lambda c: _p_state2(c["thresholds"]),
    "dp": lambda c: _p_dp(c["table"]),
    "normalize": lambda c: _p_normalize,
    "valid": lambda c: _p_valid,
    "code_number": lambda c: _p_code_number,
    "length_label": lambda c: _p_length_label(c),
    "length_left": lambda c: _p_length_left(c),
    "left": lambda c: _p_left,
    "price": lambda c: _p_price,
    "missing": lambda c: _p_missing(c["fields"]),
    "board_percent": lambda c: _p_board_percent(c["fields"]),
    "total3": lambda c: _p_total3,
    "share3": lambda c: _p_share3,
    "trip_total": lambda c: _p_trip_total,
    "trip_balance": lambda c: _p_trip_balance,
    "total4": lambda c: _p_total4,
    "share4": lambda c: _p_share4,
    "overdue": lambda c: _p_overdue,
    "next_due": lambda c: _p_next_due,
}
_PURE = {}  # ar name -> (fn, arity)
for _c in _COMPONENTS:
    for _ar, _en, _java, _arity, _kind in _c["pure"]:
        _fn = _PURE_FACTORIES[_kind](_c)
        _fn.__name__ = _en
        globals()[_en] = _fn
        _PURE[_ar] = (_fn, _arity, _en)

# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [('قيمة_ميزانية_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_value', 'palaceCourtyardsFountainsBudgetValue', 1, 1), ('حدث_ميزانية_ترميم_نوافير_ساحات', 'update_palace_courtyards_fountains_budget', 'updateVillageClockTowerBudget', 2, 2), ('أكبر_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_biggest', 'palaceCourtyardsFountainsBudgetBiggest', 1, 1), ('إجمالي_ميزانية_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_total', 'palaceCourtyardsFountainsBudgetTotal', 1, 1), ('حصة_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_share', 'palaceCourtyardsFountainsBudgetShare', 2, 2), ('وصف_بند_ترميم_نوافير_ساحات', 'palace_courtyards_fountains_budget_label', 'palaceCourtyardsFountainsBudgetLabel', 2, 2), ('قيمة_هدف_قمم_الأطلس', 'atlas_great_peaks_goal_value', 'atlasGreatPeaksGoalValue', 1, 1), ('حدث_هدف_قمم_الأطلس', 'update_atlas_great_peaks_goal', 'updateAfricaGreatLakesGoal', 2, 2), ('أكبر_فرق_قمة_أطلسية', 'atlas_great_peaks_goal_best', 'atlasGreatPeaksGoalBest', 1, 1), ('فرق_قمم_الأطلس', 'atlas_great_peaks_diff', 'atlasGreatPeaksDiff', 2, 2), ('نسبة_انحراف_قمة_أطلسية', 'atlas_great_peaks_percent', 'atlasGreatPeaksPercent', 2, 2), ('اتجاه_انحراف_قمة_أطلسية', 'atlas_great_peaks_direction', 'atlasGreatPeaksDirection', 2, 2), ('قيمة_صفاء_أجواء_قمم', 'high_peaks_clarity_value', 'highPeaksClarityValue', 1, 1), ('حدث_صفاء_أجواء_قمم', 'update_high_peaks_clarity', 'updateRockyBaysClarity', 2, 2), ('أعلى_صفاء_أجواء_قمم', 'high_peaks_clarity_top', 'highPeaksClarityTop', 1, 1), ('تغير_صفاء_أجواء_قمم', 'high_peaks_clarity_gain', 'highPeaksClarityGain', 2, 2), ('مستوى_صفاء_أجواء_قمم', 'high_peaks_clarity_level', 'highPeaksClarityLevel', 1, 1), ('متوسط_صفاء_أجواء_قمم', 'high_peaks_clarity_average', 'highPeaksClarityAverage', 1, 1), ('قيمة_تدريب_عزف_ناي_يوم', 'rural_ney_training_value', 'ruralNeyTrainingValue', 1, 1), ('حدث_تدريب_عزف_ناي', 'update_rural_ney_training', 'updateNubianDanceTraining', 2, 2), ('أعلى_تدريب_عزف_ناي_يوم', 'rural_ney_training_peak_day', 'ruralNeyTrainingPeakDay', 1, 1), ('مجموع_تدريب_عزف_ناي_يوم', 'rural_ney_training_day_total', 'ruralNeyTrainingDayTotal', 2, 2), ('حصة_تدريب_عزف_ناي', 'rural_ney_drill_share', 'ruralNeyDrillShare', 2, 2), ('حالة_تدريب_عزف_ناي_يوم', 'rural_ney_training_day_state', 'ruralNeyTrainingDayState', 2, 2), ('قيمة_عرض_قاعة_مخطوطات', 'antique_manuscripts_hall_width_value', 'antiqueManuscriptsHallWidthValue', 1, 1), ('عين_عرض_قاعة_مخطوطات', 'set_antique_manuscripts_hall_width', 'setOldWoodenToysMuseumWidth', 2, 2), ('عرض_قاعة_مخطوطات_منتقي', 'antique_manuscripts_hall_width_of', 'antiqueManuscriptsHallWidthOf', 1, 1), ('عرض_قاعة_مخطوطات_قيمة', 'antique_manuscripts_hall_width_dp', 'antiqueManuscriptsHallWidthDp', 1, 1), ('قيمة_استدارة_بطاقة_مهرجان_تين', 'summer_figs_festival_card_radius_value', 'summerFigsFestivalCardRadiusValue', 1, 1), ('عين_استدارة_بطاقة_مهرجان_تين', 'set_summer_figs_festival_card_radius', 'setOasisDatesFestivalCardRadius', 2, 2), ('استدارة_بطاقة_مهرجان_تين_منتقي', 'summer_figs_festival_card_radius_of', 'summerFigsFestivalCardRadiusOf', 1, 1), ('استدارة_بطاقة_مهرجان_تين_قيمة', 'summer_figs_festival_card_radius_dp', 'summerFigsFestivalCardRadiusDp', 1, 1), ('قيمة_حشوة_قائمة_معرض_أختام_شمعية', 'rare_wax_seals_gallery_padding_value', 'rareWaxSealsGalleryPaddingValue', 1, 1), ('عين_حشوة_قائمة_معرض_أختام_شمعية', 'set_rare_wax_seals_gallery_padding', 'setRareNauticalMapsLibraryPadding', 2, 2), ('حشوة_قائمة_معرض_أختام_شمعية_منتقي', 'rare_wax_seals_gallery_padding_of', 'rareWaxSealsGalleryPaddingOf', 1, 1), ('حشوة_قائمة_معرض_أختام_شمعية_قيمة', 'rare_wax_seals_gallery_padding_dp', 'rareWaxSealsGalleryPaddingDp', 1, 1), ('قيمة_حجم_أيقونة_لوحة_محطة_قطارات', 'mountain_trains_station_icon_size_value', 'mountainTrainsStationIconSizeValue', 1, 1), ('عين_حجم_أيقونة_لوحة_محطة_قطارات', 'set_mountain_trains_station_icon_size', 'setStoneLighthousePanelIconSize', 2, 2), ('حجم_أيقونة_لوحة_محطة_قطارات_منتقي', 'mountain_trains_station_icon_size_of', 'mountainTrainsStationIconSizeOf', 1, 1), ('حجم_أيقونة_لوحة_محطة_قطارات_قيمة', 'mountain_trains_station_icon_size_dp', 'mountainTrainsStationIconSizeDp', 1, 1), ('قيمة_رمز_أمين_مكتبة', 'manuscripts_librarian_code_value', 'manuscriptsLibrarianCodeValue', 1, 1), ('عين_رمز_أمين_مكتبة', 'set_manuscripts_librarian_code', 'setCoastalLighthouseKeeperCode', 2, 2), ('هل_رمز_أمين_مكتبة_صحيح', 'manuscripts_librarian_code_valid', 'manuscriptsLibrarianCodeValid', 1, 1), ('نظف_رمز_أمين_مكتبة', 'normalize_manuscripts_librarian_code', 'normalizeCoastalLighthouseKeeperCode', 1, 1), ('هل_رمز_أمين_مكتبة_شكلي', 'is_valid_manuscripts_librarian_code', 'isValidCoastalLighthouseKeeperCode', 1, 1), ('رقم_رمز_أمين_مكتبة', 'manuscripts_librarian_code_number', 'manuscriptsLibrarianCodeNumber', 1, 1), ('قيمة_طول_سلم_خشبي', 'high_gardens_wooden_ladder_length_value', 'highGardensWoodenLadderLengthValue', 1, 1), ('عين_طول_سلم_خشبي', 'set_high_gardens_wooden_ladder_length', 'setNarrowCanalBoatPoleLength', 2, 2), ('وصف_طول_سلم_خشبي_حقل', 'high_gardens_wooden_ladder_length_label_of', 'highGardensWoodenLadderLengthLabelOf', 1, 1), ('وصف_طول_سلم_خشبي', 'high_gardens_wooden_ladder_length_label', 'highGardensWoodenLadderLengthLabel', 1, 1), ('باقي_عن_مرجع_سلم_خشبي', 'high_gardens_wooden_ladder_length_left', 'highGardensWoodenLadderLengthLeft', 1, 1), ('قيمة_خط_ثلث', 'thuluth_calligraphy_value', 'thuluthCalligraphyValue', 1, 1), ('احضر_حصة_خط_ثلث', 'attend_thuluth_calligraphy', 'attendEbonyCarving', 1, 1), ('باقي_خط_ثلث_بطاقة', 'thuluth_calligraphy_left_of', 'thuluthCalligraphyLeftOf', 1, 1), ('خط_ثلث_باقية', 'thuluth_calligraphy_sessions_left', 'thuluthCalligraphySessionsLeft', 2, 2), ('سعر_خط_ثلث', 'thuluth_calligraphy_session_price', 'thuluthCalligraphySessionPrice', 2, 2), ('قيمة_عدة_خرائط_نجوم', 'winter_stars_kit_value', 'winterStarsKitValue', 1, 1), ('جهز_غرض_خرائط_نجوم', 'advance_winter_stars_kit', 'advancePlanetsConjunctionKit', 2, 3), ('ناقص_عدة_خرائط_نجوم_لوحة', 'winter_stars_kit_missing_of', 'winterStarsKitMissingOf', 1, 1), ('عدة_خرائط_نجوم_ناقصة', 'winter_stars_kit_missing', 'winterStarsKitMissing', 1, 1), ('نسبة_عدة_خرائط_نجوم', 'winter_stars_kit_percent', 'winterStarsKitPercent', 1, 1), ('قيمة_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_value', 'shadowRehearsalsHallValue', 1, 1), ('بدل_جاهزية_قاعة_بروفات', 'toggle_shadow_rehearsals_hall_ready', 'togglePaperPuppetsTheatreReady', 1, 1), ('إجمالي_قاعة_بروفات_ظل_بطاقة', 'shadow_rehearsals_hall_total_of', 'shadowRehearsalsHallTotalOf', 1, 1), ('إجمالي_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_total', 'shadowRehearsalsHallTotal', 3, 3), ('نصيب_قاعة_بروفات_ظل', 'shadow_rehearsals_hall_share', 'shadowRehearsalsHallShare', 3, 3), ('قيمة_أرفف_أزرار_عتيقة', 'antique_buttons_shelves_value', 'antiqueButtonsShelvesValue', 1, 1), ('رتب_رف_أزرار_عتيقة', 'advance_antique_buttons_shelves', 'advancePostageStampsDrawers', 2, 3), ('ناقص_أرفف_أزرار_عتيقة_لوحة', 'antique_buttons_shelves_missing_of', 'antiqueButtonsShelvesMissingOf', 1, 1), ('أرفف_أزرار_عتيقة_ناقصة', 'antique_buttons_shelves_missing', 'antiqueButtonsShelvesMissing', 1, 1), ('نسبة_أرفف_أزرار_عتيقة', 'antique_buttons_shelves_percent', 'antiqueButtonsShelvesPercent', 1, 1), ('قيمة_شموع_عطرية', 'scented_candles_value', 'scentedCandlesValue', 1, 1), ('احضر_ورشة_شموع_عطرية', 'attend_scented_candles', 'attendFayoumPottery', 1, 1), ('باقي_شموع_عطرية_بطاقة', 'scented_candles_left_of', 'scentedCandlesLeftOf', 1, 1), ('شموع_عطرية_باقية', 'scented_candles_sessions_left', 'scentedCandlesSessionsLeft', 2, 2), ('سعر_شموع_عطرية', 'scented_candles_session_price', 'scentedCandlesSessionPrice', 2, 2), ('قيمة_سلال_توابل_سوق', 'market_spices_baskets_value', 'marketSpicesBasketsValue', 1, 1), ('وفر_سلة_توابل_سوق', 'advance_market_spices_baskets', 'advanceMountainHerbsBoxes', 2, 3), ('ناقص_سلال_توابل_سوق_لوحة', 'market_spices_baskets_missing_of', 'marketSpicesBasketsMissingOf', 1, 1), ('سلال_توابل_سوق_ناقصة', 'market_spices_baskets_missing', 'marketSpicesBasketsMissing', 1, 1), ('نسبة_سلال_توابل_سوق', 'market_spices_baskets_percent', 'marketSpicesBasketsPercent', 1, 1), ('قيمة_فوانيس_معدنية', 'metal_lanterns_making_value', 'metalLanternsMakingValue', 1, 1), ('احضر_ورشة_صناعة_فوانيس_معدنية', 'attend_metal_lanterns_making', 'attendSilkCarpetWeaving', 1, 1), ('باقي_فوانيس_معدنية_بطاقة', 'metal_lanterns_making_left_of', 'metalLanternsMakingLeftOf', 1, 1), ('فوانيس_معدنية_باقية', 'metal_lanterns_making_sessions_left', 'metalLanternsMakingSessionsLeft', 2, 2), ('سعر_فوانيس_معدنية', 'metal_lanterns_making_session_price', 'metalLanternsMakingSessionPrice', 2, 2), ('قيمة_أسماء_نجوم_كوكبات', 'constellations_stars_names_value', 'constellationsStarsNamesValue', 1, 1), ('تقدم_اسم_نجم_كوكبة', 'advance_constellations_stars_names', 'advanceIslandVolcanoesNames', 2, 3), ('ناقص_أسماء_نجوم_كوكبات_لوحة', 'constellations_stars_names_missing_of', 'constellationsStarsNamesMissingOf', 1, 1), ('أسماء_نجوم_كوكبات_ناقصة', 'constellations_stars_names_missing', 'constellationsStarsNamesMissing', 1, 1), ('نسبة_أسماء_نجوم_كوكبات', 'constellations_stars_names_percent', 'constellationsStarsNamesPercent', 1, 1), ('قيمة_رحلة_غوص', 'morning_snorkeling_trip_value', 'morningSnorkelingTripValue', 1, 1), ('بدل_تأكيد_رحلة_غوص', 'toggle_morning_snorkeling_trip_confirm', 'toggleCoastalGliderTripConfirm', 1, 1), ('باقي_رحلة_غوص_بطاقة', 'morning_snorkeling_trip_balance_of', 'morningSnorkelingTripBalanceOf', 1, 1), ('إجمالي_رحلة_غوص', 'morning_snorkeling_trip_total', 'morningSnorkelingTripTotal', 2, 2), ('باقي_حساب_رحلة_غوص', 'morning_snorkeling_trip_balance', 'morningSnorkelingTripBalance', 3, 3), ('قيمة_عينات_رمال_شواطئ', 'beaches_sand_samples_value', 'beachesSandSamplesValue', 1, 1), ('رتب_عينة_رمل_شاطئ', 'advance_beaches_sand_samples', 'advanceSeaShellsSamples', 2, 3), ('ناقص_عينات_رمال_شواطئ_لوحة', 'beaches_sand_samples_missing_of', 'beachesSandSamplesMissingOf', 1, 1), ('عينات_رمال_شواطئ_ناقصة', 'beaches_sand_samples_missing', 'beachesSandSamplesMissing', 1, 1), ('نسبة_عينات_رمال_شواطئ', 'beaches_sand_samples_percent', 'beachesSandSamplesPercent', 1, 1), ('قيمة_مضمار_تزلج', 'ice_skating_rink_value', 'iceSkatingRinkValue', 1, 1), ('بدل_جاهزية_مضمار_تزلج', 'toggle_ice_skating_rink_ready', 'toggleCroquetCourtReady', 1, 1), ('إجمالي_مضمار_تزلج_بطاقة', 'ice_skating_rink_total_of', 'iceSkatingRinkTotalOf', 1, 1), ('إجمالي_مضمار_تزلج', 'ice_skating_rink_total', 'iceSkatingRinkTotal', 4, 4), ('نصيب_متزلج_جليد', 'ice_skating_rink_player_share', 'iceSkatingRinkPlayerShare', 4, 4), ('قيمة_عدة_تصوير_فراشات', 'butterflies_photography_kit_value', 'butterfliesPhotographyKitValue', 1, 1), ('جهز_غرض_تصوير_فراشات', 'advance_butterflies_photography_kit', 'advanceFaintCometsKit', 2, 3), ('ناقص_عدة_تصوير_فراشات_لوحة', 'butterflies_photography_kit_missing_of', 'butterfliesPhotographyKitMissingOf', 1, 1), ('عدة_تصوير_فراشات_ناقصة', 'butterflies_photography_kit_missing', 'butterfliesPhotographyKitMissing', 1, 1), ('نسبة_عدة_تصوير_فراشات', 'butterflies_photography_kit_percent', 'butterfliesPhotographyKitPercent', 1, 1), ('قيمة_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_value', 'audioStoriesRecordingStudioValue', 1, 1), ('بدل_تأكيد_استوديو_حكايات', 'toggle_audio_stories_recording_studio_ready', 'toggleCartoonDubbingStudioReady', 1, 1), ('إجمالي_استوديو_حكايات_صوتية_بطاقة', 'audio_stories_recording_studio_total_of', 'audioStoriesRecordingStudioTotalOf', 1, 1), ('إجمالي_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_total', 'audioStoriesRecordingStudioTotal', 3, 3), ('نصيب_استوديو_حكايات_صوتية', 'audio_stories_recording_studio_share', 'audioStoriesRecordingStudioShare', 3, 3), ('قيمة_لوحة_أسلاك_مصاعد', 'mines_elevators_wires_check_value', 'minesElevatorsWiresCheckValue', 1, 1), ('بدل_تم_فحص_سلك_مصعد', 'toggle_mines_elevator_wire_done', 'toggleHarborCraneRopeDone', 2, 2), ('متأخرات_فحص_أسلاك_مصاعد_لوحة', 'mines_elevators_wires_overdue_of', 'minesElevatorsWiresOverdueOf', 1, 1), ('فحوص_أسلاك_مصاعد_متأخرة', 'mines_elevators_wires_checks_overdue', 'minesElevatorsWiresChecksOverdue', 1, 1), ('أقرب_فحص_سلك_مصعد', 'mines_elevator_wire_check_next', 'minesElevatorWireCheckNext', 1, 1), ('مكونات_أندرويد_إي_جي', 'android_ej_components', 'androidEjComponents', 0, 0)]
WAVE_EJ_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_EJ_ARITY[_ar] = (_lo, _hi, f"SahlWaveEJ.{_java}")
    WAVE_EJ_ARITY[_en] = (_lo, _hi, f"SahlWaveEJ.{_java}")
WAVE_EJ_CONTAINER = {}
for _c in _COMPONENTS:
    WAVE_EJ_CONTAINER[_c["ar"]] = f"SahlWaveEJ.{_c['java']}"
    WAVE_EJ_CONTAINER[_c["en"]] = f"SahlWaveEJ.{_c['java']}"


# ---------------- تحقق البيانات ----------------
def _named(value, lo, hi, label, line, fields):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    out, names = [], set()
    for item in value:
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get(
                "name", item.get("عنوان", item.get("title", "")))))
            raw = item
        elif isinstance(item, (list, tuple)) and item:
            name, raw = _text(item[0]), {}
            for i, (ar, _en, _d) in enumerate(fields):
                if i + 1 < len(item):
                    raw[ar] = item[i + 1]
        else:
            name, raw = _text(item), {}
        if not name or name in names:
            raise SahlError(f"عنصر {label} من غير اسم أو اسمه مكرر", line)
        names.add(name)
        entry = {"اسم": name}
        for ar, en, default in fields:
            entry[ar] = raw.get(ar, raw.get(en, default))
        out.append(entry)
    return out


def validate_wave_ej(comp, value, line=None):
    """تحقق رسوم/لوحات EJ وإرجاع القيمة المحسوبة."""
    kind, label = comp["kind"], comp["ar"]
    if kind == "share":
        field = comp["field"]
        words = _named(value, 2, 12, label, line,
                       [(field[0], field[1], 0)])
        total = _p_share_total(field)(words)
        if total <= 0:
            raise SahlError(f"{comp['title']} لازم إجمالي موجب", line)
        out, cumulative = [], 0
        for r in words:
            count = _num(r[field[0]])
            if count < 0:
                raise SahlError("مبلغ البند ماينفعش سالباً", line)
            cumulative += count
            out.append({"اسم": r["اسم"], field[0]: _norm(count),
                        "إجمالي": total,
                        "نسبة": _p_share(count, total),
                        "تراكمي": _p_share(cumulative, total),
                        "وصف": _p_share_label(count, total)})
        return out
    if kind == "goal":
        words = _named(value, 1, 10, label, line,
                       [("هدف", "goal", 0), ("أنجز", "done", 0)])
        out = []
        for r in words:
            goal, done = _num(r["هدف"]), _num(r["أنجز"])
            if goal < 0 or done < 0:
                raise SahlError("قيم الهدف وإنجازه ماينفعش تكون سالبة", line)
            if goal == 0 and done == 0:
                raise SahlError("عنصر الهدف لازم قيمة موجبة على الأقل", line)
            out.append({"اسم": r["اسم"], "هدف": _norm(goal),
                        "أنجز": _norm(done),
                        "فرق": _p_diff(goal, done),
                        "نسبة_انحراف": _p_goal_percent(goal, done),
                        "اتجاه": _p_direction(goal, done)})
        return out
    if kind == "index":
        field = comp["field"]
        words = _named(value, 2, 12, label, line,
                       [(field[0], field[1], 0)])
        first = _num(words[0][field[0]])
        out = []
        for r in words:
            index = _num(r[field[0]])
            if index < 0 or index > 100:
                raise SahlError("المؤشر المعطى لازم 0..100", line)
            out.append({"اسم": r["اسم"], field[0]: _norm(index),
                        "تغير_عن_أول": _p_gain(first, index),
                        "مستوى": _p_level(index)})
        return out
    if kind == "stack":
        fields = [(a, e, 0) for a, e in comp["fields"]]
        words = _named(value, 1, 10, label, line, fields)
        out = []
        for r in words:
            a, b = _num(r[fields[0][0]]), _num(r[fields[1][0]])
            if a < 0 or b < 0:
                raise SahlError("ساعات التدريب ماينفعش تكون سالبة", line)
            out.append({"اسم": r["اسم"], fields[0][0]: _norm(a),
                        fields[1][0]: _norm(b),
                        "مجموع": _p_total2(a, b),
                        comp["share_key"]: _p_share2(a, b),
                        "حالة": _p_state2(comp["thresholds"])(a, b)})
        return out
    if kind == "board":
        (tf, te), (df, de) = comp["fields"]
        words = _named(value, 1, 30, label, line,
                       [(tf, te, comp["default_total"]), (df, de, 0)])
        out = []
        for r in words:
            total, done = int(_num(r[tf])), int(_num(r[df]))
            if total <= 0 or done < 0 or done > total:
                raise SahlError(
                    f"{tf} {comp['title']} لازم موجب والمنجز بين صفر والكل",
                    line)
            out.append({"اسم": r["اسم"], tf: total, df: done,
                        "باقي": total - done,
                        "نسبة": _percent(done, total)})
        return out
    if kind == "due":
        words = _named(value, 1, 24, label, line,
                       [("أيام_باقية", "days_left", 90),
                        ("تم", "done", False)])
        out = []
        for r in words:
            days = int(_num(r["أيام_باقية"]))
            if days < -365 or days > 730:
                raise SahlError("أيام الفحص لازم -365..730", line)
            done = bool(r["تم"])
            out.append({"اسم": r["اسم"], "أيام_باقية": days,
                        "تم": done, "متأخر": days < 0 and not done})
        return out
    raise SahlError(f"{label} مش مكون قائمة", line)


class _Missing:
    pass


_MISSING = _Missing()


def _literal(node):
    kind = node[0]
    if kind in ("num", "str", "bool"):
        return node[1]
    if kind == "null":
        return None
    if kind == "list":
        vals = [_literal(i) for i in node[1]]
        return _MISSING if any(v is _MISSING for v in vals) else vals
    if kind == "dict":
        out = {}
        for k, v in node[1]:
            key, val = _literal(k), _literal(v)
            if key is _MISSING or val is _MISSING:
                return _MISSING
            out[key] = val
        return out
    if kind == "unary" and node[1] == "-":
        val = _literal(node[2])
        return -val if isinstance(val, (int, float)) else _MISSING
    return _MISSING


def check_wave_ej(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات EJ."""
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                comp = _BY_AR.get(name) or _BY_EN.get(name)
                if comp is None:
                    continue
                kind = comp["kind"]
                if kind in ("share", "goal", "index", "stack",
                            "board", "due") and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_wave_ej(comp, lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                elif kind == "picker" and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and _table(comp["table"], lit) < 0:
                        errors.append(SahlError(
                            f"{name} اختيار مش معروف «{lit}»", node[3]))
                elif kind == "code" and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, str) and lit \
                            and not _p_valid(lit):
                        errors.append(SahlError(
                            f"{comp['ar']} رمز مش صالح «{lit}»", node[3]))
                elif kind == "length" and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, (int, float)) and not \
                            comp["lo"] <= lit <= comp["hi"]:
                        errors.append(SahlError(
                            f"طول {comp['title']} اليدوي لازم "
                            f"{comp['lo']}..{comp['hi']}", node[3]))
                elif kind in ("session", "rent", "trip",
                              "composite") and len(args) > 1:
                    lit = _literal(args[1])
                    if isinstance(lit, (int, float)):
                        ok, msg = _card_first_ok(comp, lit)
                        if not ok:
                            errors.append(SahlError(msg, node[3]))


def _card_first_ok(comp, v):
    kind = comp["kind"]
    if kind == "session":
        return v > 0, f"حصص {comp['title']} لازم تكون موجبة"
    if kind == "rent":
        return 1 <= v <= comp["hours_max"], \
            f"ساعات {comp['title']} لازم 1..{comp['hours_max']}"
    return 1 <= v <= comp["people_max"], \
        f"أشخاص {comp['title']} لازم 1..{comp['people_max']}"


def _card_fields(comp):
    kind = comp["kind"]
    if kind == "session":
        return ["حصص", "حضر", "سعر"], list(comp["defaults"])
    if kind == "rent":
        return (["ساعات", "سعر_ساعة", comp["unit"][0], comp["toggle"]],
                [2, 0, 1, False])
    if kind == "trip":
        return ["أشخاص", "سعر_شخص", "عربون", "مؤكد"], [2, 0, 0, False]
    return (["مشاركون", "سعر_مشارك", "جولات", "سعر_جولة", "جاهز"],
            [4, 0, 0, 0, False])


def _validate_card(comp, s, line):
    def need(cond, msg):
        if not cond:
            raise SahlError(msg, line)
    kind, title = comp["kind"], comp["title"]
    if kind == "session":
        need(_num(s["حصص"]) > 0, f"حصص {title} لازم تكون موجبة")
        need(0 <= _num(s["حضر"]) <= _num(s["حصص"]),
             f"حصص {title} المحضورة لازم بين صفر والكل")
        need(_num(s["سعر"]) >= 0, f"سعر {title} ماينفعش سالباً")
    elif kind == "rent":
        need(1 <= _num(s["ساعات"]) <= comp["hours_max"],
             f"ساعات {title} لازم 1..{comp['hours_max']}")
        need(_num(s["سعر_ساعة"]) >= 0
             and _num(s[comp["unit"][0]]) > 0,
             f"سعر ساعة {title} وعدد الوحدات لازم موجبين")
    elif kind == "trip":
        need(1 <= _num(s["أشخاص"]) <= comp["people_max"],
             f"أشخاص {title} لازم 1..{comp['people_max']}")
        need(_num(s["سعر_شخص"]) >= 0,
             f"سعر شخص {title} ماينفعش سالباً")
        need(0 <= _num(s["عربون"])
             <= _p_trip_total(s["أشخاص"], s["سعر_شخص"]),
             f"عربون {title} لازم بين صفر والإجمالي")
    elif kind == "composite":
        need(1 <= _num(s["مشاركون"]) <= comp["people_max"],
             f"مشاركو {title} لازم 1..{comp['people_max']}")
        need(_num(s["سعر_مشارك"]) >= 0 and _num(s["جولات"]) >= 0
             and _num(s["سعر_جولة"]) >= 0,
             f"أسعار {title} وجولاته ماينفعش سالبة")


def _card_value(comp, s):
    kind = comp["kind"]
    if kind == "session":
        return {"عنوان": s["عنوان"], "حصص": int(_num(s["حصص"])),
                "حضر": int(_num(s["حضر"])),
                "باقية": _p_left(s["حصص"], s["حضر"]),
                "سعر_حصة": _p_price(s["سعر"], s["حصص"]),
                "نسبة": _percent(s["حضر"], s["حصص"])}
    if kind == "rent":
        unit = comp["unit"][0]
        return {"عنوان": s["عنوان"], "ساعات": int(_num(s["ساعات"])),
                unit: int(_num(s[unit])),
                "إجمالي": _p_total3(s["ساعات"], s["سعر_ساعة"], s[unit]),
                "نصيب": _p_share3(s["ساعات"], s["سعر_ساعة"], s[unit]),
                comp["toggle"]: bool(s.get(comp["toggle"]))}
    if kind == "trip":
        total = _p_trip_total(s["أشخاص"], s["سعر_شخص"])
        return {"عنوان": s["عنوان"], "أشخاص": int(_num(s["أشخاص"])),
                "إجمالي": total, "عربون": _norm(_num(s["عربون"])),
                "باقي": _p_trip_balance(s["أشخاص"], s["سعر_شخص"],
                                        s["عربون"]),
                "نسبة_عربون": _percent(s["عربون"], total),
                "مؤكد": bool(s.get("مؤكد"))}
    return {"عنوان": s["عنوان"],
            "مشاركون": int(_num(s["مشاركون"])),
            "جولات": int(_num(s["جولات"])),
            "إجمالي": _p_total4(s["مشاركون"], s["سعر_مشارك"],
                                 s["جولات"], s["سعر_جولة"]),
            "نصيب_مشارك": _p_share4(s["مشاركون"], s["سعر_مشارك"],
                                     s["جولات"], s["سعر_جولة"]),
            "جاهز": bool(s.get("جاهز"))}


def _card_metric(comp, s):
    kind = comp["kind"]
    if kind == "session":
        return _p_left(s["حصص"], s["حضر"])
    if kind == "rent":
        return _p_total3(s["ساعات"], s["سعر_ساعة"], s[comp["unit"][0]])
    if kind == "trip":
        return _p_trip_balance(s["أشخاص"], s["سعر_شخص"], s["عربون"])
    return _p_total4(s["مشاركون"], s["سعر_مشارك"],
                     s["جولات"], s["سعر_جولة"])


def make_wave_ej_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم وصور APK بس."""
    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}",
                line)

    def show(text):
        if out is not None:
            print(text, file=out)

    def handle(kind, **kw):
        h = {"__uiCT": kind}
        h.update(kw)
        return h

    def as_handle(v, comp, name, line):
        if isinstance(v, dict) and v.get("__uiCT") == comp["ar"]:
            return v
        raise SahlError(
            f"«{name}» محتاجة مكون {comp['ar']} من دالة إنشائه", line)

    def fire(h, value, line):
        cb = h.get("__cb")
        if cb is not None and call_value is not None:
            call_value(cb, [value], line)

    def split_cb(a):
        if a and not isinstance(a[-1], (str, int, float, bool, list,
                                        dict, type(None))):
            return a[:-1], a[-1]
        return a, None

    def set_value(h, key, value, line):
        if h.get(key) != value:
            h[key] = value
            fire(h, value, line)
        return value

    def index_of(titles, value, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def length_dict(comp, v):
        if v is None:
            return {"قيمة": None, "وصف": "غير محسوبة",
                    "باقي": None, "مدخلة": False}
        return {"قيمة": v, "وصف": _p_length_label(comp)(v),
                "باقي": _p_length_left(comp)(v), "مدخلة": True}

    def parse_length(comp, value, line):
        if value is None or _text(value).strip() == "":
            return None
        if isinstance(value, str) and not re.fullmatch(
                r"\d+(\.\d+)?",
                value.strip().translate(_ARABIC_DIGITS)):
            raise SahlError(
                f"طول {comp['title']} لازم رقماً بين "
                f"{comp['lo']} و{comp['hi']}", line)
        v = _num(value)
        if v < comp["lo"] or v > comp["hi"]:
            raise SahlError(
                f"طول {comp['title']} اليدوي لازم "
                f"{comp['lo']}..{comp['hi']}", line)
        return _norm(v)

    def make_create(comp):
        kind = comp["kind"]

        def create(a, line):
            if kind in ("share", "goal", "index", "stack",
                        "board", "due"):
                arity(a, 1, 2, comp["ar"], line)
                a, cb = split_cb(a)
                if not a:
                    raise SahlError(f"{comp['ar']} محتاجة بيانات", line)
                words = validate_wave_ej(comp, a[0], line)
                show(f"[{comp['ar']}: {len(words)} عنصراً — العرض في APK]")
                return handle(comp["ar"], value=words, __cb=cb)
            if kind == "picker":
                arity(a, 1, 3, comp["ar"], line)
                a, cb = split_cb(a)
                labels = [n for n, _v in comp["table"]]
                title = _text(a[0]) if a else comp["ar"]
                chosen = _text(a[1]) if len(a) > 1 and a[1] else labels[1]
                if chosen not in labels:
                    raise SahlError(
                        f"{comp['ar']} اختيار مش معروف «{chosen}»", line)
                show(f"[{comp['ar']}: {title} = {chosen}]")
                return handle(comp["ar"], title=title, value=chosen,
                              __cb=cb)
            if kind == "code":
                arity(a, 1, 3, comp["ar"], line)
                a, cb = split_cb(a)
                title = _text(a[0])
                raw = _text(a[1]) if len(a) > 1 and a[1] else ""
                value = _p_normalize(raw) if raw else ""
                if raw and not value:
                    raise SahlError(
                        f"رمز {comp['title']} لازم بصيغة AB1234", line)
                show(f"[{comp['ar']}: {title} = {value or 'فاضي'}]")
                return handle(comp["ar"], title=title, value=value,
                              __cb=cb)
            if kind == "length":
                arity(a, 1, 3, comp["ar"], line)
                a, cb = split_cb(a)
                title = _text(a[0])
                v = parse_length(comp, a[1], line) if len(a) > 1 else None
                show(f"[{comp['ar']}: {title} = "
                     f"{length_dict(comp, v)['وصف']}]")
                return handle(comp["ar"], title=title, value=v, __cb=cb)
            fields, defaults = _card_fields(comp)
            arity(a, 1, len(fields) + 3, comp["ar"], line)
            a, cb = split_cb(a)
            if not a:
                raise SahlError(f"{comp['ar']} محتاجة عنواناً", line)
            title = _text(a[0])
            rest = list(a[1:])
            image = ""
            if len(rest) > len(fields) and isinstance(rest[-1], str):
                image = rest.pop()
            state = {"عنوان": title, "صورة": image}
            for i, field in enumerate(fields):
                state[field] = rest[i] if i < len(rest) else defaults[i]
            _validate_card(comp, state, line)
            show(f"[{comp['ar']}: {title} — العرض في APK]")
            return handle(comp["ar"], state=state, __cb=cb)
        return create

    def make_value(comp):
        kind = comp["kind"]

        def value(a, line):
            arity(a, 1, 1, comp["value"][0], line)
            h = as_handle(a[0], comp, comp["value"][0], line)
            if kind in ("share", "goal", "index", "stack",
                        "board", "due"):
                return copy.deepcopy(h["value"])
            if kind in ("picker", "code"):
                return h["value"]
            if kind == "length":
                return length_dict(comp, h["value"])
            return _card_value(comp, h["state"])
        return value

    def make_action(comp):
        kind = comp["kind"]

        def action(a, line):
            name = comp["action"][0]
            if kind in ("share", "goal", "index", "stack"):
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                words = validate_wave_ej(comp, a[1], line)
                h["value"] = words
                fire(h, copy.deepcopy(words), line)
                return copy.deepcopy(words)
            if kind == "picker":
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                labels = [n for n, _v in comp["table"]]
                chosen = labels[index_of(labels, a[1], line, comp["ar"])] \
                    if isinstance(a[1], (int, float)) \
                    and not isinstance(a[1], bool) else _text(a[1])
                if chosen not in labels:
                    raise SahlError(
                        f"{comp['ar']} اختيار مش معروف «{chosen}»", line)
                return set_value(h, "value", chosen, line)
            if kind == "code":
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                raw = _text(a[1])
                value = _p_normalize(raw) if raw else ""
                if raw and not value:
                    raise SahlError(
                        f"رمز {comp['title']} لازم بصيغة AB1234", line)
                return set_value(h, "value", value, line)
            if kind == "length":
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                v = parse_length(comp, a[1], line)
                if h["value"] != v:
                    h["value"] = v
                    fire(h, length_dict(comp, v), line)
                return length_dict(comp, v)
            if kind == "board":
                arity(a, 2, 3, name, line)
                h = as_handle(a[0], comp, name, line)
                titles = [r["اسم"] for r in h["value"]]
                item = h["value"][index_of(titles, a[1], line, name)]
                amount = int(_num(a[2])) if len(a) > 2 else 1
                if amount <= 0:
                    raise SahlError(f"{name} الكمية لازم موجبة", line)
                (tf, _te), (df, _de) = comp["fields"]
                item[df] = min(int(_num(item[tf])),
                               int(_num(item[df])) + amount)
                h["value"] = validate_wave_ej(comp, h["value"], line)
                fire(h, copy.deepcopy(h["value"]), line)
                return copy.deepcopy(h["value"])
            if kind == "due":
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                titles = [r["اسم"] for r in h["value"]]
                item = h["value"][index_of(titles, a[1], line, name)]
                item["تم"] = not item["تم"]
                h["value"] = validate_wave_ej(comp, h["value"], line)
                fire(h, copy.deepcopy(h["value"]), line)
                return copy.deepcopy(h["value"])
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], comp, name, line)
            s = h["state"]
            if kind == "session":
                s["حضر"] = min(int(_num(s["حصص"])),
                                int(_num(s["حضر"])) + 1)
                result = _card_value(comp, s)
                fire(h, result, line)
                return result
            field = comp["toggle"] if kind == "rent" else \
                "مؤكد" if kind == "trip" else "جاهز"
            s[field] = not s.get(field, False)
            fire(h, s[field], line)
            return s[field]
        return action

    def make_metric(comp):
        kind = comp["kind"]

        def metric(a, line):
            arity(a, 1, 1, comp["metric"][0], line)
            h = as_handle(a[0], comp, comp["metric"][0], line)
            if kind in ("share", "goal", "index", "stack"):
                key = {"share": "نسبة", "goal": "فرق",
                       "stack": "مجموع"}.get(kind)                     or comp["field"][0]
                words = h["value"]
                if kind == "goal":
                    best = max(words,
                               key=lambda r: abs(_num(r[key])))
                else:
                    best = max(words, key=lambda r: _num(r[key]))
                return copy.deepcopy(best)
            if kind == "picker":
                return _table(comp["table"], h["value"])
            if kind == "code":
                return _p_valid(h["value"])
            if kind == "length":
                return length_dict(comp, h["value"])["وصف"]
            if kind == "board":
                return _p_missing(comp["fields"])(h["value"])
            if kind == "due":
                return _p_overdue(h["value"])
            return _card_metric(comp, h["state"])
        return metric

    builtins = {}
    for comp in _COMPONENTS:
        builtins[comp["ar"]] = make_create(comp)
        builtins[comp["en"]] = builtins[comp["ar"]]
        for slot, maker in (("value", make_value),
                            ("action", make_action),
                            ("metric", make_metric)):
            fn = maker(comp)
            builtins[comp[slot][0]] = fn
            builtins[comp[slot][1]] = fn

    def pure(fn, count, name):
        def run(a, line):
            arity(a, count, count, name, line)
            return fn(*a)
        return run

    for ar, (fn, count, en) in _PURE.items():
        builtins[ar] = pure(fn, count, ar)
        builtins[en] = builtins[ar]
    builtins["مكونات_أندرويد_إي_جي"] = pure(
        lambda: list(ANDROID_EJ_COMPONENTS), 0, "مكونات_أندرويد_إي_جي")
    builtins["android_ej_components"] = builtins["مكونات_أندرويد_إي_جي"]
    return builtins
