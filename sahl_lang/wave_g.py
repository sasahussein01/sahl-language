"""موجة G (3 ساعات) — صحة ومال ودراسة وسفر: 16 مكوناً
جديداً مميزاً عن موجة E (ألعاب/وسائط/ذكاء/ويب) وموجة 42
(رسوم/حقول/زجاج): صحة (حلقة نشاط يومي، متتبع ماء، مؤقت
تنفس هادي، سجل مزاج)، مال (مخطط ميزانية شهرية، متتبع
ادخار هدف، قائمة فواتير شهرية، محول عملات سريع)، دراسة
(بطاقات مراجعة، جلسة تركيز، خطة مذاكرة أسبوعية، اختبار
قصير تفاعلي)، وسفر (خط سير رحلة يومي، قائمة حزم، بطاقة
صعود طائرة، محول وحدات سفر). نفس الدلالات في
runtime/com/sahl/runtime/SahlWaveG.java.

حدود صادقة: المفسر بيحتفظ بحالة المكون وبينادي الرد عند
التغيير وبيطبع سطر معاينة بس — مابيرسمش Canvas ولا بيعد
خطوات من حساس ولا بيشغل مؤقت خلفي. الرسم واللمس في APK
بس. النشاط والماء والمزاج أعداد يدخلها التطبيق مش قياس
حساسات ولا نصيحة طبية؛ مؤقت التنفس وجلسة التركيز تقدمان
بأزرار/تقدم صريح مش عدّاد خلفي؛ الميزانية والادخار
والفواتير حسابات محلية من بيانات معطاة مش حساب بنكي؛
أسعار العملات يعطيها التطبيق مش سعر حي؛ بطاقة الصعود
عرض بيانات معطاة مش تذكرة ولا تسجيل صعود فعلي عند شركة
طيران، ومحول الوحدات حساب محلي بمعاملات قياسية.
"""
import math

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_G_ARITY", "WAVE_G_CONTAINER", "check_wave_g",
           "make_wave_g_builtins", "WAVE_G_COMPONENTS",
           "goal_percent", "mood_label", "breathing_phase_at",
           "currency_convert_rate", "quiz_score_percent",
           "boarding_status", "travel_unit_convert",
           "validate_mood_days", "validate_budget_items",
           "validate_bills", "validate_currencies",
           "validate_flashcards", "validate_study_plan",
           "validate_quiz", "validate_itinerary",
           "validate_packing"]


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
        return float(str(v).strip())
    except (ValueError, TypeError):
        return 0.0


def _norm(v):
    return int(v) if float(v) == int(v) and abs(v) < 9e15 else float(v)


def _clamp(value, lo, hi):
    lo, hi = _num(lo), _num(hi)
    if lo > hi:
        lo, hi = hi, lo
    return _norm(max(lo, min(hi, _num(value))))


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100
                 if v >= 0 else -math.floor(-v * 100 + 0.5) / 100)


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def goal_percent(current, goal):
    goal = _num(goal)
    if goal <= 0:
        return 0
    pct = max(0.0, min(100.0, _num(current) / goal * 100))
    return _round1(pct)


def mood_label(score):
    """وصف مزاج من درجة 1..5."""
    s = _num(score)
    if s < 1.5:
        return "متعب"
    if s < 2.5:
        return "هادي"
    if s < 3.5:
        return "عادي"
    if s < 4.5:
        return "كويس"
    return "ممتاز"


def breathing_phase_at(seconds, inhale=4, hold=4, exhale=6):
    """مرحلة تنفس عند ثانية داخل دورة: شهيق/حبس/زفير."""
    inh = max(1.0, _num(inhale))
    hld = max(0.0, _num(hold))
    exh = max(1.0, _num(exhale))
    cycle = inh + hld + exh
    at = _num(seconds) % cycle
    if at < inh:
        return "شهيق"
    if at < inh + hld:
        return "حبس"
    return "زفير"


def currency_convert_rate(amount, from_rate, to_rate):
    """تحويل بسعرين (قيمة الوحدة بالعملة الأساس):
    مبلغ × سعر_المصدر ÷ سعر_الهدف."""
    dst = _num(to_rate)
    if _num(from_rate) <= 0 or dst <= 0:
        return 0
    return _round2(_num(amount) * _num(from_rate) / dst)


def quiz_score_percent(correct, total):
    total = _num(total)
    if total <= 0:
        return 0
    return _round1(max(0.0, min(100.0,
                                 _num(correct) / total * 100)))


def boarding_status(minutes_left):
    """حالة صعود من دقائق باقية: مغلق/أخير/قريب/مفتوح."""
    m = _num(minutes_left)
    if m <= 0:
        return "مغلق"
    if m <= 15:
        return "نداء أخير"
    if m <= 45:
        return "الصعود قريب"
    return "الصعود مفتوح"


_UNIT_KINDS = ("مسافة", "وزن", "حرارة", "سرعة", "حجم")


def travel_unit_convert(kind, value):
    """تحويل وحدة سفر: كم↔ميل، كجم↔رطل، مئوي↔فهرنهايت،
    كم/ساعة↔ميل/ساعة، لتر↔جالون — الاتجاه من الاسم."""
    k = _text(kind).strip()
    v = _num(value)
    table = {
        "كم_ميل": v * 0.621371,
        "ميل_كم": v * 1.609344,
        "كجم_رطل": v * 2.204623,
        "رطل_كجم": v * 0.453592,
        "مئوي_فهرنهايت": v * 9 / 5 + 32,
        "فهرنهايت_مئوي": (v - 32) * 5 / 9,
        "كم_ساعة_ميل_ساعة": v * 0.621371,
        "ميل_ساعة_كم_ساعة": v * 1.609344,
        "لتر_جالون": v * 0.264172,
        "جالون_لتر": v * 3.785412,
        "متر_قدم": v * 3.28084,
        "قدم_متر": v * 0.3048,
    }
    if k not in table:
        return 0
    return _round2(table[k])


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _titled(value, lo, hi, label, line, fields):
    """عناصر {عنوان، ...حقول رقمية/منطقية} أو قوائم بنفس الترتيب."""
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        row = {}
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            for ar, en, _kind in fields:
                row[ar] = item.get(ar, item.get(en))
        elif isinstance(item, (list, tuple)) and len(item) >= 1:
            title = _text(item[0])
            for i, (ar, _en, _kind) in enumerate(fields):
                row[ar] = item[i + 1] if len(item) > i + 1 else None
        else:
            raise SahlError(f"عنصر {label} لازم قاموس أو قائمة", line)
        if not title or title in titles:
            raise SahlError(
                f"عنصر {label} من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        clean = {"عنوان": title}
        for ar, _en, kind in fields:
            raw = row[ar]
            if kind == "bool":
                clean[ar] = bool(raw) if raw is not None else False
            elif kind == "text":
                clean[ar] = _text(raw)
            else:
                clean[ar] = _norm(_num(raw))
        out.append(clean)
    return out


def validate_mood_days(value, line=None):
    out = _titled(value, 1, 14, "سجل_مزاج_يومي", line,
                  [("مزاج", "mood", "num")])
    for row in out:
        if not 1 <= _num(row["مزاج"]) <= 5:
            raise SahlError(
                "مزاج اليوم لازم من 1 لـ5", line)
        row["مزاج"] = int(_num(row["مزاج"]))
    return out


def validate_budget_items(value, line=None):
    out = _titled(value, 1, 20, "مخطط_ميزانية_شهرية", line,
                  [("حد", "limit", "num"),
                   ("مصروف", "spent", "num")])
    for row in out:
        if _num(row["حد"]) <= 0:
            raise SahlError(
                f"حد بند الميزانية «{row['عنوان']}» لازم موجب", line)
        if _num(row["مصروف"]) < 0:
            raise SahlError(
                f"مصروف بند الميزانية «{row['عنوان']}» ماينفعش سالب",
                line)
    return out


def validate_bills(value, line=None):
    out = _titled(value, 1, 30, "قائمة_فواتير_شهرية", line,
                  [("مبلغ", "amount", "num"),
                   ("يوم", "day", "num"),
                   ("مدفوعة", "paid", "bool")])
    for row in out:
        if _num(row["مبلغ"]) < 0:
            raise SahlError(
                f"مبلغ فاتورة «{row['عنوان']}» ماينفعش سالب", line)
        day = int(_num(row["يوم"])) if _num(row["يوم"]) else 1
        if not 1 <= day <= 31:
            raise SahlError(
                f"يوم استحقاق فاتورة «{row['عنوان']}» من 1 لـ31", line)
        row["يوم"] = day
    return out


def validate_currencies(value, line=None):
    out, codes = [], set()
    for item in _items(value, 2, 20, "محول_عملات_سريع", line):
        if isinstance(item, dict):
            code = _text(item.get("رمز", item.get("code", ""))).strip()
            rate = _num(item.get("سعر", item.get("rate", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            code, rate = _text(item[0]).strip(), _num(item[1])
        else:
            raise SahlError("عنصر عملة لازم {رمز، سعر}", line)
        if not code or code in codes:
            raise SahlError("عملة من غير رمز أو رمزها مكرر", line)
        if rate <= 0:
            raise SahlError(f"سعر عملة «{code}» لازم موجب", line)
        codes.add(code)
        out.append({"رمز": code, "سعر": _norm(rate)})
    return out


def validate_flashcards(value, line=None):
    out = []
    for item in _items(value, 1, 100, "بطاقات_مراجعة_دراسية", line):
        if isinstance(item, dict):
            q = _text(item.get("سؤال", item.get("question", "")))
            a = _text(item.get("جواب", item.get("answer", "")))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            q, a = _text(item[0]), _text(item[1])
        else:
            raise SahlError("بطاقة مراجعة لازم {سؤال، جواب}", line)
        if not q or not a:
            raise SahlError("بطاقة مراجعة سؤالها أو جوابها فاضي", line)
        out.append({"سؤال": q, "جواب": a, "معروفة": False})
    return out


def validate_study_plan(value, line=None):
    out = _titled(value, 1, 20, "خطة_مذاكرة_أسبوعية", line,
                  [("هدف", "goal", "num"),
                   ("منجز", "done", "num")])
    for row in out:
        if _num(row["هدف"]) <= 0:
            raise SahlError(
                f"هدف مادة «{row['عنوان']}» لازم موجب", line)
        if _num(row["منجز"]) < 0:
            raise SahlError(
                f"منجز مادة «{row['عنوان']}» ماينفعش سالب", line)
    return out


def validate_quiz(value, line=None):
    out = []
    for item in _items(value, 1, 50, "اختبار_قصير_تفاعلي", line):
        if isinstance(item, dict):
            q = _text(item.get("سؤال", item.get("question", "")))
            opts = item.get("خيارات", item.get("options", []))
            correct = item.get("صحيح", item.get("correct", 0))
        elif isinstance(item, (list, tuple)) and len(item) >= 3:
            q, opts, correct = _text(item[0]), item[1], item[2]
        else:
            raise SahlError(
                "سؤال اختبار لازم {سؤال، خيارات، صحيح}", line)
        if not q:
            raise SahlError("سؤال اختبار قصير فاضي", line)
        if not isinstance(opts, (list, tuple)) \
                or not 2 <= len(opts) <= 6:
            raise SahlError(
                "سؤال الاختبار بياخد من 2 لـ6 خيارات", line)
        options = [_text(o) for o in opts]
        if any(not o for o in options) \
                or len(set(options)) != len(options):
            raise SahlError("خيارات الاختبار فاضية أو مكررة", line)
        idx = int(_num(correct))
        if isinstance(correct, str) and correct in options:
            idx = options.index(correct)
        if not 0 <= idx < len(options):
            raise SahlError(
                "رقم الإجابة الصحيحة بره خيارات السؤال", line)
        out.append({"سؤال": q, "خيارات": options, "صحيح": idx})
    return out


def validate_itinerary(value, line=None):
    out = _titled(value, 1, 30, "خط_سير_رحلة_يومي", line,
                  [("وقت", "time", "text"),
                   ("مدة", "minutes", "num")])
    for row in out:
        if _num(row["مدة"]) < 0:
            raise SahlError(
                f"مدة محطة «{row['عنوان']}» ماينفعش سالبة", line)
        row["مكتملة"] = False
    return out


def validate_packing(value, line=None):
    out = _titled(value, 1, 60, "قائمة_حزم_سفر", line,
                  [("فئة", "category", "text"),
                   ("محزوم", "packed", "bool")])
    for row in out:
        if not row["فئة"]:
            row["فئة"] = "عام"
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_نشاط_يومي", "daily_activity_value", "dailyActivityValue", 1, 1),
    ("عين_نشاط_يومي", "set_daily_activity", "setDailyActivity", 2, 2),
    ("زود_نشاط_يومي", "add_daily_activity", "addDailyActivity", 2, 2),
    ("نسبة_نشاط_يومي", "daily_activity_percent", "dailyActivityPercent", 1, 1),
    ("باقي_نشاط_يومي", "daily_activity_remaining", "dailyActivityRemaining", 1, 1),
    ("هل_اكتمل_نشاط", "is_activity_complete", "isActivityComplete", 1, 1),
    ("قيمة_ماء_يومي", "daily_water_value", "dailyWaterValue", 1, 1),
    ("اشرب_كوب_ماء", "drink_water_cup", "drinkWaterCup", 1, 2),
    ("عين_اكواب_ماء", "set_water_cups", "setWaterCups", 2, 2),
    ("صفر_ماء_يومي", "reset_daily_water", "resetDailyWater", 1, 1),
    ("نسبة_ماء_يومي", "daily_water_percent", "dailyWaterPercent", 1, 1),
    ("قيمة_تنفس", "breathing_value", "breathingValue", 1, 1),
    ("تقدم_تنفس", "advance_breathing", "advanceBreathing", 1, 2),
    ("ابدا_تنفس", "start_breathing", "startBreathing", 1, 1),
    ("اوقف_تنفس", "pause_breathing", "pauseBreathing", 1, 1),
    ("صفر_تنفس", "reset_breathing", "resetBreathing", 1, 1),
    ("مرحلة_تنفس_حالية", "current_breathing_phase", "currentBreathingPhase", 1, 1),
    ("قيمة_مزاج", "mood_value", "moodValue", 1, 1),
    ("عين_مزاج_يوم", "set_day_mood", "setDayMood", 3, 3),
    ("متوسط_مزاج", "mood_average", "moodAverage", 1, 1),
    ("افضل_يوم_مزاج", "best_mood_day", "bestMoodDay", 1, 1),
    ("حدث_مزاج", "update_mood_log", "updateMoodLog", 2, 2),
    ("قيمة_ميزانية", "budget_value", "budgetValue", 1, 1),
    ("اصرف_ميزانية", "spend_budget", "spendBudget", 3, 3),
    ("عين_حد_ميزانية", "set_budget_limit", "setBudgetLimit", 3, 3),
    ("مجموع_ميزانية", "budget_total", "budgetTotal", 1, 1),
    ("باقي_ميزانية", "budget_remaining", "budgetRemaining", 1, 1),
    ("بنود_تجاوزت_ميزانية", "budget_over_items", "budgetOverItems", 1, 1),
    ("قيمة_ادخار", "savings_value", "savingsValue", 1, 1),
    ("اودع_ادخار", "deposit_savings", "depositSavings", 2, 2),
    ("اسحب_ادخار", "withdraw_savings", "withdrawSavings", 2, 2),
    ("نسبة_ادخار", "savings_percent", "savingsPercent", 1, 1),
    ("باقي_ادخار", "savings_remaining", "savingsRemaining", 1, 1),
    ("هل_اكتمل_ادخار", "is_savings_complete", "isSavingsComplete", 1, 1),
    ("قيمة_فواتير", "bills_value", "billsValue", 1, 1),
    ("بدل_دفع_فاتورة", "toggle_bill_paid", "toggleBillPaid", 2, 2),
    ("عين_دفع_فاتورة", "set_bill_paid", "setBillPaid", 3, 3),
    ("مجموع_فواتير", "bills_total", "billsTotal", 1, 1),
    ("مدفوع_فواتير", "bills_paid_total", "billsPaidTotal", 1, 1),
    ("باقي_فواتير", "bills_remaining", "billsRemaining", 1, 1),
    ("فواتير_غير_مدفوعة", "unpaid_bills", "unpaidBills", 1, 1),
    ("قيمة_محول_عملات", "currency_converter_value", "currencyConverterValue", 1, 1),
    ("عين_مبلغ_عملات", "set_currency_amount", "setCurrencyAmount", 2, 2),
    ("حول_عملة", "convert_currency", "convertCurrency", 3, 4),
    ("عين_سعر_عملة", "set_currency_rate", "setCurrencyRate", 3, 3),
    ("قيمة_بطاقات_مراجعة", "flashcards_value", "flashcardsValue", 1, 1),
    ("اقلب_بطاقة_مراجعة", "flip_flashcard", "flipFlashcard", 1, 1),
    ("بطاقة_مراجعة_تالية", "next_flashcard", "nextFlashcard", 1, 1),
    ("بطاقة_مراجعة_سابقة", "previous_flashcard", "previousFlashcard", 1, 1),
    ("علم_بطاقة_مراجعة", "mark_flashcard", "markFlashcard", 2, 2),
    ("تقدم_بطاقات_مراجعة", "flashcards_progress", "flashcardsProgress", 1, 1),
    ("قيمة_جلسة_تركيز", "focus_session_value", "focusSessionValue", 1, 1),
    ("تقدم_جلسة_تركيز", "advance_focus_session", "advanceFocusSession", 1, 2),
    ("اكمل_مرحلة_تركيز", "complete_focus_phase", "completeFocusPhase", 1, 1),
    ("صفر_جلسة_تركيز", "reset_focus_session", "resetFocusSession", 1, 1),
    ("مرحلة_جلسة_تركيز", "focus_session_phase", "focusSessionPhase", 1, 1),
    ("قيمة_خطة_مذاكرة", "study_plan_value", "studyPlanValue", 1, 1),
    ("سجل_مذاكرة", "log_study_minutes", "logStudyMinutes", 3, 3),
    ("تقدم_خطة_مذاكرة", "study_plan_progress", "studyPlanProgress", 1, 1),
    ("اضعف_مادة_خطة", "weakest_study_subject", "weakestStudySubject", 1, 1),
    ("حدث_خطة_مذاكرة", "update_study_plan", "updateStudyPlan", 2, 2),
    ("قيمة_اختبار_قصير", "quiz_value", "quizValue", 1, 1),
    ("اجب_اختبار_قصير", "answer_quiz", "answerQuiz", 2, 2),
    ("نتيجة_اختبار_قصير", "quiz_result", "quizResult", 1, 1),
    ("صفر_اختبار_قصير", "reset_quiz", "resetQuiz", 1, 1),
    ("هل_انتهى_اختبار", "is_quiz_finished", "isQuizFinished", 1, 1),
    ("قيمة_خط_سير", "itinerary_value", "itineraryValue", 1, 1),
    ("اكمل_محطة_رحلة", "complete_trip_stop", "completeTripStop", 1, 2),
    ("اختر_محطة_رحلة", "select_trip_stop", "selectTripStop", 2, 2),
    ("تقدم_خط_سير", "itinerary_progress", "itineraryProgress", 1, 1),
    ("محطة_رحلة_حالية", "current_trip_stop", "currentTripStop", 1, 1),
    ("قيمة_حزم_سفر", "packing_value", "packingValue", 1, 1),
    ("بدل_حزم_عنصر", "toggle_packing_item", "togglePackingItem", 2, 2),
    ("عين_حزم_عنصر", "set_packing_item", "setPackingItem", 3, 3),
    ("ضف_عنصر_حزم", "add_packing_item", "addPackingItem", 2, 3),
    ("تقدم_حزم_سفر", "packing_progress", "packingProgress", 1, 1),
    ("عناصر_ناقصة_حزم", "missing_packing_items", "missingPackingItems", 1, 1),
    ("قيمة_بطاقة_صعود", "boarding_pass_value", "boardingPassValue", 1, 1),
    ("عين_بوابة_صعود", "set_boarding_gate", "setBoardingGate", 2, 2),
    ("عين_دقائق_صعود", "set_boarding_minutes", "setBoardingMinutes", 2, 2),
    ("حالة_صعود_طائرة", "boarding_pass_status", "boardingPassStatus", 1, 1),
    ("بدل_تسجيل_صعود", "toggle_boarding_checkin", "toggleBoardingCheckin", 1, 1),
    ("هل_مسجل_صعود", "is_boarding_checked_in", "isBoardingCheckedIn", 1, 1),
    ("قيمة_محول_وحدات", "unit_converter_value", "unitConverterValue", 1, 1),
    ("عين_قيمة_وحدات", "set_unit_value", "setUnitValue", 2, 2),
    ("بدل_نوع_وحدات", "set_unit_kind", "setUnitKind", 2, 2),
    ("نتيجة_وحدات", "unit_converter_result", "unitConverterResult", 1, 1),
    ("نسبة_هدف_يومي", "goal_percent", "goalPercent", 2, 2),
    ("وصف_مزاج", "mood_label", "moodLabel", 1, 1),
    ("مرحلة_تنفس_من_ثواني", "breathing_phase_at", "breathingPhaseAt", 1, 4),
    ("تحويل_عملة_بسعر", "currency_convert_rate", "currencyConvertRate", 3, 3),
    ("نتيجة_اختبار_نسبة", "quiz_score_percent", "quizScorePercent", 2, 2),
    ("حالة_صعود_من_دقائق", "boarding_status", "boardingStatus", 1, 1),
    ("تحويل_وحدة_سفر", "travel_unit_convert", "travelUnitConvert", 2, 2),
    ("مكونات_صحة_مال_دراسة_سفر", "wave_g_components", "waveGComponents", 0, 0),
]
WAVE_G_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_G_ARITY[_ar] = (_lo, _hi, f"SahlWaveG.{_java}")
    WAVE_G_ARITY[_en] = (_lo, _hi, f"SahlWaveG.{_java}")

_CONTAINER_SPECS = [
    ("حلقة_نشاط_يومي", "daily_activity_ring", "dailyActivityRing"),
    ("متتبع_ماء_يومي", "daily_water_tracker", "dailyWaterTracker"),
    ("مؤقت_تنفس_هادي", "calm_breathing_timer", "calmBreathingTimer"),
    ("سجل_مزاج_يومي", "daily_mood_log", "dailyMoodLog"),
    ("مخطط_ميزانية_شهرية", "monthly_budget_planner", "monthlyBudgetPlanner"),
    ("متتبع_ادخار_هدف", "savings_goal_tracker", "savingsGoalTracker"),
    ("قائمة_فواتير_شهرية", "monthly_bills_list", "monthlyBillsList"),
    ("محول_عملات_سريع", "quick_currency_converter", "quickCurrencyConverter"),
    ("بطاقات_مراجعة_دراسية", "study_flashcards", "studyFlashcards"),
    ("جلسة_تركيز_دراسية", "study_focus_session", "studyFocusSession"),
    ("خطة_مذاكرة_أسبوعية", "weekly_study_plan", "weeklyStudyPlan"),
    ("اختبار_قصير_تفاعلي", "interactive_quiz", "interactiveQuiz"),
    ("خط_سير_رحلة_يومي", "daily_trip_itinerary", "dailyTripItinerary"),
    ("قائمة_حزم_سفر", "travel_packing_list", "travelPackingList"),
    ("بطاقة_صعود_طائرة", "flight_boarding_pass", "flightBoardingPass"),
    ("محول_وحدات_سفر", "travel_unit_converter", "travelUnitConverter"),
]
WAVE_G_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_G_CONTAINER[_ar] = f"SahlWaveG.{_java}"
    WAVE_G_CONTAINER[_en] = f"SahlWaveG.{_java}"
WAVE_G_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_g(stmts, errors):
    """فحص دلالي للحرفيات: مزاج/ميزانية/فواتير/عملات/دراسة/سفر."""
    list_checks = {
        "سجل_مزاج_يومي": validate_mood_days,
        "daily_mood_log": validate_mood_days,
        "مخطط_ميزانية_شهرية": validate_budget_items,
        "monthly_budget_planner": validate_budget_items,
        "قائمة_فواتير_شهرية": validate_bills,
        "monthly_bills_list": validate_bills,
        "محول_عملات_سريع": validate_currencies,
        "quick_currency_converter": validate_currencies,
        "بطاقات_مراجعة_دراسية": validate_flashcards,
        "study_flashcards": validate_flashcards,
        "خطة_مذاكرة_أسبوعية": validate_study_plan,
        "weekly_study_plan": validate_study_plan,
        "اختبار_قصير_تفاعلي": validate_quiz,
        "interactive_quiz": validate_quiz,
        "خط_سير_رحلة_يومي": validate_itinerary,
        "daily_trip_itinerary": validate_itinerary,
        "قائمة_حزم_سفر": validate_packing,
        "travel_packing_list": validate_packing,
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                check = list_checks.get(name)
                if check and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            check(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("حلقة_نشاط_يومي", "daily_activity_ring",
                            "متتبع_ادخار_هدف",
                            "savings_goal_tracker") and len(args) > 2:
                    goal = _literal(args[2])
                    if isinstance(goal, (int, float)) and goal <= 0:
                        errors.append(SahlError(
                            f"{name} الهدف لازم موجب", node[3]))


def make_wave_g_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم/لمس APK بس."""
    def arity(a, lo, hi, name, line):
        if not lo <= len(a) <= hi:
            want = str(lo) if lo == hi else f"{lo}..{hi}"
            raise SahlError(
                f"الدالة «{name}» بتاخد {want} قيمة، جالها {len(a)}",
                line)

    def show(text):
        if out is not None:
            print(text, file=out)

    def handle(_kind, **kw):
        h = {"__ui_g": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui_g") in kinds:
            return v
        raise SahlError(
            f"«{name}» محتاجة مكون {' أو '.join(kinds)} "
            "من دالة إنشائه", line)

    def fire(h, value, line):
        cb = h.get("__cb")
        if cb is not None and call_value is not None:
            call_value(cb, [value], line)

    def split_cb(a):
        if a and not isinstance(a[-1], (str, int, float, bool, list,
                                        dict, type(None))):
            return a[:-1], a[-1]
        return a, None

    def index_of(titles, value, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    def copy_list(items):
        return [dict(x) if isinstance(x, dict) else x for x in items]

    # ---------- صحة: حلقة نشاط ----------
    def b_activity(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 3, "حلقة_نشاط_يومي", line)
        goal = _num(a[2])
        if goal <= 0:
            raise SahlError("حلقة_نشاط_يومي الهدف لازم موجب", line)
        current = _clamp(a[1], 0, goal * 10)
        show(f"[حلقة نشاط يومي: {_text(a[0])}]")
        return handle("حلقة_نشاط_يومي", title=_text(a[0]),
                      current=current, goal=_norm(goal), __cb=cb)

    def activity_out(h):
        return {"عنوان": h["title"], "حالي": h["current"],
                "هدف": h["goal"],
                "نسبة": goal_percent(h["current"], h["goal"]),
                "باقي": _norm(max(0.0, _num(h["goal"])
                                  - _num(h["current"])))}

    def activity_set(h, value, line):
        new = _clamp(value, 0, _num(h["goal"]) * 10)
        if new != h["current"]:
            h["current"] = new
            fire(h, activity_out(h), line)
        return activity_out(h)

    def b_activity_value(a, line):
        arity(a, 1, 1, "قيمة_نشاط_يومي", line)
        return activity_out(as_handle(
            a[0], ("حلقة_نشاط_يومي",), "قيمة_نشاط_يومي", line))

    def b_activity_set(a, line):
        arity(a, 2, 2, "عين_نشاط_يومي", line)
        return activity_set(as_handle(
            a[0], ("حلقة_نشاط_يومي",), "عين_نشاط_يومي", line),
            a[1], line)

    def b_activity_add(a, line):
        arity(a, 2, 2, "زود_نشاط_يومي", line)
        h = as_handle(a[0], ("حلقة_نشاط_يومي",),
                      "زود_نشاط_يومي", line)
        return activity_set(h, _num(h["current"]) + _num(a[1]), line)

    def b_activity_percent(a, line):
        arity(a, 1, 1, "نسبة_نشاط_يومي", line)
        h = as_handle(a[0], ("حلقة_نشاط_يومي",),
                      "نسبة_نشاط_يومي", line)
        return goal_percent(h["current"], h["goal"])

    def b_activity_remaining(a, line):
        arity(a, 1, 1, "باقي_نشاط_يومي", line)
        h = as_handle(a[0], ("حلقة_نشاط_يومي",),
                      "باقي_نشاط_يومي", line)
        return activity_out(h)["باقي"]

    def b_activity_complete(a, line):
        arity(a, 1, 1, "هل_اكتمل_نشاط", line)
        h = as_handle(a[0], ("حلقة_نشاط_يومي",),
                      "هل_اكتمل_نشاط", line)
        return _num(h["current"]) >= _num(h["goal"])

    # ---------- صحة: متتبع ماء ----------
    def b_water(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 3, "متتبع_ماء_يومي", line)
        goal = int(_num(a[0])) if a else 8
        cup = int(_num(a[1])) if len(a) > 1 else 250
        cups = int(_num(a[2])) if len(a) > 2 else 0
        if goal <= 0 or goal > 40:
            raise SahlError(
                "متتبع_ماء_يومي هدف الأكواب من 1 لـ40", line)
        if cup <= 0 or cup > 2000:
            raise SahlError(
                "متتبع_ماء_يومي حجم الكوب بالمل من 1 لـ2000", line)
        cups = max(0, min(goal * 3, cups))
        show(f"[متتبع ماء يومي: هدف {goal} أكواب]")
        return handle("متتبع_ماء_يومي", goal=goal, cup=cup,
                      cups=cups, __cb=cb)

    def water_out(h):
        return {"أكواب": h["cups"], "هدف": h["goal"],
                "حجم_كوب": h["cup"],
                "مل": h["cups"] * h["cup"],
                "نسبة": goal_percent(h["cups"], h["goal"])}

    def water_set(h, cups, line):
        new = max(0, min(h["goal"] * 3, int(_num(cups))))
        if new != h["cups"]:
            h["cups"] = new
            fire(h, water_out(h), line)
        return water_out(h)

    def b_water_value(a, line):
        arity(a, 1, 1, "قيمة_ماء_يومي", line)
        return water_out(as_handle(
            a[0], ("متتبع_ماء_يومي",), "قيمة_ماء_يومي", line))

    def b_water_drink(a, line):
        arity(a, 1, 2, "اشرب_كوب_ماء", line)
        h = as_handle(a[0], ("متتبع_ماء_يومي",), "اشرب_كوب_ماء", line)
        add = int(_num(a[1])) if len(a) > 1 else 1
        if add <= 0:
            raise SahlError("اشرب_كوب_ماء العدد لازم موجب", line)
        return water_set(h, h["cups"] + add, line)

    def b_water_set(a, line):
        arity(a, 2, 2, "عين_اكواب_ماء", line)
        return water_set(as_handle(
            a[0], ("متتبع_ماء_يومي",), "عين_اكواب_ماء", line),
            a[1], line)

    def b_water_reset(a, line):
        arity(a, 1, 1, "صفر_ماء_يومي", line)
        return water_set(as_handle(
            a[0], ("متتبع_ماء_يومي",), "صفر_ماء_يومي", line), 0, line)

    def b_water_percent(a, line):
        arity(a, 1, 1, "نسبة_ماء_يومي", line)
        h = as_handle(a[0], ("متتبع_ماء_يومي",),
                      "نسبة_ماء_يومي", line)
        return goal_percent(h["cups"], h["goal"])

    # ---------- صحة: مؤقت تنفس ----------
    def b_breathing(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 4, "مؤقت_تنفس_هادي", line)
        inhale = int(_num(a[0])) if a else 4
        hold = int(_num(a[1])) if len(a) > 1 else 4
        exhale = int(_num(a[2])) if len(a) > 2 else 6
        cycles = int(_num(a[3])) if len(a) > 3 else 6
        if not 1 <= inhale <= 30 or not 0 <= hold <= 30 \
                or not 1 <= exhale <= 30:
            raise SahlError(
                "مؤقت_تنفس_هادي الشهيق/الزفير 1..30 والحبس 0..30",
                line)
        if not 1 <= cycles <= 60:
            raise SahlError(
                "مؤقت_تنفس_هادي الدورات من 1 لـ60", line)
        show("[مؤقت تنفس هادي]")
        return handle("مؤقت_تنفس_هادي", inhale=inhale, hold=hold,
                      exhale=exhale, cycles=cycles, seconds=0,
                      running=False, __cb=cb)

    def breathing_total(h):
        return (h["inhale"] + h["hold"] + h["exhale"]) * h["cycles"]

    def breathing_out(h):
        cycle_len = h["inhale"] + h["hold"] + h["exhale"]
        done = h["seconds"] >= breathing_total(h)
        return {"ثواني": h["seconds"],
                "مرحلة": "انتهى" if done else breathing_phase_at(
                    h["seconds"], h["inhale"], h["hold"],
                    h["exhale"]),
                "دورة": min(h["cycles"],
                            h["seconds"] // cycle_len + 1),
                "دورات": h["cycles"],
                "شغال": h["running"] and not done,
                "نسبة": goal_percent(h["seconds"],
                                     breathing_total(h))}

    def breathing_fire(h, line):
        fire(h, breathing_out(h), line)
        return breathing_out(h)

    def b_breathing_value(a, line):
        arity(a, 1, 1, "قيمة_تنفس", line)
        return breathing_out(as_handle(
            a[0], ("مؤقت_تنفس_هادي",), "قيمة_تنفس", line))

    def b_breathing_advance(a, line):
        arity(a, 1, 2, "تقدم_تنفس", line)
        h = as_handle(a[0], ("مؤقت_تنفس_هادي",), "تقدم_تنفس", line)
        step = int(_num(a[1])) if len(a) > 1 else 1
        if step <= 0:
            raise SahlError("تقدم_تنفس الثواني لازم موجبة", line)
        new = min(breathing_total(h), h["seconds"] + step)
        if new != h["seconds"]:
            h["seconds"] = new
            if new >= breathing_total(h):
                h["running"] = False
            return breathing_fire(h, line)
        return breathing_out(h)

    def b_breathing_start(a, line):
        arity(a, 1, 1, "ابدا_تنفس", line)
        h = as_handle(a[0], ("مؤقت_تنفس_هادي",), "ابدا_تنفس", line)
        if h["seconds"] >= breathing_total(h):
            h["seconds"] = 0
        if not h["running"]:
            h["running"] = True
            return breathing_fire(h, line)
        return breathing_out(h)

    def b_breathing_pause(a, line):
        arity(a, 1, 1, "اوقف_تنفس", line)
        h = as_handle(a[0], ("مؤقت_تنفس_هادي",), "اوقف_تنفس", line)
        if h["running"]:
            h["running"] = False
            return breathing_fire(h, line)
        return breathing_out(h)

    def b_breathing_reset(a, line):
        arity(a, 1, 1, "صفر_تنفس", line)
        h = as_handle(a[0], ("مؤقت_تنفس_هادي",), "صفر_تنفس", line)
        if h["seconds"] or h["running"]:
            h["seconds"], h["running"] = 0, False
            return breathing_fire(h, line)
        return breathing_out(h)

    def b_breathing_phase(a, line):
        arity(a, 1, 1, "مرحلة_تنفس_حالية", line)
        return breathing_out(as_handle(
            a[0], ("مؤقت_تنفس_هادي",), "مرحلة_تنفس_حالية",
            line))["مرحلة"]

    # ---------- صحة: سجل مزاج ----------
    def b_mood(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "سجل_مزاج_يومي", line)
        days = validate_mood_days(a[0], line)
        show(f"[سجل مزاج يومي: {len(days)} يوم]")
        return handle("سجل_مزاج_يومي", days=days, __cb=cb)

    def mood_out(h):
        return copy_list(h["days"])

    def mood_avg(h):
        return _round1(sum(d["مزاج"] for d in h["days"])
                       / len(h["days"]))

    def b_mood_value(a, line):
        arity(a, 1, 1, "قيمة_مزاج", line)
        return mood_out(as_handle(
            a[0], ("سجل_مزاج_يومي",), "قيمة_مزاج", line))

    def b_mood_set(a, line):
        arity(a, 3, 3, "عين_مزاج_يوم", line)
        h = as_handle(a[0], ("سجل_مزاج_يومي",), "عين_مزاج_يوم", line)
        idx = index_of([d["عنوان"] for d in h["days"]], a[1],
                       line, "يوم مزاج")
        score = int(_num(a[2]))
        if not 1 <= score <= 5:
            raise SahlError("عين_مزاج_يوم الدرجة من 1 لـ5", line)
        if h["days"][idx]["مزاج"] != score:
            h["days"][idx]["مزاج"] = score
            fire(h, mood_out(h), line)
        return mood_out(h)

    def b_mood_average(a, line):
        arity(a, 1, 1, "متوسط_مزاج", line)
        return mood_avg(as_handle(
            a[0], ("سجل_مزاج_يومي",), "متوسط_مزاج", line))

    def b_mood_best(a, line):
        arity(a, 1, 1, "افضل_يوم_مزاج", line)
        h = as_handle(a[0], ("سجل_مزاج_يومي",),
                      "افضل_يوم_مزاج", line)
        return max(h["days"], key=lambda d: d["مزاج"])["عنوان"]

    def b_mood_update(a, line):
        arity(a, 2, 2, "حدث_مزاج", line)
        h = as_handle(a[0], ("سجل_مزاج_يومي",), "حدث_مزاج", line)
        h["days"] = validate_mood_days(a[1], line)
        fire(h, mood_out(h), line)
        return mood_out(h)

    # ---------- مال: ميزانية ----------
    def b_budget(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "مخطط_ميزانية_شهرية", line)
        items = validate_budget_items(a[0], line)
        show(f"[مخطط ميزانية شهرية: {len(items)} بند]")
        return handle("مخطط_ميزانية_شهرية", items=items, __cb=cb)

    def budget_out(h):
        return copy_list(h["items"])

    def budget_totals(h):
        limit = sum(_num(i["حد"]) for i in h["items"])
        spent = sum(_num(i["مصروف"]) for i in h["items"])
        return _norm(limit), _norm(spent)

    def b_budget_value(a, line):
        arity(a, 1, 1, "قيمة_ميزانية", line)
        return budget_out(as_handle(
            a[0], ("مخطط_ميزانية_شهرية",), "قيمة_ميزانية", line))

    def b_budget_spend(a, line):
        arity(a, 3, 3, "اصرف_ميزانية", line)
        h = as_handle(a[0], ("مخطط_ميزانية_شهرية",),
                      "اصرف_ميزانية", line)
        if _num(a[2]) < 0:
            raise SahlError("اصرف_ميزانية المبلغ ماينفعش سالب", line)
        idx = index_of([i["عنوان"] for i in h["items"]], a[1],
                       line, "بند ميزانية")
        h["items"][idx]["مصروف"] = _norm(
            _num(h["items"][idx]["مصروف"]) + _num(a[2]))
        fire(h, budget_out(h), line)
        return budget_out(h)

    def b_budget_limit(a, line):
        arity(a, 3, 3, "عين_حد_ميزانية", line)
        h = as_handle(a[0], ("مخطط_ميزانية_شهرية",),
                      "عين_حد_ميزانية", line)
        if _num(a[2]) <= 0:
            raise SahlError("عين_حد_ميزانية الحد لازم موجب", line)
        idx = index_of([i["عنوان"] for i in h["items"]], a[1],
                       line, "بند ميزانية")
        if h["items"][idx]["حد"] != _norm(_num(a[2])):
            h["items"][idx]["حد"] = _norm(_num(a[2]))
            fire(h, budget_out(h), line)
        return budget_out(h)

    def b_budget_total(a, line):
        arity(a, 1, 1, "مجموع_ميزانية", line)
        h = as_handle(a[0], ("مخطط_ميزانية_شهرية",),
                      "مجموع_ميزانية", line)
        limit, spent = budget_totals(h)
        return {"حد": limit, "مصروف": spent,
                "نسبة": goal_percent(spent, limit)}

    def b_budget_remaining(a, line):
        arity(a, 1, 1, "باقي_ميزانية", line)
        h = as_handle(a[0], ("مخطط_ميزانية_شهرية",),
                      "باقي_ميزانية", line)
        limit, spent = budget_totals(h)
        return _norm(_num(limit) - _num(spent))

    def b_budget_over(a, line):
        arity(a, 1, 1, "بنود_تجاوزت_ميزانية", line)
        h = as_handle(a[0], ("مخطط_ميزانية_شهرية",),
                      "بنود_تجاوزت_ميزانية", line)
        return [i["عنوان"] for i in h["items"]
                if _num(i["مصروف"]) > _num(i["حد"])]

    # ---------- مال: ادخار ----------
    def b_savings(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "متتبع_ادخار_هدف", line)
        goal = _num(a[1])
        if goal <= 0:
            raise SahlError("متتبع_ادخار_هدف الهدف لازم موجب", line)
        current = _clamp(a[2], 0, goal * 10) if len(a) > 2 else 0
        show(f"[متتبع ادخار هدف: {_text(a[0])}]")
        return handle("متتبع_ادخار_هدف", title=_text(a[0]),
                      goal=_norm(goal), current=current, __cb=cb)

    def savings_out(h):
        return {"عنوان": h["title"], "هدف": h["goal"],
                "حالي": h["current"],
                "نسبة": goal_percent(h["current"], h["goal"]),
                "باقي": _norm(max(0.0, _num(h["goal"])
                                  - _num(h["current"])))}

    def savings_set(h, value, line):
        new = _clamp(value, 0, _num(h["goal"]) * 10)
        if new != h["current"]:
            h["current"] = new
            fire(h, savings_out(h), line)
        return savings_out(h)

    def b_savings_value(a, line):
        arity(a, 1, 1, "قيمة_ادخار", line)
        return savings_out(as_handle(
            a[0], ("متتبع_ادخار_هدف",), "قيمة_ادخار", line))

    def b_savings_deposit(a, line):
        arity(a, 2, 2, "اودع_ادخار", line)
        h = as_handle(a[0], ("متتبع_ادخار_هدف",), "اودع_ادخار", line)
        if _num(a[1]) <= 0:
            raise SahlError("اودع_ادخار المبلغ لازم موجب", line)
        return savings_set(h, _num(h["current"]) + _num(a[1]), line)

    def b_savings_withdraw(a, line):
        arity(a, 2, 2, "اسحب_ادخار", line)
        h = as_handle(a[0], ("متتبع_ادخار_هدف",), "اسحب_ادخار", line)
        if _num(a[1]) <= 0:
            raise SahlError("اسحب_ادخار المبلغ لازم موجب", line)
        if _num(a[1]) > _num(h["current"]):
            raise SahlError(
                "اسحب_ادخار المبلغ أكبر من المدخر الحالي", line)
        return savings_set(h, _num(h["current"]) - _num(a[1]), line)

    def b_savings_percent(a, line):
        arity(a, 1, 1, "نسبة_ادخار", line)
        h = as_handle(a[0], ("متتبع_ادخار_هدف",),
                      "نسبة_ادخار", line)
        return goal_percent(h["current"], h["goal"])

    def b_savings_remaining(a, line):
        arity(a, 1, 1, "باقي_ادخار", line)
        return savings_out(as_handle(
            a[0], ("متتبع_ادخار_هدف",), "باقي_ادخار", line))["باقي"]

    def b_savings_complete(a, line):
        arity(a, 1, 1, "هل_اكتمل_ادخار", line)
        h = as_handle(a[0], ("متتبع_ادخار_هدف",),
                      "هل_اكتمل_ادخار", line)
        return _num(h["current"]) >= _num(h["goal"])

    # ---------- مال: فواتير ----------
    def b_bills(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_فواتير_شهرية", line)
        bills = validate_bills(a[0], line)
        show(f"[قائمة فواتير شهرية: {len(bills)} فاتورة]")
        return handle("قائمة_فواتير_شهرية", bills=bills, __cb=cb)

    def bills_out(h):
        return copy_list(h["bills"])

    def b_bills_value(a, line):
        arity(a, 1, 1, "قيمة_فواتير", line)
        return bills_out(as_handle(
            a[0], ("قائمة_فواتير_شهرية",), "قيمة_فواتير", line))

    def bill_index(h, value, line):
        return index_of([b["عنوان"] for b in h["bills"]], value,
                        line, "فاتورة")

    def b_bill_toggle(a, line):
        arity(a, 2, 2, "بدل_دفع_فاتورة", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "بدل_دفع_فاتورة", line)
        idx = bill_index(h, a[1], line)
        h["bills"][idx]["مدفوعة"] = not h["bills"][idx]["مدفوعة"]
        fire(h, bills_out(h), line)
        return bills_out(h)

    def b_bill_set(a, line):
        arity(a, 3, 3, "عين_دفع_فاتورة", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "عين_دفع_فاتورة", line)
        idx = bill_index(h, a[1], line)
        new = bool(a[2])
        if h["bills"][idx]["مدفوعة"] != new:
            h["bills"][idx]["مدفوعة"] = new
            fire(h, bills_out(h), line)
        return bills_out(h)

    def b_bills_total(a, line):
        arity(a, 1, 1, "مجموع_فواتير", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "مجموع_فواتير", line)
        return _norm(sum(_num(b["مبلغ"]) for b in h["bills"]))

    def b_bills_paid(a, line):
        arity(a, 1, 1, "مدفوع_فواتير", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "مدفوع_فواتير", line)
        return _norm(sum(_num(b["مبلغ"]) for b in h["bills"]
                         if b["مدفوعة"]))

    def b_bills_remaining(a, line):
        arity(a, 1, 1, "باقي_فواتير", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "باقي_فواتير", line)
        return _norm(sum(_num(b["مبلغ"]) for b in h["bills"]
                         if not b["مدفوعة"]))

    def b_bills_unpaid(a, line):
        arity(a, 1, 1, "فواتير_غير_مدفوعة", line)
        h = as_handle(a[0], ("قائمة_فواتير_شهرية",),
                      "فواتير_غير_مدفوعة", line)
        return [b["عنوان"] for b in h["bills"] if not b["مدفوعة"]]

    # ---------- مال: محول عملات ----------
    def b_currency(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "محول_عملات_سريع", line)
        currencies = validate_currencies(a[0], line)
        amount = _clamp(a[1], 0, 1e12) if len(a) > 1 else 100
        show(f"[محول عملات سريع: {len(currencies)} عملة]")
        return handle("محول_عملات_سريع", currencies=currencies,
                      amount=amount, __cb=cb)

    def currency_out(h):
        return {"مبلغ": h["amount"],
                "عملات": copy_list(h["currencies"])}

    def currency_rate(h, code, line):
        idx = index_of([c["رمز"] for c in h["currencies"]], code,
                       line, "عملة")
        return h["currencies"][idx]

    def b_currency_value(a, line):
        arity(a, 1, 1, "قيمة_محول_عملات", line)
        return currency_out(as_handle(
            a[0], ("محول_عملات_سريع",), "قيمة_محول_عملات", line))

    def b_currency_amount(a, line):
        arity(a, 2, 2, "عين_مبلغ_عملات", line)
        h = as_handle(a[0], ("محول_عملات_سريع",),
                      "عين_مبلغ_عملات", line)
        if _num(a[1]) < 0:
            raise SahlError("عين_مبلغ_عملات المبلغ ماينفعش سالب", line)
        new = _clamp(a[1], 0, 1e12)
        if new != h["amount"]:
            h["amount"] = new
            fire(h, currency_out(h), line)
        return currency_out(h)

    def b_currency_convert(a, line):
        arity(a, 3, 4, "حول_عملة", line)
        h = as_handle(a[0], ("محول_عملات_سريع",), "حول_عملة", line)
        src = currency_rate(h, a[1], line)
        dst = currency_rate(h, a[2], line)
        amount = _num(a[3]) if len(a) > 3 else _num(h["amount"])
        if amount < 0:
            raise SahlError("حول_عملة المبلغ ماينفعش سالب", line)
        return currency_convert_rate(amount, src["سعر"], dst["سعر"])

    def b_currency_rate_set(a, line):
        arity(a, 3, 3, "عين_سعر_عملة", line)
        h = as_handle(a[0], ("محول_عملات_سريع",),
                      "عين_سعر_عملة", line)
        if _num(a[2]) <= 0:
            raise SahlError("عين_سعر_عملة السعر لازم موجب", line)
        row = currency_rate(h, a[1], line)
        if row["سعر"] != _norm(_num(a[2])):
            row["سعر"] = _norm(_num(a[2]))
            fire(h, currency_out(h), line)
        return currency_out(h)

    # ---------- دراسة: بطاقات مراجعة ----------
    def b_flashcards(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "بطاقات_مراجعة_دراسية", line)
        cards = validate_flashcards(a[0], line)
        show(f"[بطاقات مراجعة دراسية: {len(cards)} بطاقة]")
        return handle("بطاقات_مراجعة_دراسية", cards=cards,
                      current=0, flipped=False, __cb=cb)

    def flashcards_out(h):
        card = h["cards"][h["current"]]
        return {"رقم": h["current"], "عدد": len(h["cards"]),
                "سؤال": card["سؤال"],
                "جواب": card["جواب"] if h["flipped"] else "",
                "مقلوبة": h["flipped"],
                "معروفة": sum(1 for c in h["cards"]
                               if c["معروفة"])}

    def flashcards_fire(h, line):
        fire(h, flashcards_out(h), line)
        return flashcards_out(h)

    def b_flashcards_value(a, line):
        arity(a, 1, 1, "قيمة_بطاقات_مراجعة", line)
        return flashcards_out(as_handle(
            a[0], ("بطاقات_مراجعة_دراسية",),
            "قيمة_بطاقات_مراجعة", line))

    def b_flashcard_flip(a, line):
        arity(a, 1, 1, "اقلب_بطاقة_مراجعة", line)
        h = as_handle(a[0], ("بطاقات_مراجعة_دراسية",),
                      "اقلب_بطاقة_مراجعة", line)
        h["flipped"] = not h["flipped"]
        return flashcards_fire(h, line)

    def flashcard_move(h, delta, line):
        new = (h["current"] + delta) % len(h["cards"])
        if new != h["current"] or h["flipped"]:
            h["current"], h["flipped"] = new, False
            return flashcards_fire(h, line)
        return flashcards_out(h)

    def b_flashcard_next(a, line):
        arity(a, 1, 1, "بطاقة_مراجعة_تالية", line)
        return flashcard_move(as_handle(
            a[0], ("بطاقات_مراجعة_دراسية",),
            "بطاقة_مراجعة_تالية", line), 1, line)

    def b_flashcard_prev(a, line):
        arity(a, 1, 1, "بطاقة_مراجعة_سابقة", line)
        return flashcard_move(as_handle(
            a[0], ("بطاقات_مراجعة_دراسية",),
            "بطاقة_مراجعة_سابقة", line), -1, line)

    def b_flashcard_mark(a, line):
        arity(a, 2, 2, "علم_بطاقة_مراجعة", line)
        h = as_handle(a[0], ("بطاقات_مراجعة_دراسية",),
                      "علم_بطاقة_مراجعة", line)
        new = bool(a[1])
        if h["cards"][h["current"]]["معروفة"] != new:
            h["cards"][h["current"]]["معروفة"] = new
            return flashcards_fire(h, line)
        return flashcards_out(h)

    def b_flashcards_progress(a, line):
        arity(a, 1, 1, "تقدم_بطاقات_مراجعة", line)
        h = as_handle(a[0], ("بطاقات_مراجعة_دراسية",),
                      "تقدم_بطاقات_مراجعة", line)
        known = sum(1 for c in h["cards"] if c["معروفة"])
        return goal_percent(known, len(h["cards"]))

    # ---------- دراسة: جلسة تركيز ----------
    def b_focus(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 3, "جلسة_تركيز_دراسية", line)
        focus = int(_num(a[0])) if a else 25
        rest = int(_num(a[1])) if len(a) > 1 else 5
        cycles = int(_num(a[2])) if len(a) > 2 else 4
        if not 1 <= focus <= 180 or not 0 <= rest <= 60 \
                or not 1 <= cycles <= 12:
            raise SahlError(
                "جلسة_تركيز_دراسية تركيز 1..180 وراحة 0..60 "
                "ودورات 1..12", line)
        show("[جلسة تركيز دراسية]")
        return handle("جلسة_تركيز_دراسية", focus=focus, rest=rest,
                      cycles=cycles, phase="تركيز", cycle=1,
                      elapsed=0, done_focus=0, __cb=cb)

    def focus_phase_len(h):
        return h["focus"] if h["phase"] == "تركيز" else h["rest"]

    def focus_out(h):
        total = h["focus"] * h["cycles"]
        return {"مرحلة": h["phase"], "دورة": h["cycle"],
                "دورات": h["cycles"],
                "دقائق_مرحلة": h["elapsed"],
                "طول_مرحلة": focus_phase_len(h),
                "تركيز_منجز": h["done_focus"],
                "نسبة": goal_percent(h["done_focus"], total)}

    def focus_fire(h, line):
        fire(h, focus_out(h), line)
        return focus_out(h)

    def focus_complete(h, line):
        if h["phase"] == "انتهت":
            return focus_out(h)
        if h["phase"] == "تركيز":
            h["done_focus"] = min(
                h["focus"] * h["cycles"],
                h["done_focus"] + (h["focus"] - h["elapsed"]))
            if h["cycle"] >= h["cycles"]:
                h["phase"], h["elapsed"] = "انتهت", 0
            elif h["rest"] > 0:
                h["phase"], h["elapsed"] = "راحة", 0
            else:
                h["cycle"] += 1
                h["elapsed"] = 0
        else:
            h["cycle"] += 1
            h["phase"], h["elapsed"] = "تركيز", 0
        return focus_fire(h, line)

    def b_focus_value(a, line):
        arity(a, 1, 1, "قيمة_جلسة_تركيز", line)
        return focus_out(as_handle(
            a[0], ("جلسة_تركيز_دراسية",), "قيمة_جلسة_تركيز", line))

    def b_focus_advance(a, line):
        arity(a, 1, 2, "تقدم_جلسة_تركيز", line)
        h = as_handle(a[0], ("جلسة_تركيز_دراسية",),
                      "تقدم_جلسة_تركيز", line)
        step = int(_num(a[1])) if len(a) > 1 else 1
        if step <= 0:
            raise SahlError(
                "تقدم_جلسة_تركيز الدقائق لازم موجبة", line)
        if h["phase"] == "انتهت":
            return focus_out(h)
        remaining = focus_phase_len(h) - h["elapsed"]
        if step >= remaining:
            return focus_complete(h, line)
        h["elapsed"] += step
        if h["phase"] == "تركيز":
            h["done_focus"] += step
        return focus_fire(h, line)

    def b_focus_complete(a, line):
        arity(a, 1, 1, "اكمل_مرحلة_تركيز", line)
        h = as_handle(a[0], ("جلسة_تركيز_دراسية",),
                      "اكمل_مرحلة_تركيز", line)
        return focus_complete(h, line)

    def b_focus_reset(a, line):
        arity(a, 1, 1, "صفر_جلسة_تركيز", line)
        h = as_handle(a[0], ("جلسة_تركيز_دراسية",),
                      "صفر_جلسة_تركيز", line)
        h.update(phase="تركيز", cycle=1, elapsed=0, done_focus=0)
        return focus_fire(h, line)

    def b_focus_phase(a, line):
        arity(a, 1, 1, "مرحلة_جلسة_تركيز", line)
        return as_handle(a[0], ("جلسة_تركيز_دراسية",),
                         "مرحلة_جلسة_تركيز", line)["phase"]

    # ---------- دراسة: خطة مذاكرة ----------
    def b_study_plan(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "خطة_مذاكرة_أسبوعية", line)
        subjects = validate_study_plan(a[0], line)
        show(f"[خطة مذاكرة أسبوعية: {len(subjects)} مادة]")
        return handle("خطة_مذاكرة_أسبوعية", subjects=subjects,
                      __cb=cb)

    def study_out(h):
        return copy_list(h["subjects"])

    def b_study_value(a, line):
        arity(a, 1, 1, "قيمة_خطة_مذاكرة", line)
        return study_out(as_handle(
            a[0], ("خطة_مذاكرة_أسبوعية",), "قيمة_خطة_مذاكرة", line))

    def b_study_log(a, line):
        arity(a, 3, 3, "سجل_مذاكرة", line)
        h = as_handle(a[0], ("خطة_مذاكرة_أسبوعية",),
                      "سجل_مذاكرة", line)
        if _num(a[2]) <= 0:
            raise SahlError("سجل_مذاكرة الدقائق لازم موجبة", line)
        idx = index_of([s["عنوان"] for s in h["subjects"]], a[1],
                       line, "مادة مذاكرة")
        h["subjects"][idx]["منجز"] = _norm(
            _num(h["subjects"][idx]["منجز"]) + _num(a[2]))
        fire(h, study_out(h), line)
        return study_out(h)

    def b_study_progress(a, line):
        arity(a, 1, 1, "تقدم_خطة_مذاكرة", line)
        h = as_handle(a[0], ("خطة_مذاكرة_أسبوعية",),
                      "تقدم_خطة_مذاكرة", line)
        goal = sum(_num(s["هدف"]) for s in h["subjects"])
        done = sum(min(_num(s["منجز"]), _num(s["هدف"]))
                   for s in h["subjects"])
        return goal_percent(done, goal)

    def b_study_weakest(a, line):
        arity(a, 1, 1, "اضعف_مادة_خطة", line)
        h = as_handle(a[0], ("خطة_مذاكرة_أسبوعية",),
                      "اضعف_مادة_خطة", line)
        return min(h["subjects"],
                   key=lambda s: _num(s["منجز"])
                   / _num(s["هدف"]))["عنوان"]

    def b_study_update(a, line):
        arity(a, 2, 2, "حدث_خطة_مذاكرة", line)
        h = as_handle(a[0], ("خطة_مذاكرة_أسبوعية",),
                      "حدث_خطة_مذاكرة", line)
        h["subjects"] = validate_study_plan(a[1], line)
        fire(h, study_out(h), line)
        return study_out(h)

    # ---------- دراسة: اختبار قصير ----------
    def b_quiz(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "اختبار_قصير_تفاعلي", line)
        questions = validate_quiz(a[0], line)
        show(f"[اختبار قصير تفاعلي: {len(questions)} سؤال]")
        return handle("اختبار_قصير_تفاعلي", questions=questions,
                      current=0, answers=[], __cb=cb)

    def quiz_finished(h):
        return h["current"] >= len(h["questions"])

    def quiz_correct(h):
        return sum(1 for ans, q in zip(h["answers"], h["questions"])
                   if ans == q["صحيح"])

    def quiz_out(h):
        if quiz_finished(h):
            return {"رقم": h["current"],
                    "عدد": len(h["questions"]),
                    "سؤال": "", "خيارات": [],
                    "صح": quiz_correct(h), "انتهى": True}
        q = h["questions"][h["current"]]
        return {"رقم": h["current"], "عدد": len(h["questions"]),
                "سؤال": q["سؤال"], "خيارات": list(q["خيارات"]),
                "صح": quiz_correct(h), "انتهى": False}

    def b_quiz_value(a, line):
        arity(a, 1, 1, "قيمة_اختبار_قصير", line)
        return quiz_out(as_handle(
            a[0], ("اختبار_قصير_تفاعلي",), "قيمة_اختبار_قصير", line))

    def b_quiz_answer(a, line):
        arity(a, 2, 2, "اجب_اختبار_قصير", line)
        h = as_handle(a[0], ("اختبار_قصير_تفاعلي",),
                      "اجب_اختبار_قصير", line)
        if quiz_finished(h):
            raise SahlError(
                "الاختبار القصير انتهى — صفره عشان تعيد", line)
        q = h["questions"][h["current"]]
        idx = q["خيارات"].index(a[1]) \
            if isinstance(a[1], str) and a[1] in q["خيارات"] \
            else index_of(q["خيارات"], a[1], line, "خيار إجابة")
        if isinstance(a[1], (int, float)) \
                and not 0 <= int(_num(a[1])) < len(q["خيارات"]):
            raise SahlError(
                "رقم خيار الإجابة بره خيارات السؤال", line)
        h["answers"].append(idx)
        h["current"] += 1
        fire(h, quiz_out(h), line)
        return quiz_out(h)

    def b_quiz_result(a, line):
        arity(a, 1, 1, "نتيجة_اختبار_قصير", line)
        h = as_handle(a[0], ("اختبار_قصير_تفاعلي",),
                      "نتيجة_اختبار_قصير", line)
        return {"صح": quiz_correct(h),
                "عدد": len(h["questions"]),
                "أجبت": len(h["answers"]),
                "نسبة": quiz_score_percent(
                    quiz_correct(h), len(h["questions"])),
                "انتهى": quiz_finished(h)}

    def b_quiz_reset(a, line):
        arity(a, 1, 1, "صفر_اختبار_قصير", line)
        h = as_handle(a[0], ("اختبار_قصير_تفاعلي",),
                      "صفر_اختبار_قصير", line)
        h["current"], h["answers"] = 0, []
        fire(h, quiz_out(h), line)
        return quiz_out(h)

    def b_quiz_finished(a, line):
        arity(a, 1, 1, "هل_انتهى_اختبار", line)
        return quiz_finished(as_handle(
            a[0], ("اختبار_قصير_تفاعلي",), "هل_انتهى_اختبار", line))

    # ---------- سفر: خط سير ----------
    def b_itinerary(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "خط_سير_رحلة_يومي", line)
        stops = validate_itinerary(a[0], line)
        show(f"[خط سير رحلة يومي: {len(stops)} محطة]")
        return handle("خط_سير_رحلة_يومي", stops=stops, current=0,
                      __cb=cb)

    def itinerary_out(h):
        return {"حالي": h["current"],
                "محطات": copy_list(h["stops"])}

    def itinerary_fire(h, line):
        fire(h, itinerary_out(h), line)
        return itinerary_out(h)

    def b_itinerary_value(a, line):
        arity(a, 1, 1, "قيمة_خط_سير", line)
        return itinerary_out(as_handle(
            a[0], ("خط_سير_رحلة_يومي",), "قيمة_خط_سير", line))

    def b_itinerary_complete(a, line):
        arity(a, 1, 2, "اكمل_محطة_رحلة", line)
        h = as_handle(a[0], ("خط_سير_رحلة_يومي",),
                      "اكمل_محطة_رحلة", line)
        idx = index_of([s["عنوان"] for s in h["stops"]], a[1],
                       line, "محطة رحلة") if len(a) > 1 \
            else h["current"]
        if idx >= len(h["stops"]):
            raise SahlError("محطات الرحلة كلها مكتملة", line)
        h["stops"][idx]["مكتملة"] = True
        nxt = next((i for i, s in enumerate(h["stops"])
                    if not s["مكتملة"]), len(h["stops"]))
        h["current"] = nxt
        return itinerary_fire(h, line)

    def b_itinerary_select(a, line):
        arity(a, 2, 2, "اختر_محطة_رحلة", line)
        h = as_handle(a[0], ("خط_سير_رحلة_يومي",),
                      "اختر_محطة_رحلة", line)
        idx = index_of([s["عنوان"] for s in h["stops"]], a[1],
                       line, "محطة رحلة")
        if idx != h["current"]:
            h["current"] = idx
            return itinerary_fire(h, line)
        return itinerary_out(h)

    def b_itinerary_progress(a, line):
        arity(a, 1, 1, "تقدم_خط_سير", line)
        h = as_handle(a[0], ("خط_سير_رحلة_يومي",),
                      "تقدم_خط_سير", line)
        done = sum(1 for s in h["stops"] if s["مكتملة"])
        return goal_percent(done, len(h["stops"]))

    def b_itinerary_current(a, line):
        arity(a, 1, 1, "محطة_رحلة_حالية", line)
        h = as_handle(a[0], ("خط_سير_رحلة_يومي",),
                      "محطة_رحلة_حالية", line)
        if h["current"] >= len(h["stops"]):
            return ""
        return h["stops"][h["current"]]["عنوان"]

    # ---------- سفر: حزم ----------
    def b_packing(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_حزم_سفر", line)
        items = validate_packing(a[0], line)
        show(f"[قائمة حزم سفر: {len(items)} عنصر]")
        return handle("قائمة_حزم_سفر", items=items, __cb=cb)

    def packing_out(h):
        return copy_list(h["items"])

    def packing_index(h, value, line):
        return index_of([i["عنوان"] for i in h["items"]], value,
                        line, "عنصر حزم")

    def b_packing_value(a, line):
        arity(a, 1, 1, "قيمة_حزم_سفر", line)
        return packing_out(as_handle(
            a[0], ("قائمة_حزم_سفر",), "قيمة_حزم_سفر", line))

    def b_packing_toggle(a, line):
        arity(a, 2, 2, "بدل_حزم_عنصر", line)
        h = as_handle(a[0], ("قائمة_حزم_سفر",),
                      "بدل_حزم_عنصر", line)
        idx = packing_index(h, a[1], line)
        h["items"][idx]["محزوم"] = not h["items"][idx]["محزوم"]
        fire(h, packing_out(h), line)
        return packing_out(h)

    def b_packing_set(a, line):
        arity(a, 3, 3, "عين_حزم_عنصر", line)
        h = as_handle(a[0], ("قائمة_حزم_سفر",),
                      "عين_حزم_عنصر", line)
        idx = packing_index(h, a[1], line)
        new = bool(a[2])
        if h["items"][idx]["محزوم"] != new:
            h["items"][idx]["محزوم"] = new
            fire(h, packing_out(h), line)
        return packing_out(h)

    def b_packing_add(a, line):
        arity(a, 2, 3, "ضف_عنصر_حزم", line)
        h = as_handle(a[0], ("قائمة_حزم_سفر",), "ضف_عنصر_حزم", line)
        title = _text(a[1]).strip()
        if not title:
            raise SahlError("ضف_عنصر_حزم العنوان فاضي", line)
        if any(i["عنوان"] == title for i in h["items"]):
            raise SahlError(f"عنصر حزم موجود أصلاً «{title}»", line)
        if len(h["items"]) >= 60:
            raise SahlError("قائمة_حزم_سفر آخرها 60 عنصراً", line)
        category = _text(a[2]).strip() if len(a) > 2 else "عام"
        h["items"].append({"عنوان": title,
                           "فئة": category or "عام",
                           "محزوم": False})
        fire(h, packing_out(h), line)
        return packing_out(h)

    def b_packing_progress(a, line):
        arity(a, 1, 1, "تقدم_حزم_سفر", line)
        h = as_handle(a[0], ("قائمة_حزم_سفر",),
                      "تقدم_حزم_سفر", line)
        packed = sum(1 for i in h["items"] if i["محزوم"])
        return goal_percent(packed, len(h["items"]))

    def b_packing_missing(a, line):
        arity(a, 1, 1, "عناصر_ناقصة_حزم", line)
        h = as_handle(a[0], ("قائمة_حزم_سفر",),
                      "عناصر_ناقصة_حزم", line)
        return [i["عنوان"] for i in h["items"] if not i["محزوم"]]

    # ---------- سفر: بطاقة صعود ----------
    def b_boarding(a, line):
        a, cb = split_cb(a)
        arity(a, 6, 7, "بطاقة_صعود_طائرة", line)
        passenger, flight = _text(a[0]).strip(), _text(a[1]).strip()
        origin, dest = _text(a[2]).strip(), _text(a[3]).strip()
        gate, seat = _text(a[4]).strip(), _text(a[5]).strip()
        if not passenger or not flight or not origin or not dest:
            raise SahlError(
                "بطاقة_صعود_طائرة محتاجة راكب ورحلة ومن وإلى", line)
        minutes = int(_num(a[6])) if len(a) > 6 else 90
        show(f"[بطاقة صعود طائرة: {flight}]")
        return handle("بطاقة_صعود_طائرة", passenger=passenger,
                      flight=flight, origin=origin, dest=dest,
                      gate=gate, seat=seat, minutes=minutes,
                      checked=False, __cb=cb)

    def boarding_out(h):
        return {"راكب": h["passenger"], "رحلة": h["flight"],
                "من": h["origin"], "الى": h["dest"],
                "بوابة": h["gate"], "مقعد": h["seat"],
                "دقائق": h["minutes"],
                "حالة": boarding_status(h["minutes"]),
                "مسجل": h["checked"]}

    def boarding_fire(h, line):
        fire(h, boarding_out(h), line)
        return boarding_out(h)

    def b_boarding_value(a, line):
        arity(a, 1, 1, "قيمة_بطاقة_صعود", line)
        return boarding_out(as_handle(
            a[0], ("بطاقة_صعود_طائرة",), "قيمة_بطاقة_صعود", line))

    def b_boarding_gate(a, line):
        arity(a, 2, 2, "عين_بوابة_صعود", line)
        h = as_handle(a[0], ("بطاقة_صعود_طائرة",),
                      "عين_بوابة_صعود", line)
        gate = _text(a[1]).strip()
        if not gate:
            raise SahlError("عين_بوابة_صعود البوابة فاضية", line)
        if gate != h["gate"]:
            h["gate"] = gate
            return boarding_fire(h, line)
        return boarding_out(h)

    def b_boarding_minutes(a, line):
        arity(a, 2, 2, "عين_دقائق_صعود", line)
        h = as_handle(a[0], ("بطاقة_صعود_طائرة",),
                      "عين_دقائق_صعود", line)
        minutes = int(_num(a[1]))
        if minutes != h["minutes"]:
            h["minutes"] = minutes
            return boarding_fire(h, line)
        return boarding_out(h)

    def b_boarding_status(a, line):
        arity(a, 1, 1, "حالة_صعود_طائرة", line)
        h = as_handle(a[0], ("بطاقة_صعود_طائرة",),
                      "حالة_صعود_طائرة", line)
        return boarding_status(h["minutes"])

    def b_boarding_toggle(a, line):
        arity(a, 1, 1, "بدل_تسجيل_صعود", line)
        h = as_handle(a[0], ("بطاقة_صعود_طائرة",),
                      "بدل_تسجيل_صعود", line)
        h["checked"] = not h["checked"]
        return boarding_fire(h, line)

    def b_boarding_checked(a, line):
        arity(a, 1, 1, "هل_مسجل_صعود", line)
        return as_handle(a[0], ("بطاقة_صعود_طائرة",),
                         "هل_مسجل_صعود", line)["checked"]

    # ---------- سفر: محول وحدات ----------
    _UNIT_LABELS = {
        "كم_ميل": ("كيلومتر", "ميل"),
        "ميل_كم": ("ميل", "كيلومتر"),
        "كجم_رطل": ("كيلوجرام", "رطل"),
        "رطل_كجم": ("رطل", "كيلوجرام"),
        "مئوي_فهرنهايت": ("درجة مئوية", "فهرنهايت"),
        "فهرنهايت_مئوي": ("فهرنهايت", "درجة مئوية"),
        "كم_ساعة_ميل_ساعة": ("كم/ساعة", "ميل/ساعة"),
        "ميل_ساعة_كم_ساعة": ("ميل/ساعة", "كم/ساعة"),
        "لتر_جالون": ("لتر", "جالون"),
        "جالون_لتر": ("جالون", "لتر"),
        "متر_قدم": ("متر", "قدم"),
        "قدم_متر": ("قدم", "متر"),
    }

    def b_units(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 2, "محول_وحدات_سفر", line)
        kind = _text(a[0]).strip() if a else "كم_ميل"
        if kind not in _UNIT_LABELS:
            raise SahlError(
                "محول_وحدات_سفر نوع التحويل مش معروف «"
                + kind + "»", line)
        value = _norm(_num(a[1])) if len(a) > 1 else 100
        show("[محول وحدات سفر]")
        return handle("محول_وحدات_سفر", kind=kind, value=value,
                      __cb=cb)

    def units_out(h):
        src, dst = _UNIT_LABELS[h["kind"]]
        return {"نوع": h["kind"], "قيمة": h["value"],
                "من": src, "الى": dst,
                "نتيجة": travel_unit_convert(h["kind"], h["value"])}

    def units_fire(h, line):
        fire(h, units_out(h), line)
        return units_out(h)

    def b_units_value(a, line):
        arity(a, 1, 1, "قيمة_محول_وحدات", line)
        return units_out(as_handle(
            a[0], ("محول_وحدات_سفر",), "قيمة_محول_وحدات", line))

    def b_units_set_value(a, line):
        arity(a, 2, 2, "عين_قيمة_وحدات", line)
        h = as_handle(a[0], ("محول_وحدات_سفر",),
                      "عين_قيمة_وحدات", line)
        new = _norm(_num(a[1]))
        if new != h["value"]:
            h["value"] = new
            return units_fire(h, line)
        return units_out(h)

    def b_units_set_kind(a, line):
        arity(a, 2, 2, "بدل_نوع_وحدات", line)
        h = as_handle(a[0], ("محول_وحدات_سفر",),
                      "بدل_نوع_وحدات", line)
        kind = _text(a[1]).strip()
        if kind not in _UNIT_LABELS:
            raise SahlError(
                "بدل_نوع_وحدات نوع التحويل مش معروف «"
                + kind + "»", line)
        if kind != h["kind"]:
            h["kind"] = kind
            return units_fire(h, line)
        return units_out(h)

    def b_units_result(a, line):
        arity(a, 1, 1, "نتيجة_وحدات", line)
        h = as_handle(a[0], ("محول_وحدات_سفر",),
                      "نتيجة_وحدات", line)
        return travel_unit_convert(h["kind"], h["value"])

    # ---------- دوال نقية + تسجيل ----------
    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    table = {
        "حلقة_نشاط_يومي": b_activity,
        "قيمة_نشاط_يومي": b_activity_value,
        "عين_نشاط_يومي": b_activity_set,
        "زود_نشاط_يومي": b_activity_add,
        "نسبة_نشاط_يومي": b_activity_percent,
        "باقي_نشاط_يومي": b_activity_remaining,
        "هل_اكتمل_نشاط": b_activity_complete,
        "متتبع_ماء_يومي": b_water,
        "قيمة_ماء_يومي": b_water_value,
        "اشرب_كوب_ماء": b_water_drink,
        "عين_اكواب_ماء": b_water_set,
        "صفر_ماء_يومي": b_water_reset,
        "نسبة_ماء_يومي": b_water_percent,
        "مؤقت_تنفس_هادي": b_breathing,
        "قيمة_تنفس": b_breathing_value,
        "تقدم_تنفس": b_breathing_advance,
        "ابدا_تنفس": b_breathing_start,
        "اوقف_تنفس": b_breathing_pause,
        "صفر_تنفس": b_breathing_reset,
        "مرحلة_تنفس_حالية": b_breathing_phase,
        "سجل_مزاج_يومي": b_mood,
        "قيمة_مزاج": b_mood_value,
        "عين_مزاج_يوم": b_mood_set,
        "متوسط_مزاج": b_mood_average,
        "افضل_يوم_مزاج": b_mood_best,
        "حدث_مزاج": b_mood_update,
        "مخطط_ميزانية_شهرية": b_budget,
        "قيمة_ميزانية": b_budget_value,
        "اصرف_ميزانية": b_budget_spend,
        "عين_حد_ميزانية": b_budget_limit,
        "مجموع_ميزانية": b_budget_total,
        "باقي_ميزانية": b_budget_remaining,
        "بنود_تجاوزت_ميزانية": b_budget_over,
        "متتبع_ادخار_هدف": b_savings,
        "قيمة_ادخار": b_savings_value,
        "اودع_ادخار": b_savings_deposit,
        "اسحب_ادخار": b_savings_withdraw,
        "نسبة_ادخار": b_savings_percent,
        "باقي_ادخار": b_savings_remaining,
        "هل_اكتمل_ادخار": b_savings_complete,
        "قائمة_فواتير_شهرية": b_bills,
        "قيمة_فواتير": b_bills_value,
        "بدل_دفع_فاتورة": b_bill_toggle,
        "عين_دفع_فاتورة": b_bill_set,
        "مجموع_فواتير": b_bills_total,
        "مدفوع_فواتير": b_bills_paid,
        "باقي_فواتير": b_bills_remaining,
        "فواتير_غير_مدفوعة": b_bills_unpaid,
        "محول_عملات_سريع": b_currency,
        "قيمة_محول_عملات": b_currency_value,
        "عين_مبلغ_عملات": b_currency_amount,
        "حول_عملة": b_currency_convert,
        "عين_سعر_عملة": b_currency_rate_set,
        "بطاقات_مراجعة_دراسية": b_flashcards,
        "قيمة_بطاقات_مراجعة": b_flashcards_value,
        "اقلب_بطاقة_مراجعة": b_flashcard_flip,
        "بطاقة_مراجعة_تالية": b_flashcard_next,
        "بطاقة_مراجعة_سابقة": b_flashcard_prev,
        "علم_بطاقة_مراجعة": b_flashcard_mark,
        "تقدم_بطاقات_مراجعة": b_flashcards_progress,
        "جلسة_تركيز_دراسية": b_focus,
        "قيمة_جلسة_تركيز": b_focus_value,
        "تقدم_جلسة_تركيز": b_focus_advance,
        "اكمل_مرحلة_تركيز": b_focus_complete,
        "صفر_جلسة_تركيز": b_focus_reset,
        "مرحلة_جلسة_تركيز": b_focus_phase,
        "خطة_مذاكرة_أسبوعية": b_study_plan,
        "قيمة_خطة_مذاكرة": b_study_value,
        "سجل_مذاكرة": b_study_log,
        "تقدم_خطة_مذاكرة": b_study_progress,
        "اضعف_مادة_خطة": b_study_weakest,
        "حدث_خطة_مذاكرة": b_study_update,
        "اختبار_قصير_تفاعلي": b_quiz,
        "قيمة_اختبار_قصير": b_quiz_value,
        "اجب_اختبار_قصير": b_quiz_answer,
        "نتيجة_اختبار_قصير": b_quiz_result,
        "صفر_اختبار_قصير": b_quiz_reset,
        "هل_انتهى_اختبار": b_quiz_finished,
        "خط_سير_رحلة_يومي": b_itinerary,
        "قيمة_خط_سير": b_itinerary_value,
        "اكمل_محطة_رحلة": b_itinerary_complete,
        "اختر_محطة_رحلة": b_itinerary_select,
        "تقدم_خط_سير": b_itinerary_progress,
        "محطة_رحلة_حالية": b_itinerary_current,
        "قائمة_حزم_سفر": b_packing,
        "قيمة_حزم_سفر": b_packing_value,
        "بدل_حزم_عنصر": b_packing_toggle,
        "عين_حزم_عنصر": b_packing_set,
        "ضف_عنصر_حزم": b_packing_add,
        "تقدم_حزم_سفر": b_packing_progress,
        "عناصر_ناقصة_حزم": b_packing_missing,
        "بطاقة_صعود_طائرة": b_boarding,
        "قيمة_بطاقة_صعود": b_boarding_value,
        "عين_بوابة_صعود": b_boarding_gate,
        "عين_دقائق_صعود": b_boarding_minutes,
        "حالة_صعود_طائرة": b_boarding_status,
        "بدل_تسجيل_صعود": b_boarding_toggle,
        "هل_مسجل_صعود": b_boarding_checked,
        "محول_وحدات_سفر": b_units,
        "قيمة_محول_وحدات": b_units_value,
        "عين_قيمة_وحدات": b_units_set_value,
        "بدل_نوع_وحدات": b_units_set_kind,
        "نتيجة_وحدات": b_units_result,
        "نسبة_هدف_يومي": pure(goal_percent, 2, 2, "نسبة_هدف_يومي"),
        "وصف_مزاج": pure(mood_label, 1, 1, "وصف_مزاج"),
        "مرحلة_تنفس_من_ثواني": pure(
            breathing_phase_at, 1, 4, "مرحلة_تنفس_من_ثواني"),
        "تحويل_عملة_بسعر": pure(
            currency_convert_rate, 3, 3, "تحويل_عملة_بسعر"),
        "نتيجة_اختبار_نسبة": pure(
            quiz_score_percent, 2, 2, "نتيجة_اختبار_نسبة"),
        "حالة_صعود_من_دقائق": pure(
            boarding_status, 1, 1, "حالة_صعود_من_دقائق"),
        "تحويل_وحدة_سفر": pure(
            travel_unit_convert, 2, 2, "تحويل_وحدة_سفر"),
        "مكونات_صحة_مال_دراسة_سفر": pure(
            lambda: list(WAVE_G_COMPONENTS), 0, 0,
            "مكونات_صحة_مال_دراسة_سفر"),
    }
    # بدائل إنجليزية بنفس الدالة
    english = {}
    for ar, en, _java in _CONTAINER_SPECS:
        english[en] = table[ar]
    for ar, en, _java, _lo, _hi in _SPECS:
        english[en] = table[ar]
    table.update(english)
    return table
