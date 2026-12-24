"""موجة J (3 ساعات) — بيت وتسوق ومجتمع وعمل: 16 مكوناً
جديداً مميزاً عن موجة G (صحة/مال/دراسة/سفر) وموجة E
(ألعاب/وسائط/ذكاء/ويب) وموجة 42 (رسوم/حقول/زجاج):
بيت ومطبخ (مؤقت خطوات وصفة، مقياس مقادير، مخزون مطبخ،
متتبع نباتات)، تسوق (سلة شراء، متتبع توصيل، مقارن أسعار،
محفظة كوبونات)، مجتمع (فعاليات حي، متطوعين مبادرة،
استطلاع محلي، دليل خدمات حي)، وعمل (ورديات، اجتماعات
فريق، معالم مشروع، بطاقة حضور). نفس الدلالات في
runtime/com/sahl/runtime/SahlWaveJ.java.

حدود صادقة: المفسر بيحتفظ بحالة المكون وبينادي الرد عند
التغيير وبيطبع سطر معاينة بس — مابيرسمش ولا بيشغل مؤقت
خلفي ولا بيبعت إشعار. الرسم واللمس في APK بس. المؤقت
يتقدم بدقائق صريحة من التطبيق مش عدّاد خلفي؛ المخزون
والنباتات أعداد يدخلها التطبيق مش حساسات؛ السلة
والكوبونات والأسعار حسابات محلية من بيانات معطاة مش دفع
ولا سعر حي ولا متجر فعلي؛ التوصيل مراحل يعينها التطبيق
مش تتبع GPS ولا شركة شحن؛ الفعاليات والتطوع والاستطلاع
حالة محلية على الجهاز مش حجز ولا تصويت على خادم؛ الحضور
والورديات تسجيل محلي مش نظام موارد بشرية.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_J_ARITY", "WAVE_J_CONTAINER", "check_wave_j",
           "make_wave_j_builtins", "WAVE_J_COMPONENTS",
           "scale_quantity", "discount_amount",
           "total_after_discount", "vote_percent",
           "minutes_between_times", "stock_status",
           "offer_total", "shift_end_hour", "parse_clock",
           "validate_recipe_steps", "validate_ingredients",
           "validate_pantry", "validate_plants",
           "validate_cart", "validate_price_offers",
           "validate_coupons", "validate_events",
           "validate_volunteers", "validate_services",
           "validate_shifts", "validate_meetings",
           "validate_milestones", "validate_poll_options",
           "validate_delivery_stages"]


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


def _round1(v):
    return _norm(math.floor(v * 10 + 0.5) / 10)


def _round2(v):
    return _norm(math.floor(v * 100 + 0.5) / 100
                 if v >= 0 else -math.floor(-v * 100 + 0.5) / 100)


def _percent(current, total):
    total = _num(total)
    if total <= 0:
        return 0
    return _round1(max(0.0, min(100.0, _num(current) / total * 100)))


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def scale_quantity(qty, base_servings, target_servings):
    """كمية مكون بعد تغيير الحصص: كمية × هدف ÷ أساس."""
    base = _num(base_servings)
    if base <= 0 or _num(target_servings) <= 0:
        return 0
    return _round2(max(0.0, _num(qty))
                   * _num(target_servings) / base)


def discount_amount(amount, percent):
    """قيمة الخصم بالجنيه من مبلغ ونسبة 0..100."""
    pct = max(0.0, min(100.0, _num(percent)))
    return _round2(max(0.0, _num(amount)) * pct / 100)


def total_after_discount(amount, percent):
    """المبلغ بعد خصم نسبة منه."""
    return _round2(max(0.0, _num(amount))
                   - discount_amount(amount, percent))


def vote_percent(votes, total):
    """نسبة خيار استطلاع من مجموع الأصوات."""
    return _percent(votes, total)


_CLOCK = re.compile(r"^(\d{1,2}):(\d{2})$")


def parse_clock(value):
    """«09:30» -> دقائق من منتصف الليل، أو -1 لو غلط."""
    m = _CLOCK.match(_text(value).strip())
    if not m:
        return -1
    hour, minute = int(m.group(1)), int(m.group(2))
    if hour > 23 or minute > 59:
        return -1
    return hour * 60 + minute


def minutes_between_times(start, end, break_minutes=0):
    """دقائق بين وقتين ناقص الراحة؛ الخروج قبل الدخول
    يعني وردية ليلية بتكمل لتاني يوم."""
    s, e = parse_clock(start), parse_clock(end)
    if s < 0 or e < 0:
        return 0
    diff = e - s
    if diff < 0:
        diff += 24 * 60
    return max(0, diff - max(0, int(_num(break_minutes))))


def stock_status(qty, minimum):
    """حالة مخزون: ناقص (<= الحد) / قريب / كفاية."""
    q, lo = _num(qty), _num(minimum)
    if q <= lo:
        return "ناقص"
    if q <= lo * 1.5:
        return "قريب يخلص"
    return "كفاية"


def offer_total(price, shipping):
    """مجموع عرض شراء: سعر + شحن (الاتنين غير سالبين)."""
    return _round2(max(0.0, _num(price))
                   + max(0.0, _num(shipping)))


def shift_end_hour(start_hour, hours):
    """ساعة انتهاء وردية مع اللف بعد منتصف الليل."""
    return _norm((_num(start_hour) + max(0.0, _num(hours))) % 24)


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def _titled(value, lo, hi, label, line, fields):
    """عناصر {عنوان، ...حقول} أو قوائم بنفس الترتيب."""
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


def _positive(rows, field, label, line):
    for row in rows:
        if _num(row[field]) <= 0:
            raise SahlError(
                f"{field} «{row['عنوان']}» في {label} لازم موجب", line)
    return rows


def _non_negative(rows, field, label, line):
    for row in rows:
        if _num(row[field]) < 0:
            raise SahlError(
                f"{field} «{row['عنوان']}» في {label} ماينفعش سالب",
                line)
    return rows


def validate_recipe_steps(value, line=None):
    out = _titled(value, 1, 30, "مؤقت_وصفة_خطوات", line,
                  [("دقائق", "minutes", "num")])
    return _positive(out, "دقائق", "مؤقت_وصفة_خطوات", line)


def validate_ingredients(value, line=None):
    out = _titled(value, 1, 60, "مقياس_مقادير_وصفة", line,
                  [("كمية", "qty", "num"), ("وحدة", "unit", "text")])
    _positive(out, "كمية", "مقياس_مقادير_وصفة", line)
    for row in out:
        if not row["وحدة"]:
            row["وحدة"] = "حبة"
    return out


def validate_pantry(value, line=None):
    out = _titled(value, 1, 60, "مخزون_مطبخ_بيتي", line,
                  [("كمية", "qty", "num"), ("حد", "min", "num"),
                   ("وحدة", "unit", "text")])
    _non_negative(out, "كمية", "مخزون_مطبخ_بيتي", line)
    _non_negative(out, "حد", "مخزون_مطبخ_بيتي", line)
    for row in out:
        if not row["وحدة"]:
            row["وحدة"] = "حبة"
    return out


def validate_plants(value, line=None):
    out = _titled(value, 1, 40, "متتبع_نباتات_بيت", line,
                  [("كل_أيام", "every_days", "num"),
                   ("منذ_أيام", "days_since", "num")])
    _positive(out, "كل_أيام", "متتبع_نباتات_بيت", line)
    _non_negative(out, "منذ_أيام", "متتبع_نباتات_بيت", line)
    for row in out:
        row["كل_أيام"] = max(1, int(_num(row["كل_أيام"])))
        row["منذ_أيام"] = max(0, int(_num(row["منذ_أيام"])))
    return out


def validate_cart(value, line=None):
    out = _titled(value, 0, 50, "سلة_شراء_ذكية", line,
                  [("سعر", "price", "num"), ("كمية", "qty", "num")])
    _non_negative(out, "سعر", "سلة_شراء_ذكية", line)
    for row in out:
        qty = int(_num(row["كمية"])) if _num(row["كمية"]) else 1
        if qty <= 0:
            raise SahlError(
                f"كمية «{row['عنوان']}» في السلة لازم موجبة", line)
        row["كمية"] = qty
    return out


def validate_price_offers(value, line=None):
    out = _titled(value, 1, 20, "مقارن_أسعار_منتج", line,
                  [("سعر", "price", "num"),
                   ("شحن", "shipping", "num")])
    _non_negative(out, "سعر", "مقارن_أسعار_منتج", line)
    _non_negative(out, "شحن", "مقارن_أسعار_منتج", line)
    return out


def validate_coupons(value, line=None):
    out = _titled(value, 1, 30, "محفظة_كوبونات_خصم", line,
                  [("نسبة", "percent", "num"),
                   ("حد_أدنى", "min_spend", "num"),
                   ("مستخدم", "used", "bool")])
    for row in out:
        if not 0 < _num(row["نسبة"]) <= 100:
            raise SahlError(
                f"نسبة كوبون «{row['عنوان']}» من 1 لـ100", line)
        if _num(row["حد_أدنى"]) < 0:
            raise SahlError(
                f"حد كوبون «{row['عنوان']}» ماينفعش سالب", line)
    return out


def validate_events(value, line=None):
    out = _titled(value, 1, 30, "لوحة_فعاليات_حي", line,
                  [("يوم", "day", "text"),
                   ("مقاعد", "seats", "num"),
                   ("محجوز", "booked", "num")])
    for row in out:
        seats = int(_num(row["مقاعد"]))
        booked = int(_num(row["محجوز"]))
        if seats <= 0:
            raise SahlError(
                f"مقاعد فعالية «{row['عنوان']}» لازم موجبة", line)
        if not 0 <= booked <= seats:
            raise SahlError(
                f"محجوز فعالية «{row['عنوان']}» من 0 لمقاعدها", line)
        row["مقاعد"], row["محجوز"] = seats, booked
        if not row["يوم"]:
            row["يوم"] = "قريباً"
    return out


def validate_volunteers(value, line=None):
    out = _titled(value, 1, 30, "لوحة_متطوعين_مبادرة", line,
                  [("مطلوب", "needed", "num"),
                   ("منضم", "joined", "num")])
    for row in out:
        needed = int(_num(row["مطلوب"]))
        joined = int(_num(row["منضم"]))
        if needed <= 0:
            raise SahlError(
                f"مطلوب متطوعين «{row['عنوان']}» لازم موجب", line)
        if not 0 <= joined <= needed:
            raise SahlError(
                f"منضم «{row['عنوان']}» من 0 للمطلوب", line)
        row["مطلوب"], row["منضم"] = needed, joined
    return out


def validate_services(value, line=None):
    out = _titled(value, 1, 40, "دليل_خدمات_حي", line,
                  [("فئة", "category", "text"),
                   ("تقييم", "rating", "num"),
                   ("مسافة", "distance", "num")])
    for row in out:
        if not 0 <= _num(row["تقييم"]) <= 5:
            raise SahlError(
                f"تقييم خدمة «{row['عنوان']}» من 0 لـ5", line)
        if _num(row["مسافة"]) < 0:
            raise SahlError(
                f"مسافة خدمة «{row['عنوان']}» ماينفعش سالبة", line)
        if not row["فئة"]:
            row["فئة"] = "عام"
    return out


def validate_shifts(value, line=None):
    out = _titled(value, 1, 31, "لوحة_ورديات_عمل", line,
                  [("بداية", "start", "num"),
                   ("ساعات", "hours", "num"),
                   ("تمت", "done", "bool")])
    for row in out:
        if not 0 <= _num(row["بداية"]) < 24:
            raise SahlError(
                f"بداية وردية «{row['عنوان']}» من 0 لـ23", line)
        if not 0 < _num(row["ساعات"]) <= 24:
            raise SahlError(
                f"ساعات وردية «{row['عنوان']}» من 1 لـ24", line)
    return out


def validate_meetings(value, line=None):
    out = _titled(value, 0, 50, "متتبع_اجتماعات_فريق", line,
                  [("دقائق", "minutes", "num"),
                   ("حضور", "attendees", "num")])
    for row in out:
        if _num(row["دقائق"]) <= 0:
            raise SahlError(
                f"دقائق اجتماع «{row['عنوان']}» لازم موجبة", line)
        attendees = int(_num(row["حضور"])) \
            if _num(row["حضور"]) else 1
        if attendees <= 0:
            raise SahlError(
                f"حضور اجتماع «{row['عنوان']}» لازم موجب", line)
        row["حضور"] = attendees
    return out


def validate_milestones(value, line=None):
    out = _titled(value, 1, 30, "معالم_مشروع_صغير", line,
                  [("وزن", "weight", "num"),
                   ("نسبة", "percent", "num")])
    _positive(out, "وزن", "معالم_مشروع_صغير", line)
    for row in out:
        row["نسبة"] = _norm(max(0.0, min(100.0,
                                          _num(row["نسبة"]))))
    return out


def validate_poll_options(value, line=None):
    raw = _items(value, 2, 8, "استطلاع_مجتمع_محلي", line)
    options = [_text(o).strip() for o in raw]
    if any(not o for o in options) \
            or len(set(options)) != len(options):
        raise SahlError(
            "خيارات الاستطلاع فاضية أو مكررة", line)
    return options


def validate_delivery_stages(value, line=None):
    raw = _items(value, 2, 12, "متتبع_طلب_توصيل", line)
    stages = [_text(s).strip() for s in raw]
    if any(not s for s in stages) \
            or len(set(stages)) != len(stages):
        raise SahlError("مراحل التوصيل فاضية أو مكررة", line)
    return stages


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_مؤقت_وصفة", "recipe_timer_value", "recipeTimerValue", 1, 1),
    ("تقدم_خطوة_وصفة", "advance_recipe_step", "advanceRecipeStep", 1, 2),
    ("اكمل_خطوة_وصفة", "complete_recipe_step", "completeRecipeStep", 1, 1),
    ("خطوة_وصفة_حالية", "current_recipe_step", "currentRecipeStep", 1, 1),
    ("نسبة_تقدم_وصفة", "recipe_timer_percent", "recipeTimerPercent", 1, 1),
    ("صفر_مؤقت_وصفة", "reset_recipe_timer", "resetRecipeTimer", 1, 1),
    ("قيمة_مقادير_وصفة", "recipe_scaler_value", "recipeScalerValue", 1, 1),
    ("عين_حصص_وصفة", "set_recipe_servings", "setRecipeServings", 2, 2),
    ("حصص_وصفة", "recipe_servings", "recipeServings", 1, 1),
    ("كمية_مكون_مقاسة", "scaled_ingredient_qty", "scaledIngredientQty", 2, 2),
    ("حدث_مقادير_وصفة", "update_recipe_scaler", "updateRecipeScaler", 2, 2),
    ("قيمة_مخزون_مطبخ", "pantry_value", "pantryValue", 1, 1),
    ("استهلك_مخزون_مطبخ", "consume_pantry", "consumePantry", 3, 3),
    ("زود_مخزون_مطبخ", "restock_pantry", "restockPantry", 3, 3),
    ("عناصر_ناقصة_مطبخ", "low_pantry_items", "lowPantryItems", 1, 1),
    ("حدث_مخزون_مطبخ", "update_pantry", "updatePantry", 2, 2),
    ("قيمة_نباتات_بيت", "plants_value", "plantsValue", 1, 1),
    ("اسق_نبات_بيت", "water_plant", "waterPlant", 2, 2),
    ("قدم_يوم_نباتات", "advance_plant_days", "advancePlantDays", 1, 2),
    ("نباتات_محتاجة_ري", "plants_needing_water", "plantsNeedingWater", 1, 1),
    ("حدث_نباتات_بيت", "update_plants", "updatePlants", 2, 2),
    ("قيمة_سلة_شراء", "cart_value", "cartValue", 1, 1),
    ("ضف_للسلة", "add_to_cart", "addToCart", 3, 4),
    ("عين_كمية_سلة", "set_cart_qty", "setCartQty", 3, 3),
    ("احذف_من_سلة", "remove_from_cart", "removeFromCart", 2, 2),
    ("مجموع_سلة_شراء", "cart_total", "cartTotal", 1, 1),
    ("عدد_قطع_سلة", "cart_item_count", "cartItemCount", 1, 1),
    ("افرغ_سلة_شراء", "clear_cart", "clearCart", 1, 1),
    ("قيمة_طلب_توصيل", "delivery_value", "deliveryValue", 1, 1),
    ("تقدم_طلب_توصيل", "advance_delivery", "advanceDelivery", 1, 1),
    ("عين_مرحلة_طلب", "set_delivery_stage", "setDeliveryStage", 2, 2),
    ("مرحلة_طلب_حالية", "current_delivery_stage", "currentDeliveryStage", 1, 1),
    ("نسبة_طلب_توصيل", "delivery_percent", "deliveryPercent", 1, 1),
    ("هل_وصل_طلب", "is_delivery_done", "isDeliveryDone", 1, 1),
    ("قيمة_مقارنة_أسعار", "price_compare_value", "priceCompareValue", 1, 1),
    ("افضل_سعر_منتج", "best_price_offer", "bestPriceOffer", 1, 1),
    ("مجموع_عرض_منتج", "price_offer_total", "priceOfferTotal", 2, 2),
    ("وفر_مقارنة_أسعار", "price_compare_saving", "priceCompareSaving", 1, 1),
    ("حدث_مقارنة_أسعار", "update_price_compare", "updatePriceCompare", 2, 2),
    ("قيمة_كوبونات_خصم", "coupons_value", "couponsValue", 1, 1),
    ("افضل_كوبون_خصم", "best_coupon", "bestCoupon", 2, 2),
    ("خصم_افضل_كوبون", "best_coupon_discount", "bestCouponDiscount", 2, 2),
    ("استخدم_كوبون_خصم", "use_coupon", "useCoupon", 2, 2),
    ("حدث_كوبونات_خصم", "update_coupons", "updateCoupons", 2, 2),
    ("قيمة_فعاليات_حي", "events_value", "eventsValue", 1, 1),
    ("احجز_فعالية_حي", "book_event", "bookEvent", 2, 3),
    ("الغ_حجز_فعالية", "cancel_event_booking", "cancelEventBooking", 2, 3),
    ("مقاعد_باقية_فعالية", "event_seats_left", "eventSeatsLeft", 2, 2),
    ("فعاليات_متاحة_حي", "available_events", "availableEvents", 1, 1),
    ("قيمة_متطوعين_مبادرة", "volunteers_value", "volunteersValue", 1, 1),
    ("انضم_تطوع_مبادرة", "join_volunteer", "joinVolunteer", 2, 2),
    ("سيب_تطوع_مبادرة", "leave_volunteer", "leaveVolunteer", 2, 2),
    ("نسبة_تقدم_تطوع", "volunteer_percent", "volunteerPercent", 1, 1),
    ("مبادرات_اكتملت", "completed_initiatives", "completedInitiatives", 1, 1),
    ("قيمة_استطلاع_مجتمع", "poll_value", "pollValue", 1, 1),
    ("صوت_استطلاع_مجتمع", "vote_poll", "votePoll", 2, 2),
    ("مجموع_اصوات_استطلاع", "poll_total_votes", "pollTotalVotes", 1, 1),
    ("فائز_استطلاع_مجتمع", "poll_winner", "pollWinner", 1, 1),
    ("نسبة_خيار_استطلاع", "poll_option_percent", "pollOptionPercent", 2, 2),
    ("صفر_استطلاع_مجتمع", "reset_poll", "resetPoll", 1, 1),
    ("قيمة_خدمات_حي", "services_value", "servicesValue", 1, 1),
    ("خدمات_حسب_فئة", "services_by_category", "servicesByCategory", 2, 2),
    ("افضل_خدمة_حي", "best_service", "bestService", 1, 1),
    ("اقرب_خدمة_حي", "nearest_service", "nearestService", 1, 1),
    ("حدث_خدمات_حي", "update_services", "updateServices", 2, 2),
    ("قيمة_ورديات_عمل", "shifts_value", "shiftsValue", 1, 1),
    ("بدل_وردية_عمل", "toggle_shift", "toggleShift", 2, 2),
    ("مجموع_ساعات_ورديات", "shifts_total_hours", "shiftsTotalHours", 1, 1),
    ("ساعات_منجزة_ورديات", "shifts_done_hours", "shiftsDoneHours", 1, 1),
    ("نسبة_تقدم_ورديات", "shifts_percent", "shiftsPercent", 1, 1),
    ("قيمة_اجتماعات_فريق", "meetings_value", "meetingsValue", 1, 1),
    ("ضف_اجتماع_فريق", "add_meeting", "addMeeting", 3, 4),
    ("مجموع_دقائق_اجتماعات", "meetings_total_minutes", "meetingsTotalMinutes", 1, 1),
    ("ساعات_اشخاص_اجتماعات", "meetings_person_hours", "meetingsPersonHours", 1, 1),
    ("اطول_اجتماع_فريق", "longest_meeting", "longestMeeting", 1, 1),
    ("قيمة_معالم_مشروع", "milestones_value", "milestonesValue", 1, 1),
    ("عين_تقدم_معلم", "set_milestone_percent", "setMilestonePercent", 3, 3),
    ("تقدم_مشروع_موزون", "project_weighted_percent", "projectWeightedPercent", 1, 1),
    ("معلم_مشروع_حالي", "current_milestone", "currentMilestone", 1, 1),
    ("حدث_معالم_مشروع", "update_milestones", "updateMilestones", 2, 2),
    ("قيمة_حضور_يومي", "attendance_value", "attendanceValue", 1, 1),
    ("عين_دخول_حضور", "set_attendance_in", "setAttendanceIn", 2, 2),
    ("عين_خروج_حضور", "set_attendance_out", "setAttendanceOut", 2, 2),
    ("دقائق_عمل_حضور", "attendance_work_minutes", "attendanceWorkMinutes", 1, 1),
    ("حالة_حضور_يومي", "attendance_status", "attendanceStatus", 1, 1),
    ("مقياس_كمية_وصفة", "scale_quantity", "scaleQuantity", 3, 3),
    ("قيمة_خصم_مبلغ", "discount_amount", "discountAmount", 2, 2),
    ("مبلغ_بعد_خصم", "total_after_discount", "totalAfterDiscount", 2, 2),
    ("نسبة_تصويت_خيار", "vote_percent", "votePercent", 2, 2),
    ("دقائق_بين_وقتين", "minutes_between_times", "minutesBetweenTimes", 2, 3),
    ("حالة_مخزون_كمية", "stock_status", "stockStatus", 2, 2),
    ("مجموع_عرض_شراء", "offer_total", "offerTotal", 2, 2),
    ("ساعة_انتهاء_وردية", "shift_end_hour", "shiftEndHour", 2, 2),
    ("مكونات_بيت_تسوق_مجتمع_عمل", "wave_j_components",
     "waveJComponents", 0, 0),
]
WAVE_J_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_J_ARITY[_ar] = (_lo, _hi, f"SahlWaveJ.{_java}")
    WAVE_J_ARITY[_en] = (_lo, _hi, f"SahlWaveJ.{_java}")

_CONTAINER_SPECS = [
    ("مؤقت_وصفة_خطوات", "recipe_step_timer", "recipeStepTimer"),
    ("مقياس_مقادير_وصفة", "recipe_ingredient_scaler",
     "recipeIngredientScaler"),
    ("مخزون_مطبخ_بيتي", "home_pantry_stock", "homePantryStock"),
    ("متتبع_نباتات_بيت", "home_plant_tracker", "homePlantTracker"),
    ("سلة_شراء_ذكية", "smart_shopping_cart", "smartShoppingCart"),
    ("متتبع_طلب_توصيل", "delivery_order_tracker",
     "deliveryOrderTracker"),
    ("مقارن_أسعار_منتج", "product_price_compare",
     "productPriceCompare"),
    ("محفظة_كوبونات_خصم", "store_coupon_wallet",
     "storeCouponWallet"),
    ("لوحة_فعاليات_حي", "neighborhood_events_board",
     "neighborhoodEventsBoard"),
    ("لوحة_متطوعين_مبادرة", "volunteer_shift_board",
     "volunteerShiftBoard"),
    ("استطلاع_مجتمع_محلي", "community_poll", "communityPoll"),
    ("دليل_خدمات_حي", "local_services_directory",
     "localServicesDirectory"),
    ("لوحة_ورديات_عمل", "work_shift_board", "workShiftBoard"),
    ("متتبع_اجتماعات_فريق", "team_meeting_tracker",
     "teamMeetingTracker"),
    ("معالم_مشروع_صغير", "project_milestones", "projectMilestones"),
    ("بطاقة_حضور_يومي", "daily_attendance_card",
     "dailyAttendanceCard"),
]
WAVE_J_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_J_CONTAINER[_ar] = f"SahlWaveJ.{_java}"
    WAVE_J_CONTAINER[_en] = f"SahlWaveJ.{_java}"
WAVE_J_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_j(stmts, errors):
    """فحص دلالي للحرفيات: قوائم البيت/التسوق/المجتمع/العمل."""
    list_checks = {
        "مؤقت_وصفة_خطوات": validate_recipe_steps,
        "recipe_step_timer": validate_recipe_steps,
        "مقياس_مقادير_وصفة": validate_ingredients,
        "recipe_ingredient_scaler": validate_ingredients,
        "مخزون_مطبخ_بيتي": validate_pantry,
        "home_pantry_stock": validate_pantry,
        "متتبع_نباتات_بيت": validate_plants,
        "home_plant_tracker": validate_plants,
        "سلة_شراء_ذكية": validate_cart,
        "smart_shopping_cart": validate_cart,
        "مقارن_أسعار_منتج": validate_price_offers,
        "product_price_compare": validate_price_offers,
        "محفظة_كوبونات_خصم": validate_coupons,
        "store_coupon_wallet": validate_coupons,
        "لوحة_فعاليات_حي": validate_events,
        "neighborhood_events_board": validate_events,
        "لوحة_متطوعين_مبادرة": validate_volunteers,
        "volunteer_shift_board": validate_volunteers,
        "دليل_خدمات_حي": validate_services,
        "local_services_directory": validate_services,
        "لوحة_ورديات_عمل": validate_shifts,
        "work_shift_board": validate_shifts,
        "متتبع_اجتماعات_فريق": validate_meetings,
        "team_meeting_tracker": validate_meetings,
        "معالم_مشروع_صغير": validate_milestones,
        "project_milestones": validate_milestones,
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
                if name in ("متتبع_طلب_توصيل",
                            "delivery_order_tracker") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_delivery_stages(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("استطلاع_مجتمع_محلي", "community_poll") \
                        and len(args) > 1:
                    lit = _literal(args[1])
                    if lit is not _MISSING and lit is not None:
                        try:
                            validate_poll_options(lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("بطاقة_حضور_يومي",
                            "daily_attendance_card"):
                    for pos in (1, 2):
                        if len(args) > pos:
                            lit = _literal(args[pos])
                            if isinstance(lit, str) and lit.strip() \
                                    and parse_clock(lit) < 0:
                                errors.append(SahlError(
                                    f"وقت الحضور «{lit}» لازم "
                                    "بصيغة ساعة:دقيقة", node[3]))



def make_wave_j_builtins(out=None, call_value=None):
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
        h = {"__ui_j": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui_j") in kinds:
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

    def items_handle(kind, items, cb, label):
        show(f"[{label}: {len(items)} عنصر]")
        return handle(kind, items=items, __cb=cb)

    def items_out(h):
        return copy_list(h["items"])

    def fire_items(h, line):
        fire(h, items_out(h), line)
        return items_out(h)

    def item_at(h, value, line, label):
        titles = [i["عنوان"] for i in h["items"]]
        if not titles:
            raise SahlError(f"{label} فاضي", line)
        return h["items"][index_of(titles, value, line, label)]

    def update_items(kind, validator, label):
        def fn(a, line):
            arity(a, 2, 2, label, line)
            h = as_handle(a[0], (kind,), label, line)
            h["items"] = validator(a[1], line)
            return fire_items(h, line)
        return fn

    def value_items(kind, label):
        def fn(a, line):
            arity(a, 1, 1, label, line)
            return items_out(as_handle(a[0], (kind,), label, line))
        return fn

    # ---------- بيت: مؤقت خطوات وصفة ----------
    def b_recipe_timer(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "مؤقت_وصفة_خطوات", line)
        steps = validate_recipe_steps(a[0], line)
        show(f"[مؤقت وصفة: {len(steps)} خطوة]")
        return handle("مؤقت_وصفة_خطوات", steps=steps, index=0,
                      elapsed=0, __cb=cb)

    def recipe_total(h):
        return sum(_num(s["دقائق"]) for s in h["steps"])

    def recipe_done_minutes(h):
        done = sum(_num(s["دقائق"])
                   for s in h["steps"][:h["index"]])
        return done + _num(h["elapsed"])

    def recipe_out(h):
        finished = h["index"] >= len(h["steps"])
        return {"خطوات": copy_list(h["steps"]),
                "موضع": min(h["index"], len(h["steps"]) - 1),
                "خطوة_حالية": "خلصت الوصفة" if finished
                else h["steps"][h["index"]]["عنوان"],
                "منقضي_خطوة": _norm(_num(h["elapsed"])),
                "نسبة": _percent(recipe_done_minutes(h),
                                 recipe_total(h)),
                "انتهى": finished}

    def recipe_fire(h, line):
        fire(h, recipe_out(h), line)
        return recipe_out(h)

    def b_recipe_value(a, line):
        arity(a, 1, 1, "قيمة_مؤقت_وصفة", line)
        return recipe_out(as_handle(
            a[0], ("مؤقت_وصفة_خطوات",), "قيمة_مؤقت_وصفة", line))

    def b_recipe_advance(a, line):
        arity(a, 1, 2, "تقدم_خطوة_وصفة", line)
        h = as_handle(a[0], ("مؤقت_وصفة_خطوات",),
                      "تقدم_خطوة_وصفة", line)
        step = _num(a[1]) if len(a) > 1 else 1
        if step <= 0:
            raise SahlError("تقدم_خطوة_وصفة الدقائق لازم موجبة",
                            line)
        if h["index"] >= len(h["steps"]):
            return recipe_out(h)
        h["elapsed"] = _num(h["elapsed"]) + step
        while h["index"] < len(h["steps"]) and _num(h["elapsed"]) \
                >= _num(h["steps"][h["index"]]["دقائق"]):
            h["elapsed"] = _num(h["elapsed"]) - _num(
                h["steps"][h["index"]]["دقائق"])
            h["index"] += 1
        if h["index"] >= len(h["steps"]):
            h["elapsed"] = 0
        return recipe_fire(h, line)

    def b_recipe_complete(a, line):
        arity(a, 1, 1, "اكمل_خطوة_وصفة", line)
        h = as_handle(a[0], ("مؤقت_وصفة_خطوات",),
                      "اكمل_خطوة_وصفة", line)
        if h["index"] < len(h["steps"]):
            h["index"] += 1
            h["elapsed"] = 0
            return recipe_fire(h, line)
        return recipe_out(h)

    def b_recipe_current(a, line):
        arity(a, 1, 1, "خطوة_وصفة_حالية", line)
        return recipe_out(as_handle(
            a[0], ("مؤقت_وصفة_خطوات",),
            "خطوة_وصفة_حالية", line))["خطوة_حالية"]

    def b_recipe_percent(a, line):
        arity(a, 1, 1, "نسبة_تقدم_وصفة", line)
        return recipe_out(as_handle(
            a[0], ("مؤقت_وصفة_خطوات",),
            "نسبة_تقدم_وصفة", line))["نسبة"]

    def b_recipe_reset(a, line):
        arity(a, 1, 1, "صفر_مؤقت_وصفة", line)
        h = as_handle(a[0], ("مؤقت_وصفة_خطوات",),
                      "صفر_مؤقت_وصفة", line)
        if h["index"] or _num(h["elapsed"]):
            h["index"], h["elapsed"] = 0, 0
            return recipe_fire(h, line)
        return recipe_out(h)

    # ---------- بيت: مقياس مقادير ----------
    def b_scaler(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "مقياس_مقادير_وصفة", line)
        items = validate_ingredients(a[0], line)
        base = _num(a[1]) if len(a) > 1 else 4
        servings = _num(a[2]) if len(a) > 2 else base
        if base <= 0 or base > 100:
            raise SahlError(
                "مقياس_مقادير_وصفة الحصص الأساسية من 1 لـ100", line)
        if servings <= 0 or servings > 100:
            raise SahlError(
                "مقياس_مقادير_وصفة الحصص من 1 لـ100", line)
        show(f"[مقياس مقادير: {len(items)} مكون]")
        return handle("مقياس_مقادير_وصفة", items=items,
                      base=_norm(base), servings=_norm(servings),
                      __cb=cb)

    def scaler_out(h):
        return [{"عنوان": i["عنوان"],
                 "كمية": scale_quantity(i["كمية"], h["base"],
                                        h["servings"]),
                 "وحدة": i["وحدة"]} for i in h["items"]]

    def b_scaler_value(a, line):
        arity(a, 1, 1, "قيمة_مقادير_وصفة", line)
        return scaler_out(as_handle(
            a[0], ("مقياس_مقادير_وصفة",), "قيمة_مقادير_وصفة", line))

    def b_scaler_set(a, line):
        arity(a, 2, 2, "عين_حصص_وصفة", line)
        h = as_handle(a[0], ("مقياس_مقادير_وصفة",),
                      "عين_حصص_وصفة", line)
        servings = _num(a[1])
        if servings <= 0 or servings > 100:
            raise SahlError("عين_حصص_وصفة الحصص من 1 لـ100", line)
        if _norm(servings) != h["servings"]:
            h["servings"] = _norm(servings)
            fire(h, scaler_out(h), line)
        return scaler_out(h)

    def b_scaler_servings(a, line):
        arity(a, 1, 1, "حصص_وصفة", line)
        return as_handle(a[0], ("مقياس_مقادير_وصفة",),
                         "حصص_وصفة", line)["servings"]

    def b_scaler_qty(a, line):
        arity(a, 2, 2, "كمية_مكون_مقاسة", line)
        h = as_handle(a[0], ("مقياس_مقادير_وصفة",),
                      "كمية_مكون_مقاسة", line)
        item = item_at(h, a[1], line, "مكون وصفة")
        return scale_quantity(item["كمية"], h["base"],
                              h["servings"])

    def b_scaler_update(a, line):
        arity(a, 2, 2, "حدث_مقادير_وصفة", line)
        h = as_handle(a[0], ("مقياس_مقادير_وصفة",),
                      "حدث_مقادير_وصفة", line)
        h["items"] = validate_ingredients(a[1], line)
        fire(h, scaler_out(h), line)
        return scaler_out(h)

    # ---------- بيت: مخزون مطبخ ----------
    def b_pantry(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "مخزون_مطبخ_بيتي", line)
        return items_handle("مخزون_مطبخ_بيتي",
                            validate_pantry(a[0], line), cb,
                            "مخزون مطبخ")

    def pantry_change(label, sign):
        def fn(a, line):
            arity(a, 3, 3, label, line)
            h = as_handle(a[0], ("مخزون_مطبخ_بيتي",), label, line)
            amount = _num(a[2])
            if amount <= 0:
                raise SahlError(f"{label} الكمية لازم موجبة", line)
            item = item_at(h, a[1], line, "عنصر مخزون")
            new = _norm(max(0.0, _num(item["كمية"])
                            + sign * amount))
            if new != item["كمية"]:
                item["كمية"] = new
                return fire_items(h, line)
            return items_out(h)
        return fn

    def b_pantry_low(a, line):
        arity(a, 1, 1, "عناصر_ناقصة_مطبخ", line)
        h = as_handle(a[0], ("مخزون_مطبخ_بيتي",),
                      "عناصر_ناقصة_مطبخ", line)
        return [i["عنوان"] for i in h["items"]
                if _num(i["كمية"]) <= _num(i["حد"])]

    # ---------- بيت: نباتات ----------
    def b_plants(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "متتبع_نباتات_بيت", line)
        return items_handle("متتبع_نباتات_بيت",
                            validate_plants(a[0], line), cb,
                            "نباتات البيت")

    def b_plant_water(a, line):
        arity(a, 2, 2, "اسق_نبات_بيت", line)
        h = as_handle(a[0], ("متتبع_نباتات_بيت",),
                      "اسق_نبات_بيت", line)
        item = item_at(h, a[1], line, "نبات")
        if item["منذ_أيام"] != 0:
            item["منذ_أيام"] = 0
            return fire_items(h, line)
        return items_out(h)

    def b_plants_advance(a, line):
        arity(a, 1, 2, "قدم_يوم_نباتات", line)
        h = as_handle(a[0], ("متتبع_نباتات_بيت",),
                      "قدم_يوم_نباتات", line)
        days = int(_num(a[1])) if len(a) > 1 else 1
        if days <= 0:
            raise SahlError("قدم_يوم_نباتات الأيام لازم موجبة", line)
        for item in h["items"]:
            item["منذ_أيام"] += days
        return fire_items(h, line)

    def b_plants_due(a, line):
        arity(a, 1, 1, "نباتات_محتاجة_ري", line)
        h = as_handle(a[0], ("متتبع_نباتات_بيت",),
                      "نباتات_محتاجة_ري", line)
        return [i["عنوان"] for i in h["items"]
                if i["منذ_أيام"] >= i["كل_أيام"]]

    # ---------- تسوق: سلة شراء ----------
    def b_cart(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 1, "سلة_شراء_ذكية", line)
        items = validate_cart(a[0], line) if a else []
        return items_handle("سلة_شراء_ذكية", items, cb, "سلة شراء")

    def b_cart_add(a, line):
        arity(a, 3, 4, "ضف_للسلة", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",), "ضف_للسلة", line)
        title = _text(a[1]).strip()
        price = _num(a[2])
        qty = int(_num(a[3])) if len(a) > 3 else 1
        if not title:
            raise SahlError("ضف_للسلة اسم المنتج فاضي", line)
        if price < 0:
            raise SahlError("ضف_للسلة السعر ماينفعش سالب", line)
        if qty <= 0:
            raise SahlError("ضف_للسلة الكمية لازم موجبة", line)
        for item in h["items"]:
            if item["عنوان"] == title:
                item["كمية"] += qty
                item["سعر"] = _norm(price)
                return fire_items(h, line)
        if len(h["items"]) >= 50:
            raise SahlError("سلة_شراء_ذكية آخرها 50 منتجاً", line)
        h["items"].append({"عنوان": title, "سعر": _norm(price),
                           "كمية": qty})
        return fire_items(h, line)

    def b_cart_set_qty(a, line):
        arity(a, 3, 3, "عين_كمية_سلة", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",),
                      "عين_كمية_سلة", line)
        qty = int(_num(a[2]))
        if qty < 0:
            raise SahlError("عين_كمية_سلة الكمية ماينفعش سالبة",
                            line)
        item = item_at(h, a[1], line, "منتج سلة")
        if qty == 0:
            h["items"].remove(item)
            return fire_items(h, line)
        if item["كمية"] != qty:
            item["كمية"] = qty
            return fire_items(h, line)
        return items_out(h)

    def b_cart_remove(a, line):
        arity(a, 2, 2, "احذف_من_سلة", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",),
                      "احذف_من_سلة", line)
        h["items"].remove(item_at(h, a[1], line, "منتج سلة"))
        return fire_items(h, line)

    def b_cart_total(a, line):
        arity(a, 1, 1, "مجموع_سلة_شراء", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",),
                      "مجموع_سلة_شراء", line)
        return _round2(sum(_num(i["سعر"]) * i["كمية"]
                           for i in h["items"]))

    def b_cart_count(a, line):
        arity(a, 1, 1, "عدد_قطع_سلة", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",),
                      "عدد_قطع_سلة", line)
        return sum(i["كمية"] for i in h["items"])

    def b_cart_clear(a, line):
        arity(a, 1, 1, "افرغ_سلة_شراء", line)
        h = as_handle(a[0], ("سلة_شراء_ذكية",),
                      "افرغ_سلة_شراء", line)
        if h["items"]:
            h["items"] = []
            return fire_items(h, line)
        return items_out(h)

    # ---------- تسوق: متتبع توصيل ----------
    def b_delivery(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "متتبع_طلب_توصيل", line)
        stages = validate_delivery_stages(a[1], line)
        index = int(_num(a[2])) if len(a) > 2 else 0
        index = max(0, min(len(stages) - 1, index))
        show(f"[طلب توصيل: {_text(a[0])}]")
        return handle("متتبع_طلب_توصيل", title=_text(a[0]),
                      stages=stages, index=index, __cb=cb)

    def delivery_out(h):
        last = len(h["stages"]) - 1
        return {"عنوان": h["title"], "مراحل": list(h["stages"]),
                "موضع": h["index"],
                "مرحلة_حالية": h["stages"][h["index"]],
                "نسبة": _percent(h["index"], last),
                "وصل": h["index"] >= last}

    def delivery_set(h, index, line):
        new = max(0, min(len(h["stages"]) - 1, index))
        if new != h["index"]:
            h["index"] = new
            fire(h, delivery_out(h), line)
        return delivery_out(h)

    def b_delivery_value(a, line):
        arity(a, 1, 1, "قيمة_طلب_توصيل", line)
        return delivery_out(as_handle(
            a[0], ("متتبع_طلب_توصيل",), "قيمة_طلب_توصيل", line))

    def b_delivery_advance(a, line):
        arity(a, 1, 1, "تقدم_طلب_توصيل", line)
        h = as_handle(a[0], ("متتبع_طلب_توصيل",),
                      "تقدم_طلب_توصيل", line)
        return delivery_set(h, h["index"] + 1, line)

    def b_delivery_set(a, line):
        arity(a, 2, 2, "عين_مرحلة_طلب", line)
        h = as_handle(a[0], ("متتبع_طلب_توصيل",),
                      "عين_مرحلة_طلب", line)
        return delivery_set(
            h, index_of(h["stages"], a[1], line, "مرحلة توصيل"),
            line)

    def b_delivery_stage(a, line):
        arity(a, 1, 1, "مرحلة_طلب_حالية", line)
        return delivery_out(as_handle(
            a[0], ("متتبع_طلب_توصيل",),
            "مرحلة_طلب_حالية", line))["مرحلة_حالية"]

    def b_delivery_percent(a, line):
        arity(a, 1, 1, "نسبة_طلب_توصيل", line)
        return delivery_out(as_handle(
            a[0], ("متتبع_طلب_توصيل",),
            "نسبة_طلب_توصيل", line))["نسبة"]

    def b_delivery_done(a, line):
        arity(a, 1, 1, "هل_وصل_طلب", line)
        return delivery_out(as_handle(
            a[0], ("متتبع_طلب_توصيل",), "هل_وصل_طلب", line))["وصل"]

    # ---------- تسوق: مقارن أسعار وكوبونات ----------
    def b_prices(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "مقارن_أسعار_منتج", line)
        return items_handle("مقارن_أسعار_منتج",
                            validate_price_offers(a[0], line), cb,
                            "مقارن أسعار")

    def prices_out(h):
        return [dict(i, مجموع=offer_total(i["سعر"], i["شحن"]))
                for i in h["items"]]

    def b_prices_value(a, line):
        arity(a, 1, 1, "قيمة_مقارنة_أسعار", line)
        return prices_out(as_handle(
            a[0], ("مقارن_أسعار_منتج",),
            "قيمة_مقارنة_أسعار", line))

    def b_prices_best(a, line):
        arity(a, 1, 1, "افضل_سعر_منتج", line)
        h = as_handle(a[0], ("مقارن_أسعار_منتج",),
                      "افضل_سعر_منتج", line)
        return min(h["items"],
                   key=lambda i: offer_total(i["سعر"],
                                             i["شحن"]))["عنوان"]

    def b_prices_total(a, line):
        arity(a, 2, 2, "مجموع_عرض_منتج", line)
        h = as_handle(a[0], ("مقارن_أسعار_منتج",),
                      "مجموع_عرض_منتج", line)
        item = item_at(h, a[1], line, "عرض سعر")
        return offer_total(item["سعر"], item["شحن"])

    def b_prices_saving(a, line):
        arity(a, 1, 1, "وفر_مقارنة_أسعار", line)
        h = as_handle(a[0], ("مقارن_أسعار_منتج",),
                      "وفر_مقارنة_أسعار", line)
        totals = [offer_total(i["سعر"], i["شحن"])
                  for i in h["items"]]
        return _round2(max(totals) - min(totals))

    def b_prices_update(a, line):
        arity(a, 2, 2, "حدث_مقارنة_أسعار", line)
        h = as_handle(a[0], ("مقارن_أسعار_منتج",),
                      "حدث_مقارنة_أسعار", line)
        h["items"] = validate_price_offers(a[1], line)
        fire(h, prices_out(h), line)
        return prices_out(h)

    def b_coupons(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "محفظة_كوبونات_خصم", line)
        return items_handle("محفظة_كوبونات_خصم",
                            validate_coupons(a[0], line), cb,
                            "محفظة كوبونات")

    def best_coupon_item(h, amount):
        amount = _num(amount)
        eligible = [i for i in h["items"] if not i["مستخدم"]
                    and amount >= _num(i["حد_أدنى"])]
        if not eligible:
            return None
        return max(eligible, key=lambda i: _num(i["نسبة"]))

    def b_coupon_best(a, line):
        arity(a, 2, 2, "افضل_كوبون_خصم", line)
        h = as_handle(a[0], ("محفظة_كوبونات_خصم",),
                      "افضل_كوبون_خصم", line)
        item = best_coupon_item(h, a[1])
        return item["عنوان"] if item else ""

    def b_coupon_discount(a, line):
        arity(a, 2, 2, "خصم_افضل_كوبون", line)
        h = as_handle(a[0], ("محفظة_كوبونات_خصم",),
                      "خصم_افضل_كوبون", line)
        item = best_coupon_item(h, a[1])
        return discount_amount(a[1], item["نسبة"]) if item else 0

    def b_coupon_use(a, line):
        arity(a, 2, 2, "استخدم_كوبون_خصم", line)
        h = as_handle(a[0], ("محفظة_كوبونات_خصم",),
                      "استخدم_كوبون_خصم", line)
        item = item_at(h, a[1], line, "كوبون")
        if not item["مستخدم"]:
            item["مستخدم"] = True
            return fire_items(h, line)
        return items_out(h)


    # ---------- مجتمع: فعاليات ومتطوعين ----------
    def b_events(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_فعاليات_حي", line)
        return items_handle("لوحة_فعاليات_حي",
                            validate_events(a[0], line), cb,
                            "فعاليات الحي")

    def event_change(label, sign):
        def fn(a, line):
            arity(a, 2, 3, label, line)
            h = as_handle(a[0], ("لوحة_فعاليات_حي",), label, line)
            seats = int(_num(a[2])) if len(a) > 2 else 1
            if seats <= 0:
                raise SahlError(f"{label} المقاعد لازم موجبة", line)
            item = item_at(h, a[1], line, "فعالية")
            new = item["محجوز"] + sign * seats
            if new > item["مقاعد"]:
                raise SahlError(
                    f"فعالية «{item['عنوان']}» مافيهاش مقاعد كفاية",
                    line)
            if new < 0:
                raise SahlError(
                    f"حجز فعالية «{item['عنوان']}» أقل من الملغي",
                    line)
            item["محجوز"] = new
            return fire_items(h, line)
        return fn

    def b_event_left(a, line):
        arity(a, 2, 2, "مقاعد_باقية_فعالية", line)
        h = as_handle(a[0], ("لوحة_فعاليات_حي",),
                      "مقاعد_باقية_فعالية", line)
        item = item_at(h, a[1], line, "فعالية")
        return item["مقاعد"] - item["محجوز"]

    def b_events_available(a, line):
        arity(a, 1, 1, "فعاليات_متاحة_حي", line)
        h = as_handle(a[0], ("لوحة_فعاليات_حي",),
                      "فعاليات_متاحة_حي", line)
        return [i["عنوان"] for i in h["items"]
                if i["محجوز"] < i["مقاعد"]]

    def b_volunteers(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_متطوعين_مبادرة", line)
        return items_handle("لوحة_متطوعين_مبادرة",
                            validate_volunteers(a[0], line), cb,
                            "متطوعين مبادرة")

    def volunteer_change(label, sign):
        def fn(a, line):
            arity(a, 2, 2, label, line)
            h = as_handle(a[0], ("لوحة_متطوعين_مبادرة",),
                          label, line)
            item = item_at(h, a[1], line, "مبادرة")
            new = item["منضم"] + sign
            if new > item["مطلوب"]:
                raise SahlError(
                    f"مبادرة «{item['عنوان']}» اكتملت خلاص", line)
            if new < 0:
                raise SahlError(
                    f"مبادرة «{item['عنوان']}» مافيهاش منضم يسيب",
                    line)
            item["منضم"] = new
            return fire_items(h, line)
        return fn

    def b_volunteer_percent(a, line):
        arity(a, 1, 1, "نسبة_تقدم_تطوع", line)
        h = as_handle(a[0], ("لوحة_متطوعين_مبادرة",),
                      "نسبة_تقدم_تطوع", line)
        return _percent(sum(i["منضم"] for i in h["items"]),
                        sum(i["مطلوب"] for i in h["items"]))

    def b_volunteer_done(a, line):
        arity(a, 1, 1, "مبادرات_اكتملت", line)
        h = as_handle(a[0], ("لوحة_متطوعين_مبادرة",),
                      "مبادرات_اكتملت", line)
        return [i["عنوان"] for i in h["items"]
                if i["منضم"] >= i["مطلوب"]]

    # ---------- مجتمع: استطلاع وخدمات ----------
    def b_poll(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "استطلاع_مجتمع_محلي", line)
        options = validate_poll_options(a[1], line)
        votes = [0] * len(options)
        if len(a) > 2:
            raw = a[2]
            if not isinstance(raw, (list, tuple)) \
                    or len(raw) != len(options):
                raise SahlError(
                    "استطلاع_مجتمع_محلي الأصوات لازم بعدد الخيارات",
                    line)
            votes = []
            for v in raw:
                count = int(_num(v))
                if count < 0:
                    raise SahlError(
                        "أصوات الاستطلاع ماينفعش سالبة", line)
                votes.append(count)
        show(f"[استطلاع مجتمع: {_text(a[0])}]")
        return handle("استطلاع_مجتمع_محلي", question=_text(a[0]),
                      options=options, votes=votes, __cb=cb)

    def poll_out(h):
        total = sum(h["votes"])
        winner = ""
        if total > 0:
            winner = h["options"][h["votes"].index(max(h["votes"]))]
        return {"سؤال": h["question"], "خيارات": list(h["options"]),
                "أصوات": list(h["votes"]), "مجموع": total,
                "فائز": winner}

    def b_poll_value(a, line):
        arity(a, 1, 1, "قيمة_استطلاع_مجتمع", line)
        return poll_out(as_handle(
            a[0], ("استطلاع_مجتمع_محلي",),
            "قيمة_استطلاع_مجتمع", line))

    def b_poll_vote(a, line):
        arity(a, 2, 2, "صوت_استطلاع_مجتمع", line)
        h = as_handle(a[0], ("استطلاع_مجتمع_محلي",),
                      "صوت_استطلاع_مجتمع", line)
        idx = index_of(h["options"], a[1], line, "خيار استطلاع")
        h["votes"][idx] += 1
        fire(h, poll_out(h), line)
        return poll_out(h)

    def b_poll_total(a, line):
        arity(a, 1, 1, "مجموع_اصوات_استطلاع", line)
        return sum(as_handle(a[0], ("استطلاع_مجتمع_محلي",),
                             "مجموع_اصوات_استطلاع",
                             line)["votes"])

    def b_poll_winner(a, line):
        arity(a, 1, 1, "فائز_استطلاع_مجتمع", line)
        return poll_out(as_handle(
            a[0], ("استطلاع_مجتمع_محلي",),
            "فائز_استطلاع_مجتمع", line))["فائز"]

    def b_poll_percent(a, line):
        arity(a, 2, 2, "نسبة_خيار_استطلاع", line)
        h = as_handle(a[0], ("استطلاع_مجتمع_محلي",),
                      "نسبة_خيار_استطلاع", line)
        idx = index_of(h["options"], a[1], line, "خيار استطلاع")
        return vote_percent(h["votes"][idx], sum(h["votes"]))

    def b_poll_reset(a, line):
        arity(a, 1, 1, "صفر_استطلاع_مجتمع", line)
        h = as_handle(a[0], ("استطلاع_مجتمع_محلي",),
                      "صفر_استطلاع_مجتمع", line)
        if any(h["votes"]):
            h["votes"] = [0] * len(h["options"])
            fire(h, poll_out(h), line)
        return poll_out(h)

    def b_services(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "دليل_خدمات_حي", line)
        return items_handle("دليل_خدمات_حي",
                            validate_services(a[0], line), cb,
                            "خدمات الحي")

    def b_services_category(a, line):
        arity(a, 2, 2, "خدمات_حسب_فئة", line)
        h = as_handle(a[0], ("دليل_خدمات_حي",),
                      "خدمات_حسب_فئة", line)
        category = _text(a[1]).strip()
        return [i["عنوان"] for i in h["items"]
                if i["فئة"] == category]

    def b_service_best(a, line):
        arity(a, 1, 1, "افضل_خدمة_حي", line)
        h = as_handle(a[0], ("دليل_خدمات_حي",),
                      "افضل_خدمة_حي", line)
        return max(h["items"],
                   key=lambda i: (_num(i["تقييم"]),
                                  -_num(i["مسافة"])))["عنوان"]

    def b_service_nearest(a, line):
        arity(a, 1, 1, "اقرب_خدمة_حي", line)
        h = as_handle(a[0], ("دليل_خدمات_حي",),
                      "اقرب_خدمة_حي", line)
        return min(h["items"],
                   key=lambda i: (_num(i["مسافة"]),
                                  -_num(i["تقييم"])))["عنوان"]

    # ---------- عمل: ورديات واجتماعات ----------
    def b_shifts(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_ورديات_عمل", line)
        return items_handle("لوحة_ورديات_عمل",
                            validate_shifts(a[0], line), cb,
                            "ورديات عمل")

    def b_shift_toggle(a, line):
        arity(a, 2, 2, "بدل_وردية_عمل", line)
        h = as_handle(a[0], ("لوحة_ورديات_عمل",),
                      "بدل_وردية_عمل", line)
        item = item_at(h, a[1], line, "وردية")
        item["تمت"] = not item["تمت"]
        return fire_items(h, line)

    def b_shifts_total(a, line):
        arity(a, 1, 1, "مجموع_ساعات_ورديات", line)
        h = as_handle(a[0], ("لوحة_ورديات_عمل",),
                      "مجموع_ساعات_ورديات", line)
        return _norm(sum(_num(i["ساعات"]) for i in h["items"]))

    def b_shifts_done(a, line):
        arity(a, 1, 1, "ساعات_منجزة_ورديات", line)
        h = as_handle(a[0], ("لوحة_ورديات_عمل",),
                      "ساعات_منجزة_ورديات", line)
        return _norm(sum(_num(i["ساعات"]) for i in h["items"]
                         if i["تمت"]))

    def b_shifts_percent(a, line):
        arity(a, 1, 1, "نسبة_تقدم_ورديات", line)
        h = as_handle(a[0], ("لوحة_ورديات_عمل",),
                      "نسبة_تقدم_ورديات", line)
        return _percent(
            sum(_num(i["ساعات"]) for i in h["items"] if i["تمت"]),
            sum(_num(i["ساعات"]) for i in h["items"]))

    def b_meetings(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 1, "متتبع_اجتماعات_فريق", line)
        items = validate_meetings(a[0], line) if a else []
        return items_handle("متتبع_اجتماعات_فريق", items, cb,
                            "اجتماعات فريق")

    def b_meeting_add(a, line):
        arity(a, 3, 4, "ضف_اجتماع_فريق", line)
        h = as_handle(a[0], ("متتبع_اجتماعات_فريق",),
                      "ضف_اجتماع_فريق", line)
        title = _text(a[1]).strip()
        minutes = _num(a[2])
        attendees = int(_num(a[3])) if len(a) > 3 else 1
        if not title:
            raise SahlError("ضف_اجتماع_فريق اسم الاجتماع فاضي",
                            line)
        if any(i["عنوان"] == title for i in h["items"]):
            raise SahlError(
                f"اجتماع «{title}» موجود خلاص", line)
        if minutes <= 0:
            raise SahlError("ضف_اجتماع_فريق الدقائق لازم موجبة",
                            line)
        if attendees <= 0:
            raise SahlError("ضف_اجتماع_فريق الحضور لازم موجب", line)
        if len(h["items"]) >= 50:
            raise SahlError(
                "متتبع_اجتماعات_فريق آخره 50 اجتماعاً", line)
        h["items"].append({"عنوان": title,
                           "دقائق": _norm(minutes),
                           "حضور": attendees})
        return fire_items(h, line)

    def b_meetings_total(a, line):
        arity(a, 1, 1, "مجموع_دقائق_اجتماعات", line)
        h = as_handle(a[0], ("متتبع_اجتماعات_فريق",),
                      "مجموع_دقائق_اجتماعات", line)
        return _norm(sum(_num(i["دقائق"]) for i in h["items"]))

    def b_meetings_person_hours(a, line):
        arity(a, 1, 1, "ساعات_اشخاص_اجتماعات", line)
        h = as_handle(a[0], ("متتبع_اجتماعات_فريق",),
                      "ساعات_اشخاص_اجتماعات", line)
        return _round1(sum(_num(i["دقائق"]) * i["حضور"]
                           for i in h["items"]) / 60)

    def b_meeting_longest(a, line):
        arity(a, 1, 1, "اطول_اجتماع_فريق", line)
        h = as_handle(a[0], ("متتبع_اجتماعات_فريق",),
                      "اطول_اجتماع_فريق", line)
        if not h["items"]:
            return ""
        return max(h["items"],
                   key=lambda i: _num(i["دقائق"]))["عنوان"]

    # ---------- عمل: معالم مشروع وحضور ----------
    def b_milestones(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "معالم_مشروع_صغير", line)
        return items_handle("معالم_مشروع_صغير",
                            validate_milestones(a[0], line), cb,
                            "معالم مشروع")

    def b_milestone_set(a, line):
        arity(a, 3, 3, "عين_تقدم_معلم", line)
        h = as_handle(a[0], ("معالم_مشروع_صغير",),
                      "عين_تقدم_معلم", line)
        item = item_at(h, a[1], line, "معلم مشروع")
        new = _norm(max(0.0, min(100.0, _num(a[2]))))
        if new != item["نسبة"]:
            item["نسبة"] = new
            return fire_items(h, line)
        return items_out(h)

    def b_project_percent(a, line):
        arity(a, 1, 1, "تقدم_مشروع_موزون", line)
        h = as_handle(a[0], ("معالم_مشروع_صغير",),
                      "تقدم_مشروع_موزون", line)
        weight = sum(_num(i["وزن"]) for i in h["items"])
        done = sum(_num(i["وزن"]) * _num(i["نسبة"])
                   for i in h["items"])
        return _round1(done / weight) if weight else 0

    def b_milestone_current(a, line):
        arity(a, 1, 1, "معلم_مشروع_حالي", line)
        h = as_handle(a[0], ("معالم_مشروع_صغير",),
                      "معلم_مشروع_حالي", line)
        for item in h["items"]:
            if _num(item["نسبة"]) < 100:
                return item["عنوان"]
        return "اكتمل المشروع"

    def attendance_check(value, label, line):
        text = _text(value).strip()
        if text and parse_clock(text) < 0:
            raise SahlError(
                f"{label} الوقت «{text}» لازم بصيغة ساعة:دقيقة",
                line)
        return text

    def b_attendance(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 4, "بطاقة_حضور_يومي", line)
        checkin = attendance_check(a[1], "بطاقة_حضور_يومي", line) \
            if len(a) > 1 else ""
        checkout = attendance_check(a[2], "بطاقة_حضور_يومي", line) \
            if len(a) > 2 else ""
        break_min = int(_num(a[3])) if len(a) > 3 else 0
        if not 0 <= break_min <= 480:
            raise SahlError(
                "بطاقة_حضور_يومي الراحة من 0 لـ480 دقيقة", line)
        show(f"[بطاقة حضور: {_text(a[0])}]")
        return handle("بطاقة_حضور_يومي", name=_text(a[0]),
                      checkin=checkin, checkout=checkout,
                      break_min=break_min, __cb=cb)

    def attendance_out(h):
        minutes = minutes_between_times(
            h["checkin"], h["checkout"], h["break_min"]) \
            if h["checkin"] and h["checkout"] else 0
        status = "لسه مادخلش" if not h["checkin"] else \
            "شغال دلوقتي" if not h["checkout"] else "خلص اليوم"
        return {"اسم": h["name"], "دخول": h["checkin"],
                "خروج": h["checkout"], "راحة": h["break_min"],
                "دقائق_عمل": minutes, "حالة": status}

    def attendance_set(field, label):
        def fn(a, line):
            arity(a, 2, 2, label, line)
            h = as_handle(a[0], ("بطاقة_حضور_يومي",), label, line)
            value = attendance_check(a[1], label, line)
            if not value:
                raise SahlError(f"{label} الوقت فاضي", line)
            if h[field] != value:
                h[field] = value
                fire(h, attendance_out(h), line)
            return attendance_out(h)
        return fn

    def b_attendance_value(a, line):
        arity(a, 1, 1, "قيمة_حضور_يومي", line)
        return attendance_out(as_handle(
            a[0], ("بطاقة_حضور_يومي",), "قيمة_حضور_يومي", line))

    def b_attendance_minutes(a, line):
        arity(a, 1, 1, "دقائق_عمل_حضور", line)
        return attendance_out(as_handle(
            a[0], ("بطاقة_حضور_يومي",),
            "دقائق_عمل_حضور", line))["دقائق_عمل"]

    def b_attendance_status(a, line):
        arity(a, 1, 1, "حالة_حضور_يومي", line)
        return attendance_out(as_handle(
            a[0], ("بطاقة_حضور_يومي",),
            "حالة_حضور_يومي", line))["حالة"]

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    table = {
        "مؤقت_وصفة_خطوات": b_recipe_timer,
        "قيمة_مؤقت_وصفة": b_recipe_value,
        "تقدم_خطوة_وصفة": b_recipe_advance,
        "اكمل_خطوة_وصفة": b_recipe_complete,
        "خطوة_وصفة_حالية": b_recipe_current,
        "نسبة_تقدم_وصفة": b_recipe_percent,
        "صفر_مؤقت_وصفة": b_recipe_reset,
        "مقياس_مقادير_وصفة": b_scaler,
        "قيمة_مقادير_وصفة": b_scaler_value,
        "عين_حصص_وصفة": b_scaler_set,
        "حصص_وصفة": b_scaler_servings,
        "كمية_مكون_مقاسة": b_scaler_qty,
        "حدث_مقادير_وصفة": b_scaler_update,
        "مخزون_مطبخ_بيتي": b_pantry,
        "قيمة_مخزون_مطبخ": value_items(
            "مخزون_مطبخ_بيتي", "قيمة_مخزون_مطبخ"),
        "استهلك_مخزون_مطبخ": pantry_change(
            "استهلك_مخزون_مطبخ", -1),
        "زود_مخزون_مطبخ": pantry_change("زود_مخزون_مطبخ", 1),
        "عناصر_ناقصة_مطبخ": b_pantry_low,
        "حدث_مخزون_مطبخ": update_items(
            "مخزون_مطبخ_بيتي", validate_pantry, "حدث_مخزون_مطبخ"),
        "متتبع_نباتات_بيت": b_plants,
        "قيمة_نباتات_بيت": value_items(
            "متتبع_نباتات_بيت", "قيمة_نباتات_بيت"),
        "اسق_نبات_بيت": b_plant_water,
        "قدم_يوم_نباتات": b_plants_advance,
        "نباتات_محتاجة_ري": b_plants_due,
        "حدث_نباتات_بيت": update_items(
            "متتبع_نباتات_بيت", validate_plants, "حدث_نباتات_بيت"),
        "سلة_شراء_ذكية": b_cart,
        "قيمة_سلة_شراء": value_items("سلة_شراء_ذكية",
                                      "قيمة_سلة_شراء"),
        "ضف_للسلة": b_cart_add,
        "عين_كمية_سلة": b_cart_set_qty,
        "احذف_من_سلة": b_cart_remove,
        "مجموع_سلة_شراء": b_cart_total,
        "عدد_قطع_سلة": b_cart_count,
        "افرغ_سلة_شراء": b_cart_clear,
        "متتبع_طلب_توصيل": b_delivery,
        "قيمة_طلب_توصيل": b_delivery_value,
        "تقدم_طلب_توصيل": b_delivery_advance,
        "عين_مرحلة_طلب": b_delivery_set,
        "مرحلة_طلب_حالية": b_delivery_stage,
        "نسبة_طلب_توصيل": b_delivery_percent,
        "هل_وصل_طلب": b_delivery_done,
        "مقارن_أسعار_منتج": b_prices,
        "قيمة_مقارنة_أسعار": b_prices_value,
        "افضل_سعر_منتج": b_prices_best,
        "مجموع_عرض_منتج": b_prices_total,
        "وفر_مقارنة_أسعار": b_prices_saving,
        "حدث_مقارنة_أسعار": b_prices_update,
        "محفظة_كوبونات_خصم": b_coupons,
        "قيمة_كوبونات_خصم": value_items(
            "محفظة_كوبونات_خصم", "قيمة_كوبونات_خصم"),
        "افضل_كوبون_خصم": b_coupon_best,
        "خصم_افضل_كوبون": b_coupon_discount,
        "استخدم_كوبون_خصم": b_coupon_use,
        "حدث_كوبونات_خصم": update_items(
            "محفظة_كوبونات_خصم", validate_coupons,
            "حدث_كوبونات_خصم"),
        "لوحة_فعاليات_حي": b_events,
        "قيمة_فعاليات_حي": value_items("لوحة_فعاليات_حي",
                                        "قيمة_فعاليات_حي"),
        "احجز_فعالية_حي": event_change("احجز_فعالية_حي", 1),
        "الغ_حجز_فعالية": event_change("الغ_حجز_فعالية", -1),
        "مقاعد_باقية_فعالية": b_event_left,
        "فعاليات_متاحة_حي": b_events_available,
        "لوحة_متطوعين_مبادرة": b_volunteers,
        "قيمة_متطوعين_مبادرة": value_items(
            "لوحة_متطوعين_مبادرة", "قيمة_متطوعين_مبادرة"),
        "انضم_تطوع_مبادرة": volunteer_change(
            "انضم_تطوع_مبادرة", 1),
        "سيب_تطوع_مبادرة": volunteer_change(
            "سيب_تطوع_مبادرة", -1),
        "نسبة_تقدم_تطوع": b_volunteer_percent,
        "مبادرات_اكتملت": b_volunteer_done,
        "استطلاع_مجتمع_محلي": b_poll,
        "قيمة_استطلاع_مجتمع": b_poll_value,
        "صوت_استطلاع_مجتمع": b_poll_vote,
        "مجموع_اصوات_استطلاع": b_poll_total,
        "فائز_استطلاع_مجتمع": b_poll_winner,
        "نسبة_خيار_استطلاع": b_poll_percent,
        "صفر_استطلاع_مجتمع": b_poll_reset,
        "دليل_خدمات_حي": b_services,
        "قيمة_خدمات_حي": value_items("دليل_خدمات_حي",
                                      "قيمة_خدمات_حي"),
        "خدمات_حسب_فئة": b_services_category,
        "افضل_خدمة_حي": b_service_best,
        "اقرب_خدمة_حي": b_service_nearest,
        "حدث_خدمات_حي": update_items(
            "دليل_خدمات_حي", validate_services, "حدث_خدمات_حي"),
        "لوحة_ورديات_عمل": b_shifts,
        "قيمة_ورديات_عمل": value_items("لوحة_ورديات_عمل",
                                        "قيمة_ورديات_عمل"),
        "بدل_وردية_عمل": b_shift_toggle,
        "مجموع_ساعات_ورديات": b_shifts_total,
        "ساعات_منجزة_ورديات": b_shifts_done,
        "نسبة_تقدم_ورديات": b_shifts_percent,
        "متتبع_اجتماعات_فريق": b_meetings,
        "قيمة_اجتماعات_فريق": value_items(
            "متتبع_اجتماعات_فريق", "قيمة_اجتماعات_فريق"),
        "ضف_اجتماع_فريق": b_meeting_add,
        "مجموع_دقائق_اجتماعات": b_meetings_total,
        "ساعات_اشخاص_اجتماعات": b_meetings_person_hours,
        "اطول_اجتماع_فريق": b_meeting_longest,
        "معالم_مشروع_صغير": b_milestones,
        "قيمة_معالم_مشروع": value_items("معالم_مشروع_صغير",
                                         "قيمة_معالم_مشروع"),
        "عين_تقدم_معلم": b_milestone_set,
        "تقدم_مشروع_موزون": b_project_percent,
        "معلم_مشروع_حالي": b_milestone_current,
        "حدث_معالم_مشروع": update_items(
            "معالم_مشروع_صغير", validate_milestones,
            "حدث_معالم_مشروع"),
        "بطاقة_حضور_يومي": b_attendance,
        "قيمة_حضور_يومي": b_attendance_value,
        "عين_دخول_حضور": attendance_set("checkin",
                                         "عين_دخول_حضور"),
        "عين_خروج_حضور": attendance_set("checkout",
                                         "عين_خروج_حضور"),
        "دقائق_عمل_حضور": b_attendance_minutes,
        "حالة_حضور_يومي": b_attendance_status,
        "مقياس_كمية_وصفة": pure(scale_quantity, 3, 3,
                                  "مقياس_كمية_وصفة"),
        "قيمة_خصم_مبلغ": pure(discount_amount, 2, 2,
                               "قيمة_خصم_مبلغ"),
        "مبلغ_بعد_خصم": pure(total_after_discount, 2, 2,
                              "مبلغ_بعد_خصم"),
        "نسبة_تصويت_خيار": pure(vote_percent, 2, 2,
                                 "نسبة_تصويت_خيار"),
        "دقائق_بين_وقتين": pure(minutes_between_times, 2, 3,
                                 "دقائق_بين_وقتين"),
        "حالة_مخزون_كمية": pure(stock_status, 2, 2,
                                 "حالة_مخزون_كمية"),
        "مجموع_عرض_شراء": pure(offer_total, 2, 2,
                                "مجموع_عرض_شراء"),
        "ساعة_انتهاء_وردية": pure(shift_end_hour, 2, 2,
                                   "ساعة_انتهاء_وردية"),
        "مكونات_بيت_تسوق_مجتمع_عمل": pure(
            lambda: list(WAVE_J_COMPONENTS), 0, 0,
            "مكونات_بيت_تسوق_مجتمع_عمل"),
    }
    english = {}
    for ar, en, _java in _CONTAINER_SPECS:
        english[en] = table[ar]
    for ar, en, _java, _lo, _hi in _SPECS:
        english[en] = table[ar]
    table.update(english)
    return table
