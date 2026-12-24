"""موجة ED — أندرويد وتصميم: 24 مكوناً جديداً (4 رسوم Canvas،
4 منتقيات تصميم، حقلان، 7 بطاقات و7 لوحات زجاجية) بمواضيع
جديدة: ساعات برج قروية وبحيرات أفريقيا وخلجان صخرية ورقص نوبي
ومتحف ألعاب خشبية ومهرجان تمر واحات وخرائط بحرية ومنارة حجرية
وحارس منارة وعصا دفع قارب قنوات ونحت أبنوسي واقتران كواكب
وعرائس ورقية وطوابع بريدية وفخار فيومي وأعشاب جبلية وسجاد
حريري وبراكين جزر وطائرة شراعية وأصداف بحرية وكروكيه ومذنبات
خافتة ودوبلاج رسوم وحبال رافعات موانئ.
نفس الدلالات في runtime/com/sahl/runtime/SahlWaveED.java.

حدود صادقة: المفسر مابيرسمش Canvas ولا بيعرض صور أصول — بيحتفظ
بحالة المكون وبينادي الرد عند التغيير وبيطبع سطر معاينة؛ الرسم
واللمس والصور الحقيقية في APK بس. البطاقات واللوحات حالة وردود
من بيانات معطاة، مش حجز ولا تأجير ولا فحص ولا خدمة حقيقية،
ومؤشر وضوح المياه وساعات التدريب أرقام معطاة مش قياس فعلي ولا
تتبع تدريب. المنتقيات قيم dp معلنة تطبقها على مكوناتك، ورمز
حارس المنارة تنسيق شكلي AB1234 مش عضوية ولا تحقق من جهة، وطول
عصا دفع القارب رقم مدخل يدوياً بالسنتيمتر ومرجع معلن 250 سم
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

__all__ = ["WAVE_ED_ARITY", "WAVE_ED_CONTAINER", "check_wave_ed",
           "make_wave_ed_builtins", "ANDROID_ED_COMPONENTS",
           "validate_wave_ed"] + ['village_clock_tower_budget_total', 'village_clock_tower_budget_share', 'village_clock_tower_budget_label', 'africa_great_lakes_diff', 'africa_great_lakes_percent', 'africa_great_lakes_direction', 'rocky_bays_clarity_gain', 'rocky_bays_clarity_level', 'rocky_bays_clarity_average', 'nubian_dance_training_day_total', 'nubian_dance_drill_share', 'nubian_dance_training_day_state', 'old_wooden_toys_museum_width_dp', 'oasis_dates_festival_card_radius_dp', 'rare_nautical_maps_library_padding_dp', 'stone_lighthouse_panel_icon_size_dp', 'normalize_coastal_lighthouse_keeper_code', 'is_valid_coastal_lighthouse_keeper_code', 'coastal_lighthouse_keeper_code_number', 'narrow_canal_boat_pole_length_label', 'narrow_canal_boat_pole_length_left', 'ebony_carving_sessions_left', 'ebony_carving_session_price', 'planets_conjunction_kit_missing', 'planets_conjunction_kit_percent', 'paper_puppets_theatre_total', 'paper_puppets_theatre_share', 'postage_stamps_drawers_missing', 'postage_stamps_drawers_percent', 'fayoum_pottery_sessions_left', 'fayoum_pottery_session_price', 'mountain_herbs_boxes_missing', 'mountain_herbs_boxes_percent', 'silk_carpet_weaving_sessions_left', 'silk_carpet_weaving_session_price', 'island_volcanoes_names_missing', 'island_volcanoes_names_percent', 'coastal_glider_trip_total', 'coastal_glider_trip_balance', 'sea_shells_samples_missing', 'sea_shells_samples_percent', 'croquet_court_total', 'croquet_court_player_share', 'faint_comets_kit_missing', 'faint_comets_kit_percent', 'cartoon_dubbing_studio_total', 'cartoon_dubbing_studio_share', 'harbor_crane_ropes_checks_overdue', 'harbor_crane_rope_check_next']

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
    """رمز حارس منارة شكلي AB1234؛ مش عضوية ولا تحقق من جهة."""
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


_COMPONENTS = [{'kind': 'share', 'key': 'clock_tower', 'ar': 'رسم_ميزانية_ترميم_ساعات_برج_قروية', 'en': 'village_clock_tower_restoration_budget_chart', 'java': 'villageClockTowerRestorationBudgetChart', 'title': 'ميزانية ترميم ساعات برج قروية', 'icon': 'schedule', 'field': ('مبلغ', 'amount'), 'value': ('قيمة_ميزانية_ترميم_ساعات_برج', 'village_clock_tower_budget_value', 'villageClockTowerBudgetValue'), 'action': ('حدث_ميزانية_ترميم_ساعات_برج', 'update_village_clock_tower_budget', 'updateVillageClockTowerBudget'), 'metric': ('أكبر_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_biggest', 'villageClockTowerBudgetBiggest'), 'pure': [('إجمالي_ميزانية_ترميم_ساعات_برج', 'village_clock_tower_budget_total', 'villageClockTowerBudgetTotal', 1, 'share_total'), ('حصة_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_share', 'villageClockTowerBudgetShare', 2, 'share'), ('وصف_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_label', 'villageClockTowerBudgetLabel', 2, 'share_label')]}, {'kind': 'goal', 'key': 'africa_lakes', 'ar': 'رسم_هدف_حفظ_أسماء_بحيرات_أفريقيا_العظمى', 'en': 'africa_great_lakes_names_goal_chart', 'java': 'africaGreatLakesNamesGoalChart', 'title': 'هدف حفظ أسماء بحيرات أفريقيا العظمى', 'icon': 'menu_book', 'value': ('قيمة_هدف_بحيرات_أفريقيا', 'africa_great_lakes_goal_value', 'africaGreatLakesGoalValue'), 'action': ('حدث_هدف_بحيرات_أفريقيا', 'update_africa_great_lakes_goal', 'updateAfricaGreatLakesGoal'), 'metric': ('أكبر_فرق_بحيرة_أفريقية', 'africa_great_lakes_goal_best', 'africaGreatLakesGoalBest'), 'pure': [('فرق_بحيرات_أفريقيا', 'africa_great_lakes_diff', 'africaGreatLakesDiff', 2, 'diff'), ('نسبة_انحراف_بحيرة_أفريقية', 'africa_great_lakes_percent', 'africaGreatLakesPercent', 2, 'goal_percent'), ('اتجاه_انحراف_بحيرة_أفريقية', 'africa_great_lakes_direction', 'africaGreatLakesDirection', 2, 'direction')]}, {'kind': 'index', 'key': 'rocky_bays', 'ar': 'رسم_مؤشر_وضوح_مياه_خلجان_صخرية', 'en': 'rocky_bays_water_clarity_chart', 'java': 'rockyBaysWaterClarityChart', 'title': 'مؤشر وضوح مياه خلجان صخرية', 'icon': 'water_drop', 'field': ('مؤشر', 'index'), 'value': ('قيمة_وضوح_مياه_خلجان', 'rocky_bays_clarity_value', 'rockyBaysClarityValue'), 'action': ('حدث_وضوح_مياه_خلجان', 'update_rocky_bays_clarity', 'updateRockyBaysClarity'), 'metric': ('أعلى_وضوح_مياه_خلجان', 'rocky_bays_clarity_top', 'rockyBaysClarityTop'), 'pure': [('تغير_وضوح_مياه_خلجان', 'rocky_bays_clarity_gain', 'rockyBaysClarityGain', 2, 'gain'), ('مستوى_وضوح_مياه_خلجان', 'rocky_bays_clarity_level', 'rockyBaysClarityLevel', 1, 'level'), ('متوسط_وضوح_مياه_خلجان', 'rocky_bays_clarity_average', 'rockyBaysClarityAverage', 1, 'average')]}, {'kind': 'stack', 'key': 'nubian_dance', 'ar': 'رسم_ساعات_تدريب_رقص_فلكلوري_نوبي', 'en': 'nubian_folklore_dance_training_chart', 'java': 'nubianFolkloreDanceTrainingChart', 'title': 'ساعات تدريب رقص فلكلوري نوبي', 'icon': 'music_note', 'fields': [('تدريب_رقص', 'dance_drill'), ('تدريب_إيقاع', 'rhythm_drill')], 'share_key': 'حصة_تدريب_رقص_نوبي', 'thresholds': [6, 4.5, 3], 'value': ('قيمة_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_value', 'nubianDanceTrainingValue'), 'action': ('حدث_تدريب_رقص_نوبي', 'update_nubian_dance_training', 'updateNubianDanceTraining'), 'metric': ('أعلى_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_peak_day', 'nubianDanceTrainingPeakDay'), 'pure': [('مجموع_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_day_total', 'nubianDanceTrainingDayTotal', 2, 'total2'), ('حصة_تدريب_رقص_نوبي', 'nubian_dance_drill_share', 'nubianDanceDrillShare', 2, 'share2'), ('حالة_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_day_state', 'nubianDanceTrainingDayState', 2, 'state2')]}, {'kind': 'picker', 'key': 'wooden_toys_museum', 'ar': 'منتقي_عرض_واجهة_متحف_ألعاب_خشبية_قديمة', 'en': 'old_wooden_toys_museum_facade_width_picker', 'java': 'oldWoodenToysMuseumFacadeWidthPicker', 'title': 'عرض واجهة متحف ألعاب خشبية قديمة', 'icon': 'tune', 'table': [('مدمجة', 300), ('متوازنة', 340), ('مريحة', 380), ('طويلة', 420)], 'value': ('قيمة_عرض_متحف_ألعاب_خشبية', 'old_wooden_toys_museum_width_value', 'oldWoodenToysMuseumWidthValue'), 'action': ('عين_عرض_متحف_ألعاب_خشبية', 'set_old_wooden_toys_museum_width', 'setOldWoodenToysMuseumWidth'), 'metric': ('عرض_متحف_ألعاب_خشبية_منتقي', 'old_wooden_toys_museum_width_of', 'oldWoodenToysMuseumWidthOf'), 'pure': [('عرض_متحف_ألعاب_خشبية_قيمة', 'old_wooden_toys_museum_width_dp', 'oldWoodenToysMuseumWidthDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'oasis_dates_festival', 'ar': 'منتقي_استدارة_بطاقة_مهرجان_تمر_واحات', 'en': 'oasis_dates_festival_card_radius_picker', 'java': 'oasisDatesFestivalCardRadiusPicker', 'title': 'استدارة بطاقة مهرجان تمر واحات', 'icon': 'celebration', 'table': [('هادئة', 10), ('متوازنة', 16), ('مستديرة', 22), ('دائرية', 28)], 'value': ('قيمة_استدارة_بطاقة_مهرجان_تمر', 'oasis_dates_festival_card_radius_value', 'oasisDatesFestivalCardRadiusValue'), 'action': ('عين_استدارة_بطاقة_مهرجان_تمر', 'set_oasis_dates_festival_card_radius', 'setOasisDatesFestivalCardRadius'), 'metric': ('استدارة_بطاقة_مهرجان_تمر_منتقي', 'oasis_dates_festival_card_radius_of', 'oasisDatesFestivalCardRadiusOf'), 'pure': [('استدارة_بطاقة_مهرجان_تمر_قيمة', 'oasis_dates_festival_card_radius_dp', 'oasisDatesFestivalCardRadiusDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'nautical_maps_library', 'ar': 'منتقي_حشوة_قائمة_مكتبة_خرائط_بحرية_نادرة', 'en': 'rare_nautical_maps_library_list_padding_picker', 'java': 'rareNauticalMapsLibraryListPaddingPicker', 'title': 'حشوة قائمة مكتبة خرائط بحرية نادرة', 'icon': 'map', 'table': [('مدمجة', 10), ('متوازنة', 14), ('مريحة', 18), ('طويلة', 22)], 'value': ('قيمة_حشوة_قائمة_مكتبة_خرائط_بحرية', 'rare_nautical_maps_library_padding_value', 'rareNauticalMapsLibraryPaddingValue'), 'action': ('عين_حشوة_قائمة_مكتبة_خرائط_بحرية', 'set_rare_nautical_maps_library_padding', 'setRareNauticalMapsLibraryPadding'), 'metric': ('حشوة_قائمة_مكتبة_خرائط_بحرية_منتقي', 'rare_nautical_maps_library_padding_of', 'rareNauticalMapsLibraryPaddingOf'), 'pure': [('حشوة_قائمة_مكتبة_خرائط_بحرية_قيمة', 'rare_nautical_maps_library_padding_dp', 'rareNauticalMapsLibraryPaddingDp', 1, 'dp')]}, {'kind': 'picker', 'key': 'stone_lighthouse_panel', 'ar': 'منتقي_حجم_أيقونة_لوحة_منارة_ساحلية_حجرية', 'en': 'stone_coastal_lighthouse_panel_icon_size_picker', 'java': 'stoneCoastalLighthousePanelIconSizePicker', 'title': 'حجم أيقونة لوحة منارة ساحلية حجرية', 'icon': 'lightbulb', 'table': [('صغير', 18), ('متوازن', 22), ('كبير', 26), ('ضخم', 30)], 'value': ('قيمة_حجم_أيقونة_لوحة_منارة_حجرية', 'stone_lighthouse_panel_icon_size_value', 'stoneLighthousePanelIconSizeValue'), 'action': ('عين_حجم_أيقونة_لوحة_منارة_حجرية', 'set_stone_lighthouse_panel_icon_size', 'setStoneLighthousePanelIconSize'), 'metric': ('حجم_أيقونة_لوحة_منارة_حجرية_منتقي', 'stone_lighthouse_panel_icon_size_of', 'stoneLighthousePanelIconSizeOf'), 'pure': [('حجم_أيقونة_لوحة_منارة_حجرية_قيمة', 'stone_lighthouse_panel_icon_size_dp', 'stoneLighthousePanelIconSizeDp', 1, 'dp')]}, {'kind': 'code', 'key': 'lighthouse_keeper', 'ar': 'حقل_رمز_حارس_منارة_ساحلية', 'en': 'coastal_lighthouse_keeper_code_input', 'java': 'coastalLighthouseKeeperCodeInput', 'title': 'رمز حارس منارة ساحلية', 'icon': 'key', 'value': ('قيمة_رمز_حارس_منارة', 'coastal_lighthouse_keeper_code_value', 'coastalLighthouseKeeperCodeValue'), 'action': ('عين_رمز_حارس_منارة', 'set_coastal_lighthouse_keeper_code', 'setCoastalLighthouseKeeperCode'), 'metric': ('هل_رمز_حارس_منارة_صحيح', 'coastal_lighthouse_keeper_code_valid', 'coastalLighthouseKeeperCodeValid'), 'pure': [('نظف_رمز_حارس_منارة', 'normalize_coastal_lighthouse_keeper_code', 'normalizeCoastalLighthouseKeeperCode', 1, 'normalize'), ('هل_رمز_حارس_منارة_شكلي', 'is_valid_coastal_lighthouse_keeper_code', 'isValidCoastalLighthouseKeeperCode', 1, 'valid'), ('رقم_رمز_حارس_منارة', 'coastal_lighthouse_keeper_code_number', 'coastalLighthouseKeeperCodeNumber', 1, 'code_number')]}, {'kind': 'length', 'key': 'canal_pole', 'ar': 'حقل_طول_عصا_دفع_قارب_قنوات_ضيقة', 'en': 'narrow_canal_boat_pole_length_input', 'java': 'narrowCanalBoatPoleLengthInput', 'title': 'طول عصا دفع قارب قنوات ضيقة', 'icon': 'straighten', 'lo': 180, 'hi': 320, 'ref': 250, 'bands': [210, 250, 290], 'value': ('قيمة_طول_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_value', 'narrowCanalBoatPoleLengthValue'), 'action': ('عين_طول_عصا_دفع_قارب', 'set_narrow_canal_boat_pole_length', 'setNarrowCanalBoatPoleLength'), 'metric': ('وصف_طول_عصا_دفع_قارب_حقل', 'narrow_canal_boat_pole_length_label_of', 'narrowCanalBoatPoleLengthLabelOf'), 'pure': [('وصف_طول_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_label', 'narrowCanalBoatPoleLengthLabel', 1, 'length_label'), ('باقي_عن_مرجع_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_left', 'narrowCanalBoatPoleLengthLeft', 1, 'length_left')]}, {'kind': 'session', 'key': 'ebony_carving', 'ar': 'بطاقة_حصص_تعليم_نحت_خشب_أبنوسي', 'en': 'ebony_wood_carving_lessons_card', 'java': 'ebonyWoodCarvingLessonsCard', 'title': 'حصص تعليم نحت خشب أبنوسي', 'icon': 'carpenter', 'defaults': [14, 0, 0], 'value': ('قيمة_نحت_أبنوسي', 'ebony_carving_value', 'ebonyCarvingValue'), 'action': ('احضر_حصة_نحت_أبنوسي', 'attend_ebony_carving', 'attendEbonyCarving'), 'metric': ('باقي_نحت_أبنوسي_بطاقة', 'ebony_carving_left_of', 'ebonyCarvingLeftOf'), 'pure': [('نحت_أبنوسي_باقية', 'ebony_carving_sessions_left', 'ebonyCarvingSessionsLeft', 2, 'left'), ('سعر_نحت_أبنوسي', 'ebony_carving_session_price', 'ebonyCarvingSessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'planets_conjunction', 'ar': 'لوحة_تجهيز_عدة_مراقبة_اقتران_كواكب_فجرية', 'en': 'dawn_planets_conjunction_kit_board', 'java': 'dawnPlanetsConjunctionKitBoard', 'title': 'عدة مراقبة اقتران كواكب فجرية', 'icon': 'telescope', 'fields': [('عدد', 'count'), ('جاهز', 'ready')], 'default_total': 5, 'value': ('قيمة_عدة_اقتران_كواكب', 'planets_conjunction_kit_value', 'planetsConjunctionKitValue'), 'action': ('جهز_غرض_اقتران_كواكب', 'advance_planets_conjunction_kit', 'advancePlanetsConjunctionKit'), 'metric': ('ناقص_عدة_اقتران_كواكب_لوحة', 'planets_conjunction_kit_missing_of', 'planetsConjunctionKitMissingOf'), 'pure': [('عدة_اقتران_كواكب_ناقصة', 'planets_conjunction_kit_missing', 'planetsConjunctionKitMissing', 1, 'missing'), ('نسبة_عدة_اقتران_كواكب', 'planets_conjunction_kit_percent', 'planetsConjunctionKitPercent', 1, 'board_percent')]}, {'kind': 'rent', 'key': 'paper_puppets', 'ar': 'بطاقة_استئجار_مسرح_عرائس_ورقية_ملونة', 'en': 'colorful_paper_puppets_theatre_card', 'java': 'colorfulPaperPuppetsTheatreCard', 'title': 'مسرح عرائس ورقية ملونة', 'icon': 'theater_comedy', 'unit': ('قاعات', 'halls'), 'toggle': 'جاهز', 'hours_max': 10, 'value': ('قيمة_مسرح_عرائس_ورقية', 'paper_puppets_theatre_value', 'paperPuppetsTheatreValue'), 'action': ('بدل_جاهزية_مسرح_عرائس', 'toggle_paper_puppets_theatre_ready', 'togglePaperPuppetsTheatreReady'), 'metric': ('إجمالي_مسرح_عرائس_ورقية_بطاقة', 'paper_puppets_theatre_total_of', 'paperPuppetsTheatreTotalOf'), 'pure': [('إجمالي_مسرح_عرائس_ورقية', 'paper_puppets_theatre_total', 'paperPuppetsTheatreTotal', 3, 'total3'), ('نصيب_مسرح_عرائس_ورقية', 'paper_puppets_theatre_share', 'paperPuppetsTheatreShare', 3, 'share3')]}, {'kind': 'board', 'key': 'stamps_drawers', 'ar': 'لوحة_تنظيم_أدراج_طوابع_بريدية_تذكارية', 'en': 'commemorative_postage_stamps_drawers_board', 'java': 'commemorativePostageStampsDrawersBoard', 'title': 'أدراج طوابع بريدية تذكارية', 'icon': 'mail', 'fields': [('أدراج', 'drawers'), ('مرتبة', 'sorted')], 'default_total': 6, 'value': ('قيمة_أدراج_طوابع_بريدية', 'postage_stamps_drawers_value', 'postageStampsDrawersValue'), 'action': ('رتب_درج_طوابع_بريدية', 'advance_postage_stamps_drawers', 'advancePostageStampsDrawers'), 'metric': ('ناقص_أدراج_طوابع_بريدية_لوحة', 'postage_stamps_drawers_missing_of', 'postageStampsDrawersMissingOf'), 'pure': [('أدراج_طوابع_بريدية_ناقصة', 'postage_stamps_drawers_missing', 'postageStampsDrawersMissing', 1, 'missing'), ('نسبة_أدراج_طوابع_بريدية', 'postage_stamps_drawers_percent', 'postageStampsDrawersPercent', 1, 'board_percent')]}, {'kind': 'session', 'key': 'fayoum_pottery', 'ar': 'بطاقة_ورش_صناعة_فخار_فيومي', 'en': 'fayoum_pottery_making_workshops_card', 'java': 'fayoumPotteryMakingWorkshopsCard', 'title': 'ورش صناعة فخار فيومي', 'icon': 'palette', 'defaults': [18, 0, 0], 'value': ('قيمة_فخار_فيومي', 'fayoum_pottery_value', 'fayoumPotteryValue'), 'action': ('احضر_ورشة_فخار_فيومي', 'attend_fayoum_pottery', 'attendFayoumPottery'), 'metric': ('باقي_فخار_فيومي_بطاقة', 'fayoum_pottery_left_of', 'fayoumPotteryLeftOf'), 'pure': [('فخار_فيومي_باقية', 'fayoum_pottery_sessions_left', 'fayoumPotterySessionsLeft', 2, 'left'), ('سعر_فخار_فيومي', 'fayoum_pottery_session_price', 'fayoumPotterySessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'mountain_herbs', 'ar': 'لوحة_جرد_صناديق_أعشاب_طبية_جبلية', 'en': 'mountain_medicinal_herbs_boxes_board', 'java': 'mountainMedicinalHerbsBoxesBoard', 'title': 'صناديق أعشاب طبية جبلية', 'icon': 'eco', 'fields': [('صناديق', 'boxes'), ('متوفر', 'available')], 'default_total': 12, 'value': ('قيمة_صناديق_أعشاب_جبلية', 'mountain_herbs_boxes_value', 'mountainHerbsBoxesValue'), 'action': ('وفر_صندوق_أعشاب_جبلية', 'advance_mountain_herbs_boxes', 'advanceMountainHerbsBoxes'), 'metric': ('ناقص_صناديق_أعشاب_جبلية_لوحة', 'mountain_herbs_boxes_missing_of', 'mountainHerbsBoxesMissingOf'), 'pure': [('صناديق_أعشاب_جبلية_ناقصة', 'mountain_herbs_boxes_missing', 'mountainHerbsBoxesMissing', 1, 'missing'), ('نسبة_صناديق_أعشاب_جبلية', 'mountain_herbs_boxes_percent', 'mountainHerbsBoxesPercent', 1, 'board_percent')]}, {'kind': 'session', 'key': 'silk_carpet', 'ar': 'بطاقة_ورش_نسج_سجاد_حريري_يدوي', 'en': 'handmade_silk_carpet_weaving_workshops_card', 'java': 'handmadeSilkCarpetWeavingWorkshopsCard', 'title': 'ورش نسج سجاد حريري يدوي', 'icon': 'grid_view', 'defaults': [22, 0, 0], 'value': ('قيمة_سجاد_حريري', 'silk_carpet_weaving_value', 'silkCarpetWeavingValue'), 'action': ('احضر_ورشة_نسج_سجاد_حريري', 'attend_silk_carpet_weaving', 'attendSilkCarpetWeaving'), 'metric': ('باقي_سجاد_حريري_بطاقة', 'silk_carpet_weaving_left_of', 'silkCarpetWeavingLeftOf'), 'pure': [('سجاد_حريري_باقية', 'silk_carpet_weaving_sessions_left', 'silkCarpetWeavingSessionsLeft', 2, 'left'), ('سعر_سجاد_حريري', 'silk_carpet_weaving_session_price', 'silkCarpetWeavingSessionPrice', 2, 'price')]}, {'kind': 'board', 'key': 'island_volcanoes', 'ar': 'لوحة_متابعة_حفظ_أسماء_براكين_جزر_نائية', 'en': 'remote_island_volcanoes_names_board', 'java': 'remoteIslandVolcanoesNamesBoard', 'title': 'حفظ أسماء براكين جزر نائية', 'icon': 'volcano', 'fields': [('أسماء', 'names'), ('حفظت', 'mastered')], 'default_total': 28, 'value': ('قيمة_أسماء_براكين_جزر', 'island_volcanoes_names_value', 'islandVolcanoesNamesValue'), 'action': ('تقدم_اسم_بركان_جزيرة', 'advance_island_volcanoes_names', 'advanceIslandVolcanoesNames'), 'metric': ('ناقص_أسماء_براكين_جزر_لوحة', 'island_volcanoes_names_missing_of', 'islandVolcanoesNamesMissingOf'), 'pure': [('أسماء_براكين_جزر_ناقصة', 'island_volcanoes_names_missing', 'islandVolcanoesNamesMissing', 1, 'missing'), ('نسبة_أسماء_براكين_جزر', 'island_volcanoes_names_percent', 'islandVolcanoesNamesPercent', 1, 'board_percent')]}, {'kind': 'trip', 'key': 'glider_trip', 'ar': 'بطاقة_رحلة_طائرة_شراعية_خفيفة_ساحلية', 'en': 'coastal_light_glider_trip_card', 'java': 'coastalLightGliderTripCard', 'title': 'رحلة طائرة شراعية خفيفة ساحلية', 'icon': 'flight', 'people_max': 6, 'value': ('قيمة_رحلة_شراعية', 'coastal_glider_trip_value', 'coastalGliderTripValue'), 'action': ('بدل_تأكيد_رحلة_شراعية', 'toggle_coastal_glider_trip_confirm', 'toggleCoastalGliderTripConfirm'), 'metric': ('باقي_رحلة_شراعية_بطاقة', 'coastal_glider_trip_balance_of', 'coastalGliderTripBalanceOf'), 'pure': [('إجمالي_رحلة_شراعية', 'coastal_glider_trip_total', 'coastalGliderTripTotal', 2, 'trip_total'), ('باقي_حساب_رحلة_شراعية', 'coastal_glider_trip_balance', 'coastalGliderTripBalance', 3, 'trip_balance')]}, {'kind': 'board', 'key': 'sea_shells', 'ar': 'لوحة_ترتيب_عينات_أصداف_بحرية_ملونة', 'en': 'colorful_sea_shells_samples_board', 'java': 'colorfulSeaShellsSamplesBoard', 'title': 'عينات أصداف بحرية ملونة', 'icon': 'waves', 'fields': [('عينات', 'samples'), ('مرتبة', 'sorted')], 'default_total': 24, 'value': ('قيمة_عينات_أصداف_بحرية', 'sea_shells_samples_value', 'seaShellsSamplesValue'), 'action': ('رتب_عينة_صدفة_بحرية', 'advance_sea_shells_samples', 'advanceSeaShellsSamples'), 'metric': ('ناقص_عينات_أصداف_بحرية_لوحة', 'sea_shells_samples_missing_of', 'seaShellsSamplesMissingOf'), 'pure': [('عينات_أصداف_بحرية_ناقصة', 'sea_shells_samples_missing', 'seaShellsSamplesMissing', 1, 'missing'), ('نسبة_عينات_أصداف_بحرية', 'sea_shells_samples_percent', 'seaShellsSamplesPercent', 1, 'board_percent')]}, {'kind': 'composite', 'key': 'croquet_court', 'ar': 'بطاقة_حجز_ملعب_كروكيه_عشبي_هادئ', 'en': 'quiet_grass_croquet_court_card', 'java': 'quietGrassCroquetCourtCard', 'title': 'ملعب كروكيه عشبي هادئ', 'icon': 'sports_tennis', 'people_max': 16, 'value': ('قيمة_ملعب_كروكيه', 'croquet_court_value', 'croquetCourtValue'), 'action': ('بدل_جاهزية_ملعب_كروكيه', 'toggle_croquet_court_ready', 'toggleCroquetCourtReady'), 'metric': ('إجمالي_ملعب_كروكيه_بطاقة', 'croquet_court_total_of', 'croquetCourtTotalOf'), 'pure': [('إجمالي_ملعب_كروكيه', 'croquet_court_total', 'croquetCourtTotal', 4, 'total4'), ('نصيب_لاعب_كروكيه', 'croquet_court_player_share', 'croquetCourtPlayerShare', 4, 'share4')]}, {'kind': 'board', 'key': 'faint_comets', 'ar': 'لوحة_تجهيز_عدة_تتبع_مذنبات_بعيدة_خافتة', 'en': 'faint_distant_comets_tracking_kit_board', 'java': 'faintDistantCometsTrackingKitBoard', 'title': 'عدة تتبع مذنبات بعيدة خافتة', 'icon': 'nightlight', 'fields': [('عدد', 'count'), ('جاهز', 'ready')], 'default_total': 8, 'value': ('قيمة_عدة_تتبع_مذنبات', 'faint_comets_kit_value', 'faintCometsKitValue'), 'action': ('جهز_غرض_تتبع_مذنبات', 'advance_faint_comets_kit', 'advanceFaintCometsKit'), 'metric': ('ناقص_عدة_تتبع_مذنبات_لوحة', 'faint_comets_kit_missing_of', 'faintCometsKitMissingOf'), 'pure': [('عدة_تتبع_مذنبات_ناقصة', 'faint_comets_kit_missing', 'faintCometsKitMissing', 1, 'missing'), ('نسبة_عدة_تتبع_مذنبات', 'faint_comets_kit_percent', 'faintCometsKitPercent', 1, 'board_percent')]}, {'kind': 'rent', 'key': 'cartoon_dubbing', 'ar': 'بطاقة_حجز_استوديو_دوبلاج_رسوم_متحركة', 'en': 'cartoon_dubbing_studio_card', 'java': 'cartoonDubbingStudioCard', 'title': 'استوديو دوبلاج رسوم متحركة', 'icon': 'mic', 'unit': ('غرف', 'rooms'), 'toggle': 'مؤكد', 'hours_max': 10, 'value': ('قيمة_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_value', 'cartoonDubbingStudioValue'), 'action': ('بدل_تأكيد_استوديو_دوبلاج', 'toggle_cartoon_dubbing_studio_ready', 'toggleCartoonDubbingStudioReady'), 'metric': ('إجمالي_استوديو_دوبلاج_رسوم_بطاقة', 'cartoon_dubbing_studio_total_of', 'cartoonDubbingStudioTotalOf'), 'pure': [('إجمالي_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_total', 'cartoonDubbingStudioTotal', 3, 'total3'), ('نصيب_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_share', 'cartoonDubbingStudioShare', 3, 'share3')]}, {'kind': 'due', 'key': 'harbor_ropes', 'ar': 'لوحة_فحص_حبال_رافعات_موانئ_صغيرة', 'en': 'small_harbors_crane_ropes_check_board', 'java': 'smallHarborsCraneRopesCheckBoard', 'title': 'فحص حبال رافعات موانئ صغيرة', 'icon': 'anchor', 'value': ('قيمة_لوحة_حبال_رافعات', 'harbor_crane_ropes_check_value', 'harborCraneRopesCheckValue'), 'action': ('بدل_تم_فحص_حبل_رافعة', 'toggle_harbor_crane_rope_done', 'toggleHarborCraneRopeDone'), 'metric': ('متأخرات_فحص_حبال_رافعات_لوحة', 'harbor_crane_ropes_overdue_of', 'harborCraneRopesOverdueOf'), 'pure': [('فحوص_حبال_رافعات_متأخرة', 'harbor_crane_ropes_checks_overdue', 'harborCraneRopesChecksOverdue', 1, 'overdue'), ('أقرب_فحص_حبل_رافعة', 'harbor_crane_rope_check_next', 'harborCraneRopeCheckNext', 1, 'next_due')]}]
_BY_AR = {c["ar"]: c for c in _COMPONENTS}
_BY_EN = {c["en"]: c for c in _COMPONENTS}
ANDROID_ED_COMPONENTS = [c["ar"] for c in _COMPONENTS]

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
_SPECS = [('قيمة_ميزانية_ترميم_ساعات_برج', 'village_clock_tower_budget_value', 'villageClockTowerBudgetValue', 1, 1), ('حدث_ميزانية_ترميم_ساعات_برج', 'update_village_clock_tower_budget', 'updateVillageClockTowerBudget', 2, 2), ('أكبر_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_biggest', 'villageClockTowerBudgetBiggest', 1, 1), ('إجمالي_ميزانية_ترميم_ساعات_برج', 'village_clock_tower_budget_total', 'villageClockTowerBudgetTotal', 1, 1), ('حصة_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_share', 'villageClockTowerBudgetShare', 2, 2), ('وصف_بند_ترميم_ساعات_برج', 'village_clock_tower_budget_label', 'villageClockTowerBudgetLabel', 2, 2), ('قيمة_هدف_بحيرات_أفريقيا', 'africa_great_lakes_goal_value', 'africaGreatLakesGoalValue', 1, 1), ('حدث_هدف_بحيرات_أفريقيا', 'update_africa_great_lakes_goal', 'updateAfricaGreatLakesGoal', 2, 2), ('أكبر_فرق_بحيرة_أفريقية', 'africa_great_lakes_goal_best', 'africaGreatLakesGoalBest', 1, 1), ('فرق_بحيرات_أفريقيا', 'africa_great_lakes_diff', 'africaGreatLakesDiff', 2, 2), ('نسبة_انحراف_بحيرة_أفريقية', 'africa_great_lakes_percent', 'africaGreatLakesPercent', 2, 2), ('اتجاه_انحراف_بحيرة_أفريقية', 'africa_great_lakes_direction', 'africaGreatLakesDirection', 2, 2), ('قيمة_وضوح_مياه_خلجان', 'rocky_bays_clarity_value', 'rockyBaysClarityValue', 1, 1), ('حدث_وضوح_مياه_خلجان', 'update_rocky_bays_clarity', 'updateRockyBaysClarity', 2, 2), ('أعلى_وضوح_مياه_خلجان', 'rocky_bays_clarity_top', 'rockyBaysClarityTop', 1, 1), ('تغير_وضوح_مياه_خلجان', 'rocky_bays_clarity_gain', 'rockyBaysClarityGain', 2, 2), ('مستوى_وضوح_مياه_خلجان', 'rocky_bays_clarity_level', 'rockyBaysClarityLevel', 1, 1), ('متوسط_وضوح_مياه_خلجان', 'rocky_bays_clarity_average', 'rockyBaysClarityAverage', 1, 1), ('قيمة_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_value', 'nubianDanceTrainingValue', 1, 1), ('حدث_تدريب_رقص_نوبي', 'update_nubian_dance_training', 'updateNubianDanceTraining', 2, 2), ('أعلى_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_peak_day', 'nubianDanceTrainingPeakDay', 1, 1), ('مجموع_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_day_total', 'nubianDanceTrainingDayTotal', 2, 2), ('حصة_تدريب_رقص_نوبي', 'nubian_dance_drill_share', 'nubianDanceDrillShare', 2, 2), ('حالة_تدريب_رقص_نوبي_يوم', 'nubian_dance_training_day_state', 'nubianDanceTrainingDayState', 2, 2), ('قيمة_عرض_متحف_ألعاب_خشبية', 'old_wooden_toys_museum_width_value', 'oldWoodenToysMuseumWidthValue', 1, 1), ('عين_عرض_متحف_ألعاب_خشبية', 'set_old_wooden_toys_museum_width', 'setOldWoodenToysMuseumWidth', 2, 2), ('عرض_متحف_ألعاب_خشبية_منتقي', 'old_wooden_toys_museum_width_of', 'oldWoodenToysMuseumWidthOf', 1, 1), ('عرض_متحف_ألعاب_خشبية_قيمة', 'old_wooden_toys_museum_width_dp', 'oldWoodenToysMuseumWidthDp', 1, 1), ('قيمة_استدارة_بطاقة_مهرجان_تمر', 'oasis_dates_festival_card_radius_value', 'oasisDatesFestivalCardRadiusValue', 1, 1), ('عين_استدارة_بطاقة_مهرجان_تمر', 'set_oasis_dates_festival_card_radius', 'setOasisDatesFestivalCardRadius', 2, 2), ('استدارة_بطاقة_مهرجان_تمر_منتقي', 'oasis_dates_festival_card_radius_of', 'oasisDatesFestivalCardRadiusOf', 1, 1), ('استدارة_بطاقة_مهرجان_تمر_قيمة', 'oasis_dates_festival_card_radius_dp', 'oasisDatesFestivalCardRadiusDp', 1, 1), ('قيمة_حشوة_قائمة_مكتبة_خرائط_بحرية', 'rare_nautical_maps_library_padding_value', 'rareNauticalMapsLibraryPaddingValue', 1, 1), ('عين_حشوة_قائمة_مكتبة_خرائط_بحرية', 'set_rare_nautical_maps_library_padding', 'setRareNauticalMapsLibraryPadding', 2, 2), ('حشوة_قائمة_مكتبة_خرائط_بحرية_منتقي', 'rare_nautical_maps_library_padding_of', 'rareNauticalMapsLibraryPaddingOf', 1, 1), ('حشوة_قائمة_مكتبة_خرائط_بحرية_قيمة', 'rare_nautical_maps_library_padding_dp', 'rareNauticalMapsLibraryPaddingDp', 1, 1), ('قيمة_حجم_أيقونة_لوحة_منارة_حجرية', 'stone_lighthouse_panel_icon_size_value', 'stoneLighthousePanelIconSizeValue', 1, 1), ('عين_حجم_أيقونة_لوحة_منارة_حجرية', 'set_stone_lighthouse_panel_icon_size', 'setStoneLighthousePanelIconSize', 2, 2), ('حجم_أيقونة_لوحة_منارة_حجرية_منتقي', 'stone_lighthouse_panel_icon_size_of', 'stoneLighthousePanelIconSizeOf', 1, 1), ('حجم_أيقونة_لوحة_منارة_حجرية_قيمة', 'stone_lighthouse_panel_icon_size_dp', 'stoneLighthousePanelIconSizeDp', 1, 1), ('قيمة_رمز_حارس_منارة', 'coastal_lighthouse_keeper_code_value', 'coastalLighthouseKeeperCodeValue', 1, 1), ('عين_رمز_حارس_منارة', 'set_coastal_lighthouse_keeper_code', 'setCoastalLighthouseKeeperCode', 2, 2), ('هل_رمز_حارس_منارة_صحيح', 'coastal_lighthouse_keeper_code_valid', 'coastalLighthouseKeeperCodeValid', 1, 1), ('نظف_رمز_حارس_منارة', 'normalize_coastal_lighthouse_keeper_code', 'normalizeCoastalLighthouseKeeperCode', 1, 1), ('هل_رمز_حارس_منارة_شكلي', 'is_valid_coastal_lighthouse_keeper_code', 'isValidCoastalLighthouseKeeperCode', 1, 1), ('رقم_رمز_حارس_منارة', 'coastal_lighthouse_keeper_code_number', 'coastalLighthouseKeeperCodeNumber', 1, 1), ('قيمة_طول_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_value', 'narrowCanalBoatPoleLengthValue', 1, 1), ('عين_طول_عصا_دفع_قارب', 'set_narrow_canal_boat_pole_length', 'setNarrowCanalBoatPoleLength', 2, 2), ('وصف_طول_عصا_دفع_قارب_حقل', 'narrow_canal_boat_pole_length_label_of', 'narrowCanalBoatPoleLengthLabelOf', 1, 1), ('وصف_طول_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_label', 'narrowCanalBoatPoleLengthLabel', 1, 1), ('باقي_عن_مرجع_عصا_دفع_قارب', 'narrow_canal_boat_pole_length_left', 'narrowCanalBoatPoleLengthLeft', 1, 1), ('قيمة_نحت_أبنوسي', 'ebony_carving_value', 'ebonyCarvingValue', 1, 1), ('احضر_حصة_نحت_أبنوسي', 'attend_ebony_carving', 'attendEbonyCarving', 1, 1), ('باقي_نحت_أبنوسي_بطاقة', 'ebony_carving_left_of', 'ebonyCarvingLeftOf', 1, 1), ('نحت_أبنوسي_باقية', 'ebony_carving_sessions_left', 'ebonyCarvingSessionsLeft', 2, 2), ('سعر_نحت_أبنوسي', 'ebony_carving_session_price', 'ebonyCarvingSessionPrice', 2, 2), ('قيمة_عدة_اقتران_كواكب', 'planets_conjunction_kit_value', 'planetsConjunctionKitValue', 1, 1), ('جهز_غرض_اقتران_كواكب', 'advance_planets_conjunction_kit', 'advancePlanetsConjunctionKit', 2, 3), ('ناقص_عدة_اقتران_كواكب_لوحة', 'planets_conjunction_kit_missing_of', 'planetsConjunctionKitMissingOf', 1, 1), ('عدة_اقتران_كواكب_ناقصة', 'planets_conjunction_kit_missing', 'planetsConjunctionKitMissing', 1, 1), ('نسبة_عدة_اقتران_كواكب', 'planets_conjunction_kit_percent', 'planetsConjunctionKitPercent', 1, 1), ('قيمة_مسرح_عرائس_ورقية', 'paper_puppets_theatre_value', 'paperPuppetsTheatreValue', 1, 1), ('بدل_جاهزية_مسرح_عرائس', 'toggle_paper_puppets_theatre_ready', 'togglePaperPuppetsTheatreReady', 1, 1), ('إجمالي_مسرح_عرائس_ورقية_بطاقة', 'paper_puppets_theatre_total_of', 'paperPuppetsTheatreTotalOf', 1, 1), ('إجمالي_مسرح_عرائس_ورقية', 'paper_puppets_theatre_total', 'paperPuppetsTheatreTotal', 3, 3), ('نصيب_مسرح_عرائس_ورقية', 'paper_puppets_theatre_share', 'paperPuppetsTheatreShare', 3, 3), ('قيمة_أدراج_طوابع_بريدية', 'postage_stamps_drawers_value', 'postageStampsDrawersValue', 1, 1), ('رتب_درج_طوابع_بريدية', 'advance_postage_stamps_drawers', 'advancePostageStampsDrawers', 2, 3), ('ناقص_أدراج_طوابع_بريدية_لوحة', 'postage_stamps_drawers_missing_of', 'postageStampsDrawersMissingOf', 1, 1), ('أدراج_طوابع_بريدية_ناقصة', 'postage_stamps_drawers_missing', 'postageStampsDrawersMissing', 1, 1), ('نسبة_أدراج_طوابع_بريدية', 'postage_stamps_drawers_percent', 'postageStampsDrawersPercent', 1, 1), ('قيمة_فخار_فيومي', 'fayoum_pottery_value', 'fayoumPotteryValue', 1, 1), ('احضر_ورشة_فخار_فيومي', 'attend_fayoum_pottery', 'attendFayoumPottery', 1, 1), ('باقي_فخار_فيومي_بطاقة', 'fayoum_pottery_left_of', 'fayoumPotteryLeftOf', 1, 1), ('فخار_فيومي_باقية', 'fayoum_pottery_sessions_left', 'fayoumPotterySessionsLeft', 2, 2), ('سعر_فخار_فيومي', 'fayoum_pottery_session_price', 'fayoumPotterySessionPrice', 2, 2), ('قيمة_صناديق_أعشاب_جبلية', 'mountain_herbs_boxes_value', 'mountainHerbsBoxesValue', 1, 1), ('وفر_صندوق_أعشاب_جبلية', 'advance_mountain_herbs_boxes', 'advanceMountainHerbsBoxes', 2, 3), ('ناقص_صناديق_أعشاب_جبلية_لوحة', 'mountain_herbs_boxes_missing_of', 'mountainHerbsBoxesMissingOf', 1, 1), ('صناديق_أعشاب_جبلية_ناقصة', 'mountain_herbs_boxes_missing', 'mountainHerbsBoxesMissing', 1, 1), ('نسبة_صناديق_أعشاب_جبلية', 'mountain_herbs_boxes_percent', 'mountainHerbsBoxesPercent', 1, 1), ('قيمة_سجاد_حريري', 'silk_carpet_weaving_value', 'silkCarpetWeavingValue', 1, 1), ('احضر_ورشة_نسج_سجاد_حريري', 'attend_silk_carpet_weaving', 'attendSilkCarpetWeaving', 1, 1), ('باقي_سجاد_حريري_بطاقة', 'silk_carpet_weaving_left_of', 'silkCarpetWeavingLeftOf', 1, 1), ('سجاد_حريري_باقية', 'silk_carpet_weaving_sessions_left', 'silkCarpetWeavingSessionsLeft', 2, 2), ('سعر_سجاد_حريري', 'silk_carpet_weaving_session_price', 'silkCarpetWeavingSessionPrice', 2, 2), ('قيمة_أسماء_براكين_جزر', 'island_volcanoes_names_value', 'islandVolcanoesNamesValue', 1, 1), ('تقدم_اسم_بركان_جزيرة', 'advance_island_volcanoes_names', 'advanceIslandVolcanoesNames', 2, 3), ('ناقص_أسماء_براكين_جزر_لوحة', 'island_volcanoes_names_missing_of', 'islandVolcanoesNamesMissingOf', 1, 1), ('أسماء_براكين_جزر_ناقصة', 'island_volcanoes_names_missing', 'islandVolcanoesNamesMissing', 1, 1), ('نسبة_أسماء_براكين_جزر', 'island_volcanoes_names_percent', 'islandVolcanoesNamesPercent', 1, 1), ('قيمة_رحلة_شراعية', 'coastal_glider_trip_value', 'coastalGliderTripValue', 1, 1), ('بدل_تأكيد_رحلة_شراعية', 'toggle_coastal_glider_trip_confirm', 'toggleCoastalGliderTripConfirm', 1, 1), ('باقي_رحلة_شراعية_بطاقة', 'coastal_glider_trip_balance_of', 'coastalGliderTripBalanceOf', 1, 1), ('إجمالي_رحلة_شراعية', 'coastal_glider_trip_total', 'coastalGliderTripTotal', 2, 2), ('باقي_حساب_رحلة_شراعية', 'coastal_glider_trip_balance', 'coastalGliderTripBalance', 3, 3), ('قيمة_عينات_أصداف_بحرية', 'sea_shells_samples_value', 'seaShellsSamplesValue', 1, 1), ('رتب_عينة_صدفة_بحرية', 'advance_sea_shells_samples', 'advanceSeaShellsSamples', 2, 3), ('ناقص_عينات_أصداف_بحرية_لوحة', 'sea_shells_samples_missing_of', 'seaShellsSamplesMissingOf', 1, 1), ('عينات_أصداف_بحرية_ناقصة', 'sea_shells_samples_missing', 'seaShellsSamplesMissing', 1, 1), ('نسبة_عينات_أصداف_بحرية', 'sea_shells_samples_percent', 'seaShellsSamplesPercent', 1, 1), ('قيمة_ملعب_كروكيه', 'croquet_court_value', 'croquetCourtValue', 1, 1), ('بدل_جاهزية_ملعب_كروكيه', 'toggle_croquet_court_ready', 'toggleCroquetCourtReady', 1, 1), ('إجمالي_ملعب_كروكيه_بطاقة', 'croquet_court_total_of', 'croquetCourtTotalOf', 1, 1), ('إجمالي_ملعب_كروكيه', 'croquet_court_total', 'croquetCourtTotal', 4, 4), ('نصيب_لاعب_كروكيه', 'croquet_court_player_share', 'croquetCourtPlayerShare', 4, 4), ('قيمة_عدة_تتبع_مذنبات', 'faint_comets_kit_value', 'faintCometsKitValue', 1, 1), ('جهز_غرض_تتبع_مذنبات', 'advance_faint_comets_kit', 'advanceFaintCometsKit', 2, 3), ('ناقص_عدة_تتبع_مذنبات_لوحة', 'faint_comets_kit_missing_of', 'faintCometsKitMissingOf', 1, 1), ('عدة_تتبع_مذنبات_ناقصة', 'faint_comets_kit_missing', 'faintCometsKitMissing', 1, 1), ('نسبة_عدة_تتبع_مذنبات', 'faint_comets_kit_percent', 'faintCometsKitPercent', 1, 1), ('قيمة_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_value', 'cartoonDubbingStudioValue', 1, 1), ('بدل_تأكيد_استوديو_دوبلاج', 'toggle_cartoon_dubbing_studio_ready', 'toggleCartoonDubbingStudioReady', 1, 1), ('إجمالي_استوديو_دوبلاج_رسوم_بطاقة', 'cartoon_dubbing_studio_total_of', 'cartoonDubbingStudioTotalOf', 1, 1), ('إجمالي_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_total', 'cartoonDubbingStudioTotal', 3, 3), ('نصيب_استوديو_دوبلاج_رسوم', 'cartoon_dubbing_studio_share', 'cartoonDubbingStudioShare', 3, 3), ('قيمة_لوحة_حبال_رافعات', 'harbor_crane_ropes_check_value', 'harborCraneRopesCheckValue', 1, 1), ('بدل_تم_فحص_حبل_رافعة', 'toggle_harbor_crane_rope_done', 'toggleHarborCraneRopeDone', 2, 2), ('متأخرات_فحص_حبال_رافعات_لوحة', 'harbor_crane_ropes_overdue_of', 'harborCraneRopesOverdueOf', 1, 1), ('فحوص_حبال_رافعات_متأخرة', 'harbor_crane_ropes_checks_overdue', 'harborCraneRopesChecksOverdue', 1, 1), ('أقرب_فحص_حبل_رافعة', 'harbor_crane_rope_check_next', 'harborCraneRopeCheckNext', 1, 1), ('مكونات_أندرويد_إي_دي', 'android_ed_components', 'androidEdComponents', 0, 0)]
WAVE_ED_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_ED_ARITY[_ar] = (_lo, _hi, f"SahlWaveED.{_java}")
    WAVE_ED_ARITY[_en] = (_lo, _hi, f"SahlWaveED.{_java}")
WAVE_ED_CONTAINER = {}
for _c in _COMPONENTS:
    WAVE_ED_CONTAINER[_c["ar"]] = f"SahlWaveED.{_c['java']}"
    WAVE_ED_CONTAINER[_c["en"]] = f"SahlWaveED.{_c['java']}"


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


def validate_wave_ed(comp, value, line=None):
    """تحقق رسوم/لوحات ED وإرجاع القيمة المحسوبة."""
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


def check_wave_ed(stmts, errors):
    """فحص دلالي للحرفيات: رسوم/لوحات/حقول/منتقيات ED."""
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
                            validate_wave_ed(comp, lit, node[3])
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


def make_wave_ed_builtins(out=None, call_value=None):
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
                words = validate_wave_ed(comp, a[0], line)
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
                words = validate_wave_ed(comp, a[1], line)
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
                h["value"] = validate_wave_ed(comp, h["value"], line)
                fire(h, copy.deepcopy(h["value"]), line)
                return copy.deepcopy(h["value"])
            if kind == "due":
                arity(a, 2, 2, name, line)
                h = as_handle(a[0], comp, name, line)
                titles = [r["اسم"] for r in h["value"]]
                item = h["value"][index_of(titles, a[1], line, name)]
                item["تم"] = not item["تم"]
                h["value"] = validate_wave_ed(comp, h["value"], line)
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
    builtins["مكونات_أندرويد_إي_دي"] = pure(
        lambda: list(ANDROID_ED_COMPONENTS), 0, "مكونات_أندرويد_إي_دي")
    builtins["android_ed_components"] = builtins["مكونات_أندرويد_إي_دي"]
    return builtins
