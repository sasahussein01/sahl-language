"""موجة 1.2 — أندرويد وتصميم (wave12): مشاركة واختصارات وتقييم/تحديث
داخلي وسجل حافظة وقنوات إشعارات وحالة جهاز ونافذة واهتزاز وتنبيهات
مصفوفة وحوارات/شيتات ومنتقيات ونيات (intents) نظام.

حدود صادقة من الأول (التفاصيل في docs/wave12-android.md):

- **تقييم/تحديث داخلي**: جسر انعكاسي لمكتبات Play Core لو اتربطت
  كتبعيات Maven (``com.google.android.play:review`` و``:app-update``).
  من غيرها الحالة صريحة ``needs_play_core`` ومفيش نجاح متفبرك؛
  البديل الحقيقي دايماً ``قيم_التطبيق`` اللي بيفتح صفحة المتجر.
  التقييم الداخلي نفسه قرار Google: ممكن مايظهرش خالص حتى لو نجح
  الطلب، والتحديث الداخلي محتاج نسخة منشورة على Play أحدث من المثبتة.
- **سجل الحافظة**: سجل التطبيق نفسه بس — اللي بيتنسخ بـ
  ``انسخ_بسجل`` أو بيتغير والتطبيق في المقدمة (أندرويد 10+ بيمنع
  قراءة الحافظة من الخلفية). مش سجل حافظة النظام كله، ومفيش طريقة
  شرعية لده على أندرويد حديث.
- **قص الصورة**: نية قص النظام (``com.android.camera.action.CROP``)
  مش مضمونة على كل جهاز؛ لو مفيش تطبيق بيستقبلها بترجع حالة صريحة
  والصورة الأصلية زي ما هي. ``معلومات_قص_صورة`` حساب هندسي حقيقي
  (مستطيل قص مركزي بالنسبة المطلوبة) بيشتغل في كل مكان.
- **مشاركة ملف**: مزود محتوى خاص بالتطبيق (ContentProvider مولّد،
  من غير AndroidX/FileProvider) بيخدم ملفات مجلدات التطبيق بس
  وبمنحة قراءة مؤقتة؛ مسارات بره مجلدات التطبيق مرفوضة.
- **اختصارات**: ديناميكية حقيقية بـShortcutManager (أندرويد 7.1+).
  الثابتة محتاجة ``res/xml`` — ``wave12_shortcuts_xml`` بيولّدها
  والمانيفست بيعلنها بس لو اتعرفت في ``sahl.json``.
- **سطوع**: سطوع نافذة التطبيق بس (من غير صلاحية WRITE_SETTINGS)؛
  سطوع النظام العام بيتقرا ومابيتكتبش.
"""
import os
import re
import shutil
import time
from xml.sax.saxutils import escape as _xml_escape

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

# =====================================================================
# تحقق/تطبيع مشترك (المفسر والمترجم وJava بنفس القواعد)
# =====================================================================

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_PHONE_RE = re.compile(r"^[+0-9][0-9\s\-()]{2,24}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MIME_RE = re.compile(r"^[\w.+-]+/[\w.+-]+$")

IMPORTANCE = {"منخفضة": 2, "low": 2, "افتراضية": 3, "default": 3,
              "عالية": 4, "high": 4, "قصوى": 5, "max": 5,
              "صامتة": 1, "min": 1, "none": 0, "معدومة": 0}
ORIENTATIONS = {
    "عمودي": "portrait", "portrait": "portrait",
    "أفقي": "landscape", "landscape": "landscape",
    "عمودي_معكوس": "reverse_portrait",
    "reverse_portrait": "reverse_portrait",
    "أفقي_معكوس": "reverse_landscape",
    "reverse_landscape": "reverse_landscape",
    "حساس": "sensor", "sensor": "sensor",
    "كامل": "full_sensor", "full_sensor": "full_sensor",
    "حر": "unspecified", "unspecified": "unspecified",
    "مقفل": "locked", "locked": "locked",
}
HAPTIC_PRESETS = {
    "نقرة": [0, 30], "click": [0, 30],
    "نقرتين": [0, 30, 80, 30], "double_click": [0, 30, 80, 30],
    "نجاح": [0, 40, 90, 60], "success": [0, 40, 90, 60],
    "تنبيه": [0, 120, 100, 120], "warning": [0, 120, 100, 120],
    "خطأ": [0, 200, 80, 200, 80, 200], "error": [0, 200, 80, 200, 80, 200],
    "طويل": [0, 400], "long": [0, 400],
}
MAX_CLIPBOARD_HISTORY = 20
MAX_SHORTCUTS = 5  # حد أندرويد العملي للاختصارات الظاهرة


def _opt(options, *keys, default=None):
    if isinstance(options, dict):
        for key in keys:
            if key in options and options[key] is not None:
                return options[key]
    return default


def _text(value, what, line=None, max_len=4000, allow_empty=False):
    text = "" if value is None else str(value)
    if not allow_empty and not text.strip():
        raise SahlError(f"{what} لازم نص مش فاضي", line)
    if len(text) > max_len:
        raise SahlError(f"{what} أطول من {max_len} حرف", line)
    return text


def normalize_share_text(text, options=None, line=None):
    options = options if isinstance(options, dict) else {}
    return {"text": _text(text, "نص المشاركة", line, 20000),
            "subject": str(_opt(options, "موضوع", "subject",
                                 default="") or ""),
            "chooser_title": str(_opt(
                options, "عنوان_الاختيار", "chooser_title",
                "عنوان", "title", default="شارك عبر") or "شارك عبر"),
            "mime": "text/plain"}


def normalize_share_file(path, options=None, line=None):
    options = options if isinstance(options, dict) else {}
    path = _text(path, "مسار ملف المشاركة", line, 1000)
    if "://" in path and not path.startswith("content://"):
        raise SahlError(
            "مشاركة ملف: المسار يا ملف جوه مجلدات التطبيق يا رابط "
            "content:// — روابط http مابتتشاركش كملف", line)
    if ".." in path.split("/"):
        raise SahlError("مشاركة ملف: مسار فيه «..» مرفوض", line)
    mime = str(_opt(options, "نوع", "mime", "type", default="") or "")
    if mime and not _MIME_RE.match(mime):
        raise SahlError(f"نوع MIME مش سليم: {mime!r}", line)
    return {"path": path, "mime": mime,
            "text": str(_opt(options, "نص", "text", default="") or ""),
            "subject": str(_opt(options, "موضوع", "subject",
                                 default="") or ""),
            "chooser_title": str(_opt(
                options, "عنوان_الاختيار", "chooser_title",
                "عنوان", "title", default="شارك عبر") or "شارك عبر")}


def normalize_shortcuts(items, line=None):
    if isinstance(items, dict):
        items = items.get("اختصارات", items.get("shortcuts", []))
    if not isinstance(items, list) or not items:
        raise SahlError(
            "الاختصارات لازم قائمة مش فاضية: [{\"معرف\": \"new\", "
            "\"عنوان\": \"جديد\", \"صفحة\": \"الرئيسية\"}]", line)
    if len(items) > MAX_SHORTCUTS:
        raise SahlError(
            f"أندرويد بيظهر {MAX_SHORTCUTS} اختصارات بالكتير، "
            f"جاله {len(items)}", line)
    out, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise SahlError("كل اختصار لازم قاموس", line)
        sid = str(_opt(item, "معرف", "id", default="") or "")
        if not _ID_RE.match(sid):
            raise SahlError(
                f"معرف اختصار مش سليم «{sid}» — حروف إنجليزية وأرقام "
                "و._- بس", line)
        if sid in seen:
            raise SahlError(f"معرف الاختصار مكرر: {sid}", line)
        seen.add(sid)
        title = _text(_opt(item, "عنوان", "title", "short_label"),
                      f"عنوان اختصار «{sid}»", line, 25)
        out.append({
            "id": sid, "title": title,
            "long_title": str(_opt(item, "عنوان_طويل", "long_title",
                                   "long_label", default=title) or title)[:50],
            "page": str(_opt(item, "صفحة", "page", "screen",
                             default="") or ""),
            "data": str(_opt(item, "بيانات", "data", default="") or ""),
            "icon": str(_opt(item, "ايقونة", "أيقونة", "icon",
                             default="") or ""),
            "rank": int(_opt(item, "ترتيب", "rank", default=len(out)) or 0),
        })
    return sorted(out, key=lambda s: s["rank"])


def normalize_channel(channel_id, name=None, options=None, line=None):
    if isinstance(channel_id, dict):
        spec, options = channel_id, name
        channel_id = _opt(spec, "معرف", "id")
        name = _opt(spec, "اسم", "name", "عنوان", "title")
        merged = dict(spec)
        if isinstance(options, dict):
            merged.update(options)
        options = merged
    cid = str(channel_id or "")
    if not _ID_RE.match(cid):
        raise SahlError(
            f"معرف قناة الإشعارات مش سليم «{cid}» — حروف إنجليزية "
            "وأرقام و._- بس (المعرف مايتغيرش بعد الإنشاء)", line)
    options = options if isinstance(options, dict) else {}
    raw_imp = _opt(options, "أهمية", "اهميه", "importance",
                   default="افتراضية")
    if isinstance(raw_imp, (int, float)) and not isinstance(raw_imp, bool):
        importance = int(raw_imp)
        if not 0 <= importance <= 5:
            raise SahlError("أهمية قناة الإشعارات من 0 لـ 5", line)
    elif str(raw_imp) in IMPORTANCE:
        importance = IMPORTANCE[str(raw_imp)]
    else:
        raise SahlError(
            f"أهمية قناة مش معروفة «{raw_imp}» — صامتة، منخفضة، "
            "افتراضية، عالية، قصوى", line)
    return {"id": cid,
            "name": _text(name or cid, "اسم قناة الإشعارات", line, 60),
            "description": str(_opt(options, "وصف", "description",
                                    default="") or "")[:200],
            "importance": importance,
            "vibration": bool(_opt(options, "اهتزاز", "vibration",
                                   default=True)),
            "sound": bool(_opt(options, "صوت", "sound", default=True)),
            "badge": bool(_opt(options, "شارة", "badge", default=True))}


def normalize_haptic(pattern, line=None):
    if isinstance(pattern, str):
        if pattern not in HAPTIC_PRESETS:
            raise SahlError(
                f"نمط اهتزاز مش معروف «{pattern}» — نقرة، نقرتين، "
                "نجاح، تنبيه، خطأ، طويل، أو قائمة أزمنة بالملي ثانية",
                line)
        return {"name": pattern, "timings": list(HAPTIC_PRESETS[pattern])}
    if isinstance(pattern, (int, float)) and not isinstance(pattern, bool):
        pattern = [0, pattern]
    if not isinstance(pattern, list) or not pattern or len(pattern) > 32:
        raise SahlError(
            "نمط الاهتزاز قائمة أزمنة (انتظار، اهتزاز، انتظار، ...) "
            "لحد 32 قيمة", line)
    timings = []
    for value in pattern:
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not 0 <= value <= 5000:
            raise SahlError(
                f"زمن اهتزاز من 0 لـ 5000 ملي ثانية، جاله {value!r}",
                line)
        timings.append(int(value))
    if sum(timings) > 10000:
        raise SahlError("نمط الاهتزاز كله أطول من 10 ثواني", line)
    return {"name": "", "timings": timings}


def normalize_brightness(value, line=None):
    if isinstance(value, str) and value in ("نظام", "system", "تلقائي",
                                            "auto"):
        return -1.0  # WindowManager: -1 = سطوع النظام
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SahlError(
            "سطوع النافذة رقم من 0 لـ 1 (أو 0–100 كنسبة) أو «نظام»",
            line)
    number = float(value)
    if 1 < number <= 100:
        number /= 100.0
    if not 0.01 <= number <= 1.0:
        raise SahlError(
            f"سطوع النافذة من 0.01 لـ 1 أو نسبة 1–100، جاله {value}",
            line)
    return round(number, 3)


def normalize_orientation(value, line=None):
    key = str(value or "")
    if key not in ORIENTATIONS:
        raise SahlError(
            f"اتجاه مش معروف «{key}» — عمودي، أفقي، عمودي_معكوس، "
            "أفقي_معكوس، حساس، كامل، حر، مقفل", line)
    return ORIENTATIONS[key]


def crop_info(width, height, aspect_w=1, aspect_h=1, max_side=None,
              line=None):
    """مستطيل قص مركزي حقيقي بالنسبة المطلوبة + مقاس إخراج اختياري."""
    for label, value in (("عرض الصورة", width), ("طول الصورة", height),
                         ("نسبة العرض", aspect_w),
                         ("نسبة الطول", aspect_h)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or value <= 0:
            raise SahlError(f"{label} لازم رقم موجب، جاله {value!r}",
                            line)
    width, height = int(width), int(height)
    target = float(aspect_w) / float(aspect_h)
    if width / height > target:
        crop_h, crop_w = height, int(height * target)
    else:
        crop_w, crop_h = width, int(width / target)
    crop_w, crop_h = max(1, crop_w), max(1, crop_h)
    x, y = (width - crop_w) // 2, (height - crop_h) // 2
    out_w, out_h = crop_w, crop_h
    if max_side:
        if isinstance(max_side, bool) \
                or not isinstance(max_side, (int, float)) \
                or max_side <= 0:
            raise SahlError("أقصى ضلع للإخراج لازم رقم موجب", line)
        scale = min(1.0, float(max_side) / max(crop_w, crop_h))
        out_w = max(1, int(crop_w * scale))
        out_h = max(1, int(crop_h * scale))
    return {"عرض": width, "width": width, "طول": height,
            "height": height, "س": x, "x": x, "ص": y, "y": y,
            "عرض_القص": crop_w, "crop_width": crop_w,
            "طول_القص": crop_h, "crop_height": crop_h,
            "عرض_الإخراج": out_w, "output_width": out_w,
            "طول_الإخراج": out_h, "output_height": out_h,
            "نسبة": f"{aspect_w}:{aspect_h}"}


def normalize_calendar_event(spec, line=None):
    if not isinstance(spec, dict):
        raise SahlError(
            "حدث التقويم لازم قاموس {عنوان، بداية، نهاية؟، وصف؟، "
            "مكان؟، يوم_كامل؟} — البداية/النهاية بالملي ثانية من "
            "1970 (الان())", line)
    title = _text(_opt(spec, "عنوان", "title"), "عنوان حدث التقويم",
                  line, 200)
    begin = _opt(spec, "بداية", "begin", "start")
    if isinstance(begin, bool) or not isinstance(begin, (int, float)) \
            or begin <= 0:
        raise SahlError("بداية حدث التقويم لازم وقت بالملي ثانية موجب",
                        line)
    end = _opt(spec, "نهاية", "end", default=begin + 3600_000)
    if isinstance(end, bool) or not isinstance(end, (int, float)) \
            or end < begin:
        raise SahlError("نهاية حدث التقويم لازم بعد البداية", line)
    return {"title": title, "begin": int(begin), "end": int(end),
            "description": str(_opt(spec, "وصف", "description",
                                    default="") or ""),
            "location": str(_opt(spec, "مكان", "location",
                                 default="") or ""),
            "all_day": bool(_opt(spec, "يوم_كامل", "all_day",
                                 default=False)),
            "guests": [str(g) for g in
                       (_opt(spec, "مدعوون", "guests", default=[]) or [])]}


def normalize_phone(value, line=None):
    phone = _text(value, "رقم الهاتف", line, 30)
    if not _PHONE_RE.match(phone):
        raise SahlError(f"رقم هاتف مش سليم: {phone!r}", line)
    return phone.replace(" ", "")


def normalize_email(to, subject="", body="", line=None):
    if isinstance(to, dict):
        spec = to
        to = _opt(spec, "إلى", "الى", "to")
        subject = _opt(spec, "موضوع", "subject", default="")
        body = _opt(spec, "نص", "body", default="")
    recipients = to if isinstance(to, list) else [to]
    cleaned = []
    for item in recipients:
        addr = _text(item, "عنوان البريد", line, 200)
        if not _EMAIL_RE.match(addr):
            raise SahlError(f"عنوان بريد مش سليم: {addr!r}", line)
        cleaned.append(addr)
    return {"to": cleaned, "subject": str(subject or ""),
            "body": str(body or "")}


def normalize_options_list(options, line=None):
    if not isinstance(options, list) or not options or len(options) > 50:
        raise SahlError("الخيارات لازم قائمة نصوص من 1 لـ 50", line)
    return [_text(o, "خيار", line, 200) for o in options]


def _unavailable(action, note):
    return {"ناجح": False, "ok": False, "action": action,
            "سبب": "غير_متاح_في_المفسر", "reason": "interpreter_only",
            "بيئة": "مفسر", "environment": "interpreter",
            "ملحوظة": note, "note": note}


# =====================================================================
# مجموعات/صلاحيات/مسح/مانيفست
# =====================================================================
# المكونات والصلاحيات بتتعلن بس لو مستخدمة: مزود مشاركة أو إعلان
# اختصارات ثابتة أو صلاحية اهتزاز/منبه في كل تطبيق عبء على الفاضي.

WAVE12_BUILTINS = {
    "شارك_نص": "share", "share_text": "share",
    "شارك_ملف_من_التطبيق": "share_file", "share_app_file": "share_file",
    "شارك_ملفات": "share_file", "share_files": "share_file",
    "عرف_اختصارات": "shortcuts", "define_shortcuts": "shortcuts",
    "اختصارات_التطبيق": "shortcuts", "app_shortcuts": "shortcuts",
    "امسح_اختصارات": "shortcuts", "clear_shortcuts": "shortcuts",
    "عند_اختصار": "shortcuts", "on_shortcut": "shortcuts",
    "اطلب_تقييم_داخلي": "review", "request_in_app_review": "review",
    "حالة_تحديث_داخلي": "update", "in_app_update_status": "update",
    "ابدأ_تحديث_داخلي": "update", "start_in_app_update": "update",
    "قيم_التطبيق": "review", "rate_app": "review",
    "انسخ_بسجل": "clipboard", "copy_with_history": "clipboard",
    "سجل_الحافظة": "clipboard", "clipboard_history": "clipboard",
    "امسح_سجل_الحافظة": "clipboard",
    "clear_clipboard_history": "clipboard",
    "عند_تغير_الحافظة": "clipboard", "on_clipboard_change": "clipboard",
    "انشئ_قناة_اشعار": "channels",
    "create_notification_channel": "channels",
    "قنوات_الاشعارات": "channels", "notification_channels": "channels",
    "امسح_قناة_اشعار": "channels",
    "delete_notification_channel": "channels",
    "اشعارات_مفعلة": "channels", "notifications_enabled": "channels",
    "اعدادات_الاشعارات": "channels",
    "open_notification_settings": "channels",
    "منبه_دقيق_مسموح": "alarm", "exact_alarm_allowed": "alarm",
    "اطلب_منبه_دقيق": "alarm", "request_exact_alarm": "alarm",
    "حالة_تحسين_البطارية": "battery",
    "battery_optimization_status": "battery",
    "اطلب_استثناء_بطارية": "battery",
    "request_battery_exemption": "battery",
    "نوع_الشبكة": "device", "network_info": "device",
    "احصاء_التخزين": "device", "storage_stats": "device",
    "حالة_الحرارة": "device", "thermal_status": "device",
    "حالة_الذاكرة": "device", "memory_status": "device",
    "حالة_الجهاز": "device", "device_status": "device",
    "سطوع_النافذة": "window", "window_brightness": "window",
    "عين_سطوع_النافذة": "window", "set_window_brightness": "window",
    "ابق_الشاشة_مضاءة": "window", "keep_screen_on": "window",
    "ملء_الشاشة": "window", "set_fullscreen": "window",
    "قفل_الاتجاه": "window", "lock_orientation": "window",
    "اهتزاز_بنمط": "haptics", "haptic_pattern": "haptics",
    "اوقف_الاهتزاز": "haptics", "cancel_haptics": "haptics",
    "تنبيه_بالدور": "feedback", "queued_toast": "feedback",
    "رسالة_سفلية": "feedback", "show_snackbar": "feedback",
    "امسح_رسائل_سفلية": "feedback", "clear_snackbars": "feedback",
    "حوار_خيارات": "dialogs", "options_dialog": "dialogs",
    "شيت_خيارات": "dialogs", "options_sheet": "dialogs",
    "تأكيد_بأزرار": "dialogs", "confirm_dialog": "dialogs",
    "اختر_صورة_للقص": "pickers", "pick_image_crop": "pickers",
    "معلومات_قص_صورة": "pickers", "crop_info": "pickers",
    "اختر_جهة_اتصال": "pickers", "pick_contact": "pickers",
    "ضيف_حدث_تقويم": "intents", "add_calendar_event": "intents",
    "افتح_المتصل": "intents", "open_dialer": "intents",
    "ابعت_رسالة_نصية": "intents", "compose_sms": "intents",
    "ابعت_بريد": "intents", "compose_email": "intents",
    "اعدادات_التطبيق": "intents", "open_app_settings": "intents",
}

# صلاحيات لكل دالة بعينها (مش للمجموعة كلها): فحص المنبه الدقيق
# مايحتاجش صلاحية، وطلب الاستثناء هو اللي بيحتاجها.
WAVE12_BUILTIN_PERMISSIONS = {
    "اهتزاز_بنمط": ["android.permission.VIBRATE"],
    "haptic_pattern": ["android.permission.VIBRATE"],
    "اوقف_الاهتزاز": ["android.permission.VIBRATE"],
    "cancel_haptics": ["android.permission.VIBRATE"],
    "انشئ_قناة_اشعار": ["android.permission.POST_NOTIFICATIONS"],
    "create_notification_channel":
        ["android.permission.POST_NOTIFICATIONS"],
    "نوع_الشبكة": ["android.permission.ACCESS_NETWORK_STATE"],
    "network_info": ["android.permission.ACCESS_NETWORK_STATE"],
    "اطلب_منبه_دقيق": ["android.permission.SCHEDULE_EXACT_ALARM"],
    "request_exact_alarm": ["android.permission.SCHEDULE_EXACT_ALARM"],
    "اطلب_استثناء_بطارية":
        ["android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS"],
    "request_battery_exemption":
        ["android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS"],
}

WAVE12_ANDROID_ARITY = {
    "شارك_نص": (1, 2, "SahlWave12Android.shareText"),
    "share_text": (1, 2, "SahlWave12Android.shareText"),
    "شارك_ملف_من_التطبيق": (1, 2, "SahlWave12Android.shareAppFile"),
    "share_app_file": (1, 2, "SahlWave12Android.shareAppFile"),
    "شارك_ملفات": (1, 2, "SahlWave12Android.shareFiles"),
    "share_files": (1, 2, "SahlWave12Android.shareFiles"),
    "عرف_اختصارات": (1, 1, "SahlWave12Android.defineShortcuts"),
    "define_shortcuts": (1, 1, "SahlWave12Android.defineShortcuts"),
    "اختصارات_التطبيق": (0, 0, "SahlWave12Android.appShortcuts"),
    "app_shortcuts": (0, 0, "SahlWave12Android.appShortcuts"),
    "امسح_اختصارات": (0, 0, "SahlWave12Android.clearShortcuts"),
    "clear_shortcuts": (0, 0, "SahlWave12Android.clearShortcuts"),
    "عند_اختصار": (1, 1, "SahlWave12Android.onShortcut"),
    "on_shortcut": (1, 1, "SahlWave12Android.onShortcut"),
    "اطلب_تقييم_داخلي": (0, 1, "SahlWave12Android.requestReview"),
    "request_in_app_review": (0, 1, "SahlWave12Android.requestReview"),
    "حالة_تحديث_داخلي": (0, 1, "SahlWave12Android.updateStatus"),
    "in_app_update_status": (0, 1, "SahlWave12Android.updateStatus"),
    "ابدأ_تحديث_داخلي": (0, 2, "SahlWave12Android.startUpdate"),
    "start_in_app_update": (0, 2, "SahlWave12Android.startUpdate"),
    "قيم_التطبيق": (0, 1, "SahlWave12Android.rateApp"),
    "rate_app": (0, 1, "SahlWave12Android.rateApp"),
    "انسخ_بسجل": (1, 2, "SahlWave12Android.copyWithHistory"),
    "copy_with_history": (1, 2, "SahlWave12Android.copyWithHistory"),
    "سجل_الحافظة": (0, 1, "SahlWave12Android.clipboardHistory"),
    "clipboard_history": (0, 1, "SahlWave12Android.clipboardHistory"),
    "امسح_سجل_الحافظة": (0, 0, "SahlWave12Android.clearClipboardHistory"),
    "clear_clipboard_history":
        (0, 0, "SahlWave12Android.clearClipboardHistory"),
    "عند_تغير_الحافظة": (1, 1, "SahlWave12Android.onClipboardChange"),
    "on_clipboard_change": (1, 1, "SahlWave12Android.onClipboardChange"),
    "انشئ_قناة_اشعار": (1, 3, "SahlWave12Android.createChannel"),
    "create_notification_channel": (1, 3, "SahlWave12Android.createChannel"),
    "قنوات_الاشعارات": (0, 0, "SahlWave12Android.listChannels"),
    "notification_channels": (0, 0, "SahlWave12Android.listChannels"),
    "امسح_قناة_اشعار": (1, 1, "SahlWave12Android.deleteChannel"),
    "delete_notification_channel": (1, 1, "SahlWave12Android.deleteChannel"),
    "اشعارات_مفعلة": (0, 0, "SahlWave12Android.notificationsEnabled"),
    "notifications_enabled": (0, 0, "SahlWave12Android.notificationsEnabled"),
    "اعدادات_الاشعارات": (0, 1, "SahlWave12Android.openNotificationSettings"),
    "open_notification_settings":
        (0, 1, "SahlWave12Android.openNotificationSettings"),
    "منبه_دقيق_مسموح": (0, 0, "SahlWave12Android.exactAlarmAllowed"),
    "exact_alarm_allowed": (0, 0, "SahlWave12Android.exactAlarmAllowed"),
    "اطلب_منبه_دقيق": (0, 0, "SahlWave12Android.requestExactAlarm"),
    "request_exact_alarm": (0, 0, "SahlWave12Android.requestExactAlarm"),
    "حالة_تحسين_البطارية": (0, 0, "SahlWave12Android.batteryOptimization"),
    "battery_optimization_status":
        (0, 0, "SahlWave12Android.batteryOptimization"),
    "اطلب_استثناء_بطارية": (0, 0, "SahlWave12Android.requestBatteryExemption"),
    "request_battery_exemption":
        (0, 0, "SahlWave12Android.requestBatteryExemption"),
    "نوع_الشبكة": (0, 0, "SahlWave12Android.networkInfo"),
    "network_info": (0, 0, "SahlWave12Android.networkInfo"),
    "احصاء_التخزين": (0, 0, "SahlWave12Android.storageStats"),
    "storage_stats": (0, 0, "SahlWave12Android.storageStats"),
    "حالة_الحرارة": (0, 0, "SahlWave12Android.thermalStatus"),
    "thermal_status": (0, 0, "SahlWave12Android.thermalStatus"),
    "حالة_الذاكرة": (0, 0, "SahlWave12Android.memoryStatus"),
    "memory_status": (0, 0, "SahlWave12Android.memoryStatus"),
    "حالة_الجهاز": (0, 0, "SahlWave12Android.deviceInfo"),
    "device_status": (0, 0, "SahlWave12Android.deviceInfo"),
    "سطوع_النافذة": (0, 0, "SahlWave12Android.windowBrightness"),
    "window_brightness": (0, 0, "SahlWave12Android.windowBrightness"),
    "عين_سطوع_النافذة": (1, 1, "SahlWave12Android.setWindowBrightness"),
    "set_window_brightness": (1, 1, "SahlWave12Android.setWindowBrightness"),
    "ابق_الشاشة_مضاءة": (1, 1, "SahlWave12Android.keepScreenOn"),
    "keep_screen_on": (1, 1, "SahlWave12Android.keepScreenOn"),
    "ملء_الشاشة": (1, 1, "SahlWave12Android.setFullscreen"),
    "set_fullscreen": (1, 1, "SahlWave12Android.setFullscreen"),
    "قفل_الاتجاه": (1, 1, "SahlWave12Android.lockOrientation"),
    "lock_orientation": (1, 1, "SahlWave12Android.lockOrientation"),
    "اهتزاز_بنمط": (1, 2, "SahlWave12Android.hapticPattern"),
    "haptic_pattern": (1, 2, "SahlWave12Android.hapticPattern"),
    "اوقف_الاهتزاز": (0, 0, "SahlWave12Android.cancelHaptics"),
    "cancel_haptics": (0, 0, "SahlWave12Android.cancelHaptics"),
    "تنبيه_بالدور": (1, 2, "SahlWave12Android.queuedToast"),
    "queued_toast": (1, 2, "SahlWave12Android.queuedToast"),
    "رسالة_سفلية": (1, 3, "SahlWave12Android.showSnackbar"),
    "show_snackbar": (1, 3, "SahlWave12Android.showSnackbar"),
    "امسح_رسائل_سفلية": (0, 0, "SahlWave12Android.clearSnackbars"),
    "clear_snackbars": (0, 0, "SahlWave12Android.clearSnackbars"),
    "حوار_خيارات": (2, 3, "SahlWave12Android.optionsDialog"),
    "options_dialog": (2, 3, "SahlWave12Android.optionsDialog"),
    "شيت_خيارات": (2, 3, "SahlWave12Android.optionsSheet"),
    "options_sheet": (2, 3, "SahlWave12Android.optionsSheet"),
    "تأكيد_بأزرار": (1, 3, "SahlWave12Android.confirmDialog"),
    "confirm_dialog": (1, 3, "SahlWave12Android.confirmDialog"),
    "اختر_صورة_للقص": (1, 2, "SahlWave12Android.pickImageCrop"),
    "pick_image_crop": (1, 2, "SahlWave12Android.pickImageCrop"),
    "معلومات_قص_صورة": (2, 5, "SahlWave12Android.cropInfo"),
    "crop_info": (2, 5, "SahlWave12Android.cropInfo"),
    "اختر_جهة_اتصال": (1, 2, "SahlWave12Android.pickContact"),
    "pick_contact": (1, 2, "SahlWave12Android.pickContact"),
    "ضيف_حدث_تقويم": (1, 1, "SahlWave12Android.addCalendarEvent"),
    "add_calendar_event": (1, 1, "SahlWave12Android.addCalendarEvent"),
    "افتح_المتصل": (1, 1, "SahlWave12Android.openDialer"),
    "open_dialer": (1, 1, "SahlWave12Android.openDialer"),
    "ابعت_رسالة_نصية": (1, 2, "SahlWave12Android.composeSms"),
    "compose_sms": (1, 2, "SahlWave12Android.composeSms"),
    "ابعت_بريد": (1, 3, "SahlWave12Android.composeEmail"),
    "compose_email": (1, 3, "SahlWave12Android.composeEmail"),
    "اعدادات_التطبيق": (0, 0, "SahlWave12Android.openAppSettings"),
    "open_app_settings": (0, 0, "SahlWave12Android.openAppSettings"),
}

_SHORTCUT_CONFIG_KEYS = ("اختصارات", "shortcuts", "اختصارات_ثابتة",
                         "static_shortcuts")
_CHANNEL_CONFIG_KEYS = ("قنوات_اشعارات", "notification_channels")


def _first_key(raw, keys):
    for key in keys:
        if isinstance(raw, dict) and key in raw:
            return raw[key]
    return None


def scan_wave12(stmts):
    used, groups = set(), set()
    for stmt in walk_stmts(stmts or []):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] == "call" and node[1][0] == "var" \
                        and node[1][1] in WAVE12_BUILTINS:
                    used.add(node[1][1])
                    groups.add(WAVE12_BUILTINS[node[1][1]])
    return {"used": used, "groups": groups}


def collect_wave12(raw_config, stmts):
    """إعداد sahl.json + مسح الكود: مجموعات وصلاحيات ومكونات مشروطة.
    إعداد غلط (اختصارات/قنوات) بيفشل البناء برسالة عربية بدري."""
    raw = raw_config or {}
    scan = scan_wave12(stmts)
    groups = set(scan["groups"])
    shortcuts, static_shortcuts = [], False
    raw_shortcuts = _first_key(raw, _SHORTCUT_CONFIG_KEYS)
    if raw_shortcuts:
        shortcuts = normalize_shortcuts(raw_shortcuts)
        groups.add("shortcuts")
        static_shortcuts = any(
            key in raw for key in ("اختصارات_ثابتة", "static_shortcuts"))
    channels = []
    raw_channels = _first_key(raw, _CHANNEL_CONFIG_KEYS)
    if raw_channels:
        if not isinstance(raw_channels, list):
            raise SahlError("قنوات_اشعارات في sahl.json لازم قائمة")
        channels = [normalize_channel(c) for c in raw_channels]
        groups.add("channels")
    permissions = []
    for name in sorted(scan["used"]):
        for perm in WAVE12_BUILTIN_PERMISSIONS.get(name, []):
            if perm not in permissions:
                permissions.append(perm)
    if channels and "android.permission.POST_NOTIFICATIONS" \
            not in permissions:
        permissions.append("android.permission.POST_NOTIFICATIONS")
    return {"groups": sorted(groups), "used": sorted(scan["used"]),
            "shortcuts": shortcuts,
            "static_shortcuts": static_shortcuts,
            "channels": channels, "permissions": permissions,
            "needs_share_provider": "share_file" in groups}


def wave12_components_xml(components, package=""):
    """مكونات المانيفست المشروطة: مزود مشاركة الملفات، وmeta-data
    الاختصارات الثابتة (محتاجة res/xml/sahl_shortcuts.xml من
    wave12_shortcuts_xml — الباني لازم يكتبها قبل aapt2)."""
    comp = components or {}
    out = []
    if comp.get("needs_share_provider"):
        authority = _xml_escape(
            f"{package}.sahlshare" if package else "sahlshare",
            {'"': "&quot;"})
        out.append(
            '        <provider android:name='
            '"com.sahl.runtime.SahlWave12Android$ShareProvider"\n'
            f'            android:authorities="{authority}"\n'
            '            android:exported="false"\n'
            '            android:grantUriPermissions="true" />')
    if comp.get("static_shortcuts") and comp.get("shortcuts"):
        out.append(
            '        <meta-data android:name='
            '"android.app.shortcuts"\n'
            '            android:resource="@xml/sahl_shortcuts" />')
    return "\n".join(out)


def _shortcut_res_name(shortcut_id):
    import re as _re
    name = _re.sub(r"[^A-Za-z0-9_]", "_", str(shortcut_id)).strip("_")
    return "sahl_sc_" + (name or "shortcut")


def wave12_shortcuts_strings_xml(shortcuts):
    """res/values/sahl_shortcuts_strings.xml — عناوين الاختصارات
    لازم تكون @string (aapt2 بيرفض النص الحرفي في shortcutShortLabel)."""
    items = normalize_shortcuts(shortcuts)
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<resources>"]
    for item in items:
        res = _shortcut_res_name(item["id"])
        for suffix, key in (("short", "title"), ("long", "long_title")):
            text = _xml_escape(item[key], {'"': "&quot;"})
            lines.append(f'    <string name="{res}_{suffix}">{text}</string>')
    lines.append("</resources>")
    return "\n".join(lines) + "\n"


def wave12_shortcuts_xml(shortcuts, package, activity=".MainActivity"):
    """res/xml/sahl_shortcuts.xml لاختصارات ثابتة معلنة في sahl.json.
    النية بترجع لنشاط التطبيق مع extra باسم الاختصار (عند_اختصار)."""
    items = normalize_shortcuts(shortcuts)
    if not _PACKAGE_RE.match(package or ""):
        raise SahlError(f"اسم حزمة مش سليم للاختصارات: {package!r}")
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<shortcuts xmlns:android='
             '"http://schemas.android.com/apk/res/android">']
    for item in items:
        _res = _shortcut_res_name(item["id"])
        lines.append(
            f'    <shortcut android:shortcutId="{_xml_escape(item["id"])}"'
            f' android:enabled="true"'
            f' android:shortcutShortLabel="@string/{_res}_short"'
            f' android:shortcutLongLabel="@string/{_res}_long">')
        lines.append(
            '        <intent android:action="android.intent.action.VIEW"'
            f' android:targetPackage="{package}"'
            f' android:targetClass="{package}{activity}">'
            f'<extra android:name="sahl_shortcut"'
            f' android:value="{_xml_escape(item["id"])}" />'
            f'<extra android:name="sahl_shortcut_page"'
            f' android:value="{_xml_escape(item["page"], {chr(34): "&quot;"})}" />'
            '</intent>')
        lines.append('        <categories '
                     'android:name="android.shortcut.conversation" />')
        lines.append('    </shortcut>')
    lines.append('</shortcuts>')
    return "\n".join(lines) + "\n"


# =====================================================================
# دوال سهل المدمجة (المفسر) — حالة حقيقية للمعاينة وحدود صريحة
# =====================================================================

def _is_fn_value(value):
    return type(value).__name__ == "SahlFunction" or (
        isinstance(value, tuple) and bool(value)
        and value[0] == "builtin")


def make_wave12_android_builtins(out=None):
    """دوال wave12 للمفسر. اللي يقدر يشتغل هنا بيشتغل فعلاً (تحقق،
    سجل حافظة، قنوات/اختصارات كحالة، حساب قص، تخزين حقيقي) واللي
    محتاج نظام أندرويد بيرجع حالة عربية صريحة — مفيش نجاح متفبرك."""
    state = {"clipboard": [], "clipboard_cb": None, "channels": {},
             "shortcuts": [], "shortcut_cb": None, "brightness": -1.0,
             "keep_on": False, "fullscreen": False,
             "orientation": "unspecified", "toasts": [],
             "snackbars": []}

    def arity(args, lo, hi, name, line):
        if not lo <= len(args) <= hi:
            raise SahlError(
                f"الدالة «{name}» بتاخد من {lo} لـ {hi} قيمة، "
                f"جالها {len(args)}", line)

    def call_marker(fn, value, line):
        return ("__sahl_call__", fn, [value], line)

    def maybe_cb(args, result, line):
        for arg in args:
            if _is_fn_value(arg):
                return call_marker(arg, result, line)
        return result

    def intent_result(action, detail, args, line):
        result = _unavailable(
            action, "نية نظام أندرويد بتتنفذ في الـAPK بس — المفسر "
                    "اتأكد من البيانات بس ومافتحش حاجة")
        result["بيانات"] = detail
        result["data"] = detail
        return maybe_cb(args, result, line)

    # ---- مشاركة ----
    def b_share_text(a, line):
        arity(a, 1, 2, "شارك_نص", line)
        spec = normalize_share_text(a[0], a[1] if len(a) > 1 else None,
                                    line)
        return intent_result("share_text", spec, a[1:], line)

    def b_share_file(a, line):
        arity(a, 1, 2, "شارك_ملف_من_التطبيق", line)
        spec = normalize_share_file(a[0], a[1] if len(a) > 1 else None,
                                    line)
        return intent_result("share_file", spec, a[1:], line)

    def b_share_files(a, line):
        arity(a, 1, 2, "شارك_ملفات", line)
        if not isinstance(a[0], list) or not a[0] or len(a[0]) > 20:
            raise SahlError("شارك_ملفات مستنية قائمة مسارات من 1 لـ 20",
                            line)
        specs = [normalize_share_file(p, a[1] if len(a) > 1 else None,
                                      line) for p in a[0]]
        return intent_result("share_files", specs, a[1:], line)

    # ---- اختصارات ----
    def b_define_shortcuts(a, line):
        arity(a, 1, 1, "عرف_اختصارات", line)
        state["shortcuts"] = normalize_shortcuts(a[0], line)
        return {"ناجح": True, "ok": True,
                "عدد": len(state["shortcuts"]),
                "count": len(state["shortcuts"]),
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": "اتحفظت كحالة معاينة؛ الاختصارات الحقيقية "
                          "بتظهر على أيقونة التطبيق من الـAPK"}

    def b_app_shortcuts(a, line):
        arity(a, 0, 0, "اختصارات_التطبيق", line)
        return [dict(s) for s in state["shortcuts"]]

    def b_clear_shortcuts(a, line):
        arity(a, 0, 0, "امسح_اختصارات", line)
        state["shortcuts"] = []
        return True

    def b_on_shortcut(a, line):
        arity(a, 1, 1, "عند_اختصار", line)
        state["shortcut_cb"] = a[0]
        return True

    # ---- تقييم/تحديث/متجر ----
    def b_request_review(a, line):
        arity(a, 0, 1, "اطلب_تقييم_داخلي", line)
        result = {"ناجح": False, "ok": False,
                  "سبب": "يحتاج_مكتبة_بلاي", "reason": "needs_play_core",
                  "خطأ": "التقييم الداخلي محتاج مكتبة Play Review "
                         "مربوطة كتبعية وتطبيق منشور على Play — "
                         "وGoogle ممكن ماتظهرش النافذة أصلاً. البديل: "
                         "قيم_التطبيق() بيفتح صفحة المتجر",
                  "error": "needs Play Review library and a published "
                           "app; use rate_app() as fallback"}
        return maybe_cb(a, result, line)

    def b_update_status(a, line):
        arity(a, 0, 1, "حالة_تحديث_داخلي", line)
        result = {"متاح": False, "available": False,
                  "سبب": "يحتاج_مكتبة_بلاي", "reason": "needs_play_core",
                  "ملحوظة": "التحديث الداخلي محتاج مكتبة Play App "
                            "Update ونسخة أحدث منشورة على Play"}
        return maybe_cb(a, result, line)

    def b_start_update(a, line):
        arity(a, 0, 2, "ابدأ_تحديث_داخلي", line)
        mode = str(a[0]) if a and isinstance(a[0], str) else "مرن"
        if mode not in ("مرن", "فوري", "flexible", "immediate"):
            raise SahlError(
                "نوع التحديث الداخلي «مرن» أو «فوري»", line)
        result = {"ناجح": False, "ok": False, "نوع": mode,
                  "سبب": "يحتاج_مكتبة_بلاي", "reason": "needs_play_core"}
        return maybe_cb(a, result, line)

    def b_rate_app(a, line):
        arity(a, 0, 1, "قيم_التطبيق", line)
        package = str(a[0]) if a else ""
        if package and not _PACKAGE_RE.match(package):
            raise SahlError(f"اسم حزمة مش سليم: {package!r}", line)
        return intent_result(
            "rate_app",
            {"package": package,
             "url": "https://play.google.com/store/apps/details?id="
                    + package if package else ""}, (), line)

    # ---- حافظة ----
    def b_copy_history(a, line):
        arity(a, 1, 2, "انسخ_بسجل", line)
        text = _text(a[0], "نص النسخ", line, 20000)
        label = str(a[1]) if len(a) > 1 else ""
        state["clipboard"] = [e for e in state["clipboard"]
                              if e["نص"] != text]
        state["clipboard"].insert(
            0, {"نص": text, "text": text, "عنوان": label,
                "label": label, "وقت": time.time()})
        del state["clipboard"][MAX_CLIPBOARD_HISTORY:]
        if state["clipboard_cb"] is not None:
            return call_marker(state["clipboard_cb"], text, line)
        return True

    def b_clipboard_history(a, line):
        arity(a, 0, 1, "سجل_الحافظة", line)
        limit = int(a[0]) if a else MAX_CLIPBOARD_HISTORY
        return [dict(e) for e in state["clipboard"][:max(0, limit)]]

    def b_clear_clipboard(a, line):
        arity(a, 0, 0, "امسح_سجل_الحافظة", line)
        state["clipboard"] = []
        return True

    def b_on_clipboard(a, line):
        arity(a, 1, 1, "عند_تغير_الحافظة", line)
        state["clipboard_cb"] = a[0]
        return True

    # ---- قنوات إشعارات ----
    def b_create_channel(a, line):
        arity(a, 1, 3, "انشئ_قناة_اشعار", line)
        spec = normalize_channel(
            a[0], a[1] if len(a) > 1 else None,
            a[2] if len(a) > 2 else None, line)
        state["channels"][spec["id"]] = spec
        return dict(spec)

    def b_list_channels(a, line):
        arity(a, 0, 0, "قنوات_الاشعارات", line)
        return [dict(c) for c in state["channels"].values()]

    def b_delete_channel(a, line):
        arity(a, 1, 1, "امسح_قناة_اشعار", line)
        return state["channels"].pop(str(a[0]), None) is not None

    def b_notifications_enabled(a, line):
        arity(a, 0, 0, "اشعارات_مفعلة", line)
        return _unavailable(
            "notifications_enabled",
            "حالة إذن الإشعارات من نظام أندرويد في الـAPK بس")

    def b_notification_settings(a, line):
        arity(a, 0, 1, "اعدادات_الاشعارات", line)
        return intent_result("notification_settings",
                             {"channel": str(a[0]) if a else ""},
                             (), line)

    # ---- منبه/بطارية ----
    def b_exact_alarm(a, line):
        arity(a, 0, 0, "منبه_دقيق_مسموح", line)
        return _unavailable(
            "exact_alarm",
            "إذن المنبه الدقيق (أندرويد 12+) بيتفحص في الـAPK بس")

    def b_request_exact_alarm(a, line):
        arity(a, 0, 0, "اطلب_منبه_دقيق", line)
        return intent_result("request_exact_alarm", {}, (), line)

    def b_battery_opt(a, line):
        arity(a, 0, 0, "حالة_تحسين_البطارية", line)
        return _unavailable(
            "battery_optimization",
            "استثناء تحسين البطارية بيتفحص في الـAPK بس")

    def b_request_battery(a, line):
        arity(a, 0, 0, "اطلب_استثناء_بطارية", line)
        return intent_result("request_battery_exemption", {}, (), line)

    # ---- جهاز ----
    def b_network(a, line):
        arity(a, 0, 0, "نوع_الشبكة", line)
        return {"متصل": None, "connected": None, "نوع": "غير_معروف",
                "type": "unknown", "مقاسة": None, "metered": None,
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": "نوع الشبكة والقياس من أندرويد في الـAPK بس"}

    def b_storage(a, line):
        arity(a, 0, 0, "احصاء_التخزين", line)
        usage = shutil.disk_usage(os.getcwd())
        return {"كلي": usage.total, "total_bytes": usage.total,
                "متاح": usage.free, "free_bytes": usage.free,
                "مستخدم": usage.used, "used_bytes": usage.used,
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": "دي مساحة قرص بيئة المفسر، مش هاتفك — "
                          "الـAPK بيرجع تخزين الجهاز والتطبيق"}

    def b_thermal(a, line):
        arity(a, 0, 0, "حالة_الحرارة", line)
        return {"حالة": "غير_معروفة", "status": "unknown",
                "مستوى": -1, "level": -1, "بيئة": "مفسر",
                "environment": "interpreter"}

    def b_memory(a, line):
        arity(a, 0, 0, "حالة_الذاكرة", line)
        total = free = None
        try:
            with open("/proc/meminfo", encoding="utf-8") as fh:
                for row in fh:
                    if row.startswith("MemTotal:"):
                        total = int(row.split()[1]) * 1024
                    elif row.startswith("MemAvailable:"):
                        free = int(row.split()[1]) * 1024
        except OSError:
            pass
        return {"كلي": total, "total_bytes": total, "متاح": free,
                "available_bytes": free, "منخفضة": False,
                "low_memory": False, "بيئة": "مفسر",
                "environment": "interpreter"}

    def b_device(a, line):
        arity(a, 0, 0, "حالة_الجهاز", line)
        return {"بيئة": "مفسر", "environment": "interpreter",
                "نظام": os.name, "ملحوظة": "معلومات الجهاز الحقيقية "
                                            "(موديل/أندرويد) من الـAPK"}

    # ---- نافذة ----
    def b_brightness(a, line):
        arity(a, 0, 0, "سطوع_النافذة", line)
        return {"سطوع": state["brightness"],
                "brightness": state["brightness"],
                "نظام": state["brightness"] < 0,
                "system": state["brightness"] < 0,
                "بيئة": "مفسر", "environment": "interpreter"}

    def b_set_brightness(a, line):
        arity(a, 1, 1, "عين_سطوع_النافذة", line)
        state["brightness"] = normalize_brightness(a[0], line)
        return b_brightness([], line)

    def _window_flag(key, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            state[key] = bool(a[0])
            return {"ناجح": True, "ok": True, "قيمة": state[key],
                    "value": state[key], "بيئة": "مفسر",
                    "environment": "interpreter",
                    "ملحوظة": "اتحفظت كحالة معاينة؛ التطبيق الفعلي "
                              "على نافذة الـAPK"}
        return fn

    def b_orientation(a, line):
        arity(a, 1, 1, "قفل_الاتجاه", line)
        state["orientation"] = normalize_orientation(a[0], line)
        return {"اتجاه": state["orientation"],
                "orientation": state["orientation"],
                "بيئة": "مفسر", "environment": "interpreter"}

    # ---- اهتزاز/تنبيهات/حوارات ----
    def b_haptic(a, line):
        arity(a, 1, 2, "اهتزاز_بنمط", line)
        spec = normalize_haptic(a[0], line)
        return {"ناجح": False, "ok": False, "نمط": spec,
                "pattern": spec, "بيئة": "مفسر",
                "environment": "interpreter",
                "ملحوظة": "المفسر مفيهوش محرك اهتزاز — النمط اتأكد "
                          "وبيتنفذ في الـAPK"}

    def b_cancel_haptics(a, line):
        arity(a, 0, 0, "اوقف_الاهتزاز", line)
        return True

    def b_toast(a, line):
        arity(a, 1, 2, "تنبيه_بالدور", line)
        text = _text(a[0], "نص التنبيه", line, 300)
        state["toasts"].append(text)
        if out is not None:
            out.write(text + "\n")
        return {"في_الطابور": len(state["toasts"]),
                "queued": len(state["toasts"])}

    def b_snackbar(a, line):
        arity(a, 1, 3, "رسالة_سفلية", line)
        text = _text(a[0], "نص الرسالة السفلية", line, 300)
        action = str(a[1]) if len(a) > 1 and isinstance(a[1], str) \
            else ""
        state["snackbars"].append({"نص": text, "اجراء": action})
        if out is not None:
            out.write(text + "\n")
        return {"في_الطابور": len(state["snackbars"]),
                "queued": len(state["snackbars"])}

    def b_clear_snackbars(a, line):
        arity(a, 0, 0, "امسح_رسائل_سفلية", line)
        state["snackbars"] = []
        return True

    def _options(name):
        def fn(a, line):
            arity(a, 2, 3, name, line)
            title = _text(a[0], "عنوان الحوار", line, 200)
            options = normalize_options_list(a[1], line)
            result = _unavailable(
                name, "الحوار بيظهر في الـAPK بس — المفسر اتأكد من "
                      "العنوان والخيارات")
            result["عنوان"] = title
            result["خيارات"] = options
            return maybe_cb(a[2:], result, line)
        return fn

    def b_confirm(a, line):
        arity(a, 1, 3, "تأكيد_بأزرار", line)
        if isinstance(a[0], dict):
            spec = a[0]
            title = _text(_opt(spec, "عنوان", "title"), "عنوان التأكيد",
                          line, 200)
            message = str(_opt(spec, "نص", "message", default="") or "")
        else:
            title = _text(a[0], "عنوان التأكيد", line, 200)
            message = str(a[1]) if len(a) > 1 \
                and isinstance(a[1], str) else ""
        result = _unavailable(
            "confirm_dialog", "حوار التأكيد بيظهر في الـAPK بس")
        result["عنوان"] = title
        result["نص"] = message
        return maybe_cb(a, result, line)

    # ---- منتقيات/نيات ----
    def b_pick_image(a, line):
        arity(a, 1, 2, "اختر_صورة_للقص", line)
        options = a[1] if len(a) > 1 and isinstance(a[1], dict) else {}
        aspect = _opt(options, "نسبة", "aspect", default=[1, 1])
        if not isinstance(aspect, list) or len(aspect) != 2:
            raise SahlError("نسبة القص قائمة [عرض، طول] زي [4, 3]",
                            line)
        crop_info(100, 100, aspect[0], aspect[1], line=line)
        return intent_result("pick_image_crop",
                             {"aspect": aspect,
                              "crop": bool(_opt(
                                  options, "قص", "crop",
                                  default=True))}, a, line)

    def b_crop_info(a, line):
        arity(a, 2, 5, "معلومات_قص_صورة", line)
        return crop_info(a[0], a[1],
                         a[2] if len(a) > 2 else 1,
                         a[3] if len(a) > 3 else 1,
                         a[4] if len(a) > 4 else None, line)

    def b_pick_contact(a, line):
        arity(a, 1, 2, "اختر_جهة_اتصال", line)
        options = a[1] if len(a) > 1 and isinstance(a[1], dict) else {}
        kind = str(_opt(options, "نوع", "kind", default="جهة") or "جهة")
        if kind not in ("جهة", "هاتف", "بريد", "contact", "phone",
                        "email"):
            raise SahlError(
                "نوع اختيار جهة الاتصال: جهة، هاتف، أو بريد", line)
        return intent_result("pick_contact", {"kind": kind}, a, line)

    def b_calendar(a, line):
        arity(a, 1, 1, "ضيف_حدث_تقويم", line)
        return intent_result("add_calendar_event",
                             normalize_calendar_event(a[0], line),
                             (), line)

    def b_dialer(a, line):
        arity(a, 1, 1, "افتح_المتصل", line)
        return intent_result("open_dialer",
                             {"phone": normalize_phone(a[0], line)},
                             (), line)

    def b_sms(a, line):
        arity(a, 1, 2, "ابعت_رسالة_نصية", line)
        return intent_result(
            "compose_sms",
            {"phone": normalize_phone(a[0], line),
             "body": str(a[1]) if len(a) > 1 else ""}, (), line)

    def b_email(a, line):
        arity(a, 1, 3, "ابعت_بريد", line)
        spec = normalize_email(a[0],
                               a[1] if len(a) > 1 else "",
                               a[2] if len(a) > 2 else "", line)
        return intent_result("compose_email", spec, (), line)

    def b_app_settings(a, line):
        arity(a, 0, 0, "اعدادات_التطبيق", line)
        return intent_result("open_app_settings", {}, (), line)

    pairs = [
        ("شارك_نص", "share_text", b_share_text),
        ("شارك_ملف_من_التطبيق", "share_app_file", b_share_file),
        ("شارك_ملفات", "share_files", b_share_files),
        ("عرف_اختصارات", "define_shortcuts", b_define_shortcuts),
        ("اختصارات_التطبيق", "app_shortcuts", b_app_shortcuts),
        ("امسح_اختصارات", "clear_shortcuts", b_clear_shortcuts),
        ("عند_اختصار", "on_shortcut", b_on_shortcut),
        ("اطلب_تقييم_داخلي", "request_in_app_review", b_request_review),
        ("حالة_تحديث_داخلي", "in_app_update_status", b_update_status),
        ("ابدأ_تحديث_داخلي", "start_in_app_update", b_start_update),
        ("قيم_التطبيق", "rate_app", b_rate_app),
        ("انسخ_بسجل", "copy_with_history", b_copy_history),
        ("سجل_الحافظة", "clipboard_history", b_clipboard_history),
        ("امسح_سجل_الحافظة", "clear_clipboard_history",
         b_clear_clipboard),
        ("عند_تغير_الحافظة", "on_clipboard_change", b_on_clipboard),
        ("انشئ_قناة_اشعار", "create_notification_channel",
         b_create_channel),
        ("قنوات_الاشعارات", "notification_channels", b_list_channels),
        ("امسح_قناة_اشعار", "delete_notification_channel",
         b_delete_channel),
        ("اشعارات_مفعلة", "notifications_enabled",
         b_notifications_enabled),
        ("اعدادات_الاشعارات", "open_notification_settings",
         b_notification_settings),
        ("منبه_دقيق_مسموح", "exact_alarm_allowed", b_exact_alarm),
        ("اطلب_منبه_دقيق", "request_exact_alarm",
         b_request_exact_alarm),
        ("حالة_تحسين_البطارية", "battery_optimization_status",
         b_battery_opt),
        ("اطلب_استثناء_بطارية", "request_battery_exemption",
         b_request_battery),
        ("نوع_الشبكة", "network_info", b_network),
        ("احصاء_التخزين", "storage_stats", b_storage),
        ("حالة_الحرارة", "thermal_status", b_thermal),
        ("حالة_الذاكرة", "memory_status", b_memory),
        ("حالة_الجهاز", "device_status", b_device),
        ("سطوع_النافذة", "window_brightness", b_brightness),
        ("عين_سطوع_النافذة", "set_window_brightness", b_set_brightness),
        ("ابق_الشاشة_مضاءة", "keep_screen_on",
         _window_flag("keep_on", "ابق_الشاشة_مضاءة")),
        ("ملء_الشاشة", "set_fullscreen",
         _window_flag("fullscreen", "ملء_الشاشة")),
        ("قفل_الاتجاه", "lock_orientation", b_orientation),
        ("اهتزاز_بنمط", "haptic_pattern", b_haptic),
        ("اوقف_الاهتزاز", "cancel_haptics", b_cancel_haptics),
        ("تنبيه_بالدور", "queued_toast", b_toast),
        ("رسالة_سفلية", "show_snackbar", b_snackbar),
        ("امسح_رسائل_سفلية", "clear_snackbars", b_clear_snackbars),
        ("حوار_خيارات", "options_dialog", _options("حوار_خيارات")),
        ("شيت_خيارات", "options_sheet", _options("شيت_خيارات")),
        ("تأكيد_بأزرار", "confirm_dialog", b_confirm),
        ("اختر_صورة_للقص", "pick_image_crop", b_pick_image),
        ("معلومات_قص_صورة", "crop_info", b_crop_info),
        ("اختر_جهة_اتصال", "pick_contact", b_pick_contact),
        ("ضيف_حدث_تقويم", "add_calendar_event", b_calendar),
        ("افتح_المتصل", "open_dialer", b_dialer),
        ("ابعت_رسالة_نصية", "compose_sms", b_sms),
        ("ابعت_بريد", "compose_email", b_email),
        ("اعدادات_التطبيق", "open_app_settings", b_app_settings),
    ]
    builtins = {}
    for arabic, english, fn in pairs:
        builtins[arabic] = fn
        builtins[english] = fn
    return builtins


# =====================================================================
# مصدر Java للـruntime (SahlWave12Android.java)
# =====================================================================
JAVA_SOURCE = 'package com.sahl.runtime;\n\nimport android.app.Activity;\nimport android.app.AlarmManager;\nimport android.app.AlertDialog;\nimport android.app.Dialog;\nimport android.app.NotificationChannel;\nimport android.app.NotificationManager;\nimport android.content.ClipData;\nimport android.content.ClipboardManager;\nimport android.content.ContentProvider;\nimport android.content.ContentValues;\nimport android.content.Context;\nimport android.content.Intent;\nimport android.content.SharedPreferences;\nimport android.content.pm.ActivityInfo;\nimport android.content.pm.PackageInfo;\nimport android.content.pm.PackageManager;\nimport android.content.pm.ShortcutInfo;\nimport android.content.pm.ShortcutManager;\nimport android.database.Cursor;\nimport android.graphics.BitmapFactory;\nimport android.graphics.Color;\nimport android.graphics.drawable.GradientDrawable;\nimport android.graphics.drawable.Icon;\nimport android.net.ConnectivityManager;\nimport android.net.Network;\nimport android.net.NetworkCapabilities;\nimport android.net.Uri;\nimport android.os.Build;\nimport android.os.Environment;\nimport android.os.Handler;\nimport android.os.Looper;\nimport android.os.ParcelFileDescriptor;\nimport android.os.PowerManager;\nimport android.os.StatFs;\nimport android.os.VibrationEffect;\nimport android.os.Vibrator;\nimport android.os.VibratorManager;\nimport android.provider.CalendarContract;\nimport android.provider.ContactsContract;\nimport android.provider.OpenableColumns;\nimport android.provider.Settings;\nimport android.view.Gravity;\nimport android.view.View;\nimport android.view.ViewGroup;\nimport android.view.Window;\nimport android.view.WindowInsets;\nimport android.view.WindowInsetsController;\nimport android.view.WindowManager;\nimport android.webkit.MimeTypeMap;\nimport android.widget.ArrayAdapter;\nimport android.widget.Button;\nimport android.widget.FrameLayout;\nimport android.widget.LinearLayout;\nimport android.widget.ListView;\nimport android.widget.TextView;\nimport android.widget.Toast;\n\nimport org.json.JSONArray;\nimport org.json.JSONObject;\n\nimport java.io.File;\nimport java.io.FileNotFoundException;\nimport java.lang.reflect.Method;\nimport java.lang.reflect.Proxy;\nimport java.util.ArrayDeque;\nimport java.util.ArrayList;\nimport java.util.Arrays;\nimport java.util.Collections;\nimport java.util.LinkedHashMap;\nimport java.util.List;\nimport java.util.Map;\n\n/**\n * موجة 1.2 — أندرويد وتصميم في سهل (wave12)، من غير مكتبات خارجية\n * إجبارية: ورقة مشاركة نص/ملفات (مزود محتوى خاص بالتطبيق)، اختصارات\n * ديناميكية، تقييم/تحديث Play بجسر انعكاسي لو المكتبة مربوطة (ومن\n * غيرها حالة صريحة وبديل صفحة المتجر)، سجل حافظة التطبيق، قنوات\n * إشعارات، منبه دقيق/بطارية، شبكة/تخزين/حرارة/ذاكرة، سطوع نافذة\n * وشاشة مضاءة وملء شاشة واتجاه، أنماط اهتزاز، تنبيهات ورسائل سفلية\n * بالدور، حوارات وشيتات خيارات، منتقي صورة/جهة اتصال، ونيات تقويم\n * ومتصل ورسائل وبريد وإعدادات.\n *\n * حدود صادقة: التقييم الداخلي قرار Google (ممكن مايظهرش)، سجل\n * الحافظة للي التطبيق نسخه أو اتغير وهو في المقدمة بس (أندرويد 10+\n * بيمنع الخلفية)، نية قص النظام مش مضمونة على كل جهاز، والسطوع\n * لنافذة التطبيق بس مش سطوع النظام العام.\n */\npublic final class SahlWave12Android {\n    private SahlWave12Android() {}\n\n    private static final int REQ_PICK_IMAGE = 7741;\n    private static final int REQ_CROP = 7742;\n    private static final int REQ_PICK_CONTACT = 7743;\n    private static final int REQ_UPDATE = 7744;\n    private static final String PREFS = "sahl_wave12";\n    private static final int MAX_CLIP = 20;\n    private static final Handler MAIN = new Handler(Looper.getMainLooper());\n\n    private static Activity activity;\n    private static Object shortcutCallback;\n    private static Object clipboardCallback;\n    private static Object pickImageCallback;\n    private static Map<String, Object> pickImageOptions;\n    private static Object pickContactCallback;\n    private static boolean clipboardListening;\n\n    public static void init(Activity act) {\n        if (act == null) return;\n        activity = act;\n        // اختصار فتح التطبيق قبل تسجيل عند_اختصار: بيتحفظ ويتسلم أول\n        // ما الدالة تتسجل (handleNewIntent للفتحات اللي بعد كده).\n        try { captureShortcut(act.getIntent()); } catch (Throwable ignored) {}\n    }\n\n    public static void handleNewIntent(Activity act, Intent intent) {\n        if (act != null) activity = act;\n        try { captureShortcut(intent); } catch (Throwable ignored) {}\n    }\n\n    public static void handleActivityResult(Activity act, int requestCode,\n            int resultCode, Intent data) {\n        if (act != null) activity = act;\n        if (requestCode == REQ_PICK_IMAGE) {\n            if (resultCode != Activity.RESULT_OK || data == null\n                    || data.getData() == null) {\n                deliver(pickImageCallback, result(false, "canceled",\n                        "اختيار الصورة اتلغى"));\n                pickImageCallback = null;\n                return;\n            }\n            Uri uri = data.getData();\n            Map<String, Object> info = imageInfo(uri);\n            boolean wantCrop = pickImageOptions == null\n                    || bool(opt(pickImageOptions, "قص", "crop"), true);\n            if (!wantCrop || act == null) {\n                info.put("ناجح", true); info.put("ok", true);\n                info.put("مقصوصة", false); info.put("cropped", false);\n                deliver(pickImageCallback, info);\n                pickImageCallback = null;\n                return;\n            }\n            startCrop(act, uri, info);\n        } else if (requestCode == REQ_CROP) {\n            Map<String, Object> info = pendingCropInfo;\n            pendingCropInfo = null;\n            if (info == null) info = map();\n            boolean ok = resultCode == Activity.RESULT_OK;\n            info.put("ناجح", ok); info.put("ok", ok);\n            info.put("مقصوصة", ok); info.put("cropped", ok);\n            if (data != null && data.getData() != null) {\n                info.put("رابط_القص", data.getData().toString());\n                info.put("cropped_uri", data.getData().toString());\n            }\n            if (!ok) {\n                info.put("سبب", "crop_canceled");\n                info.put("ملحوظة", "القص اتلغى أو فشل — الصورة "\n                        + "الأصلية في «رابط» زي ما هي");\n            }\n            deliver(pickImageCallback, info);\n            pickImageCallback = null;\n        } else if (requestCode == REQ_PICK_CONTACT) {\n            if (resultCode != Activity.RESULT_OK || data == null\n                    || data.getData() == null) {\n                deliver(pickContactCallback, result(false, "canceled",\n                        "اختيار جهة الاتصال اتلغى"));\n            } else {\n                deliver(pickContactCallback,\n                        contactInfo(data.getData()));\n            }\n            pickContactCallback = null;\n        }\n    }\n\n    private static Map<String, Object> pendingCropInfo;\n    private static Map<String, Object> pendingShortcut;\n\n    // ---------- مساعدات قيم ----------\n    private static String str(Object v) {\n        return v == null ? "" : SahlRT.text(v);\n    }\n\n    private static boolean bool(Object v, boolean fallback) {\n        return v == null ? fallback : SahlRT.truthy(v);\n    }\n\n    private static double num(Object v, double fallback) {\n        return v instanceof Number ? ((Number) v).doubleValue() : fallback;\n    }\n\n    @SuppressWarnings("unchecked")\n    private static Map<String, Object> opts(Object v) {\n        if (v instanceof Map) {\n            Map<String, Object> out = new LinkedHashMap<>();\n            for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {\n                out.put(String.valueOf(e.getKey()), e.getValue());\n            }\n            return out;\n        }\n        return new LinkedHashMap<>();\n    }\n\n    private static Object opt(Map<String, Object> o, String... keys) {\n        for (String key : keys) {\n            if (o.containsKey(key) && o.get(key) != null) return o.get(key);\n        }\n        return null;\n    }\n\n    private static List<Object> list(Object v) {\n        if (v instanceof List) return new ArrayList<>((List<?>) v);\n        return new ArrayList<>();\n    }\n\n    private static Map<String, Object> map(Object... pairs) {\n        Map<String, Object> out = new LinkedHashMap<>();\n        for (int i = 0; i + 1 < pairs.length; i += 2) {\n            out.put(String.valueOf(pairs[i]), pairs[i + 1]);\n        }\n        return out;\n    }\n\n    private static Map<String, Object> result(boolean ok, String reason,\n            String note) {\n        return map("ناجح", ok, "ok", ok, "سبب", reason, "reason", reason,\n                "ملحوظة", note, "note", note);\n    }\n\n    private static Activity act() {\n        if (activity == null) {\n            throw new RuntimeException(\n                    "مفيش نشاط أندرويد جاهز — الدالة دي بتشتغل في "\n                    + "الـAPK بعد فتح التطبيق بس");\n        }\n        return activity;\n    }\n\n    private static Context ctx() { return act().getApplicationContext(); }\n\n    private static Object callbackIn(Object... a) {\n        for (Object arg : a) {\n            if (arg instanceof SahlRT.SahlFn) return arg;\n        }\n        return null;\n    }\n\n    private static void deliver(final Object fn, final Object value) {\n        if (fn == null) return;\n        MAIN.post(() -> {\n            try { SahlRT.callFn(fn, value); } catch (Throwable ignored) {}\n        });\n    }\n\n    private static void onMain(Runnable task) {\n        if (Looper.myLooper() == Looper.getMainLooper()) task.run();\n        else MAIN.post(task);\n    }\n\n    private static String needText(Object v, String what, int max) {\n        String text = str(v);\n        if (text.trim().isEmpty()) {\n            throw new RuntimeException(what + " لازم نص مش فاضي");\n        }\n        if (text.length() > max) {\n            throw new RuntimeException(what + " أطول من " + max + " حرف");\n        }\n        return text;\n    }\n\n    private static void startIntent(Intent intent, String what) {\n        try {\n            act().startActivity(intent);\n        } catch (android.content.ActivityNotFoundException e) {\n            throw new RuntimeException("مفيش تطبيق على الجهاز بيستقبل "\n                    + what + " — ثبّت تطبيق مناسب وجرّب تاني");\n        }\n    }\n\n    // ================= مشاركة =================\n    public static Object shareText(Object... a) {\n        String text = needText(a.length > 0 ? a[0] : null,\n                "نص المشاركة", 20000);\n        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);\n        Intent intent = new Intent(Intent.ACTION_SEND);\n        intent.setType("text/plain");\n        intent.putExtra(Intent.EXTRA_TEXT, text);\n        String subject = str(opt(o, "موضوع", "subject"));\n        if (!subject.isEmpty()) intent.putExtra(Intent.EXTRA_SUBJECT,\n                subject);\n        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",\n                "عنوان", "title"));\n        startIntent(Intent.createChooser(intent,\n                title.isEmpty() ? "شارك عبر" : title), "المشاركة");\n        return result(true, "shared", "اتفتحت ورقة مشاركة النظام");\n    }\n\n    /** ملف جوه مجلدات التطبيق -> رابط content من مزودنا الخاص. */\n    private static Uri shareUriFor(String path) {\n        if (path.startsWith("content://")) return Uri.parse(path);\n        if (path.contains("..")) {\n            throw new RuntimeException("مشاركة ملف: مسار فيه «..» مرفوض");\n        }\n        File file = resolveAppFile(path);\n        if (file == null || !file.isFile()) {\n            throw new RuntimeException("ملف المشاركة مش موجود جوه "\n                    + "مجلدات التطبيق: " + path + " — انسخه لمجلد "\n                    + "التطبيق الأول (اكتب_ملف) وبعدين شاركه");\n        }\n        String authority = ctx().getPackageName() + ".sahlshare";\n        return new Uri.Builder().scheme("content").authority(authority)\n                .appendPath(ShareProvider.encodePath(file)).build();\n    }\n\n    private static File resolveAppFile(String path) {\n        Context c = ctx();\n        List<File> roots = Arrays.asList(c.getFilesDir(),\n                c.getCacheDir(), c.getExternalFilesDir(null),\n                c.getExternalCacheDir());\n        File direct = new File(path);\n        List<File> candidates = new ArrayList<>();\n        if (direct.isAbsolute()) candidates.add(direct);\n        for (File root : roots) {\n            if (root != null) candidates.add(new File(root, path));\n        }\n        for (File candidate : candidates) {\n            try {\n                String canonical = candidate.getCanonicalPath();\n                for (File root : roots) {\n                    if (root != null && canonical.startsWith(\n                            root.getCanonicalPath() + File.separator)) {\n                        return candidate;\n                    }\n                }\n            } catch (Exception ignored) {}\n        }\n        return null;\n    }\n\n    private static String mimeFor(String path, String declared) {\n        if (declared != null && declared.contains("/")) return declared;\n        String ext = MimeTypeMap.getFileExtensionFromUrl(path);\n        String mime = ext == null ? null\n                : MimeTypeMap.getSingleton().getMimeTypeFromExtension(\n                        ext.toLowerCase());\n        return mime == null ? "application/octet-stream" : mime;\n    }\n\n    public static Object shareAppFile(Object... a) {\n        String path = needText(a.length > 0 ? a[0] : null,\n                "مسار ملف المشاركة", 1000);\n        if (path.contains("://") && !path.startsWith("content://")) {\n            throw new RuntimeException("مشاركة ملف: المسار يا ملف جوه "\n                    + "مجلدات التطبيق يا رابط content://");\n        }\n        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);\n        Uri uri = shareUriFor(path);\n        Intent intent = new Intent(Intent.ACTION_SEND);\n        intent.setType(mimeFor(path, str(opt(o, "نوع", "mime", "type"))));\n        intent.putExtra(Intent.EXTRA_STREAM, uri);\n        String text = str(opt(o, "نص", "text"));\n        if (!text.isEmpty()) intent.putExtra(Intent.EXTRA_TEXT, text);\n        String subject = str(opt(o, "موضوع", "subject"));\n        if (!subject.isEmpty()) intent.putExtra(Intent.EXTRA_SUBJECT,\n                subject);\n        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);\n        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",\n                "عنوان", "title"));\n        startIntent(Intent.createChooser(intent,\n                title.isEmpty() ? "شارك عبر" : title), "مشاركة الملف");\n        return result(true, "shared",\n                "اتفتحت ورقة المشاركة بمنحة قراءة مؤقتة للملف");\n    }\n\n    public static Object shareFiles(Object... a) {\n        List<Object> paths = list(a.length > 0 ? a[0] : null);\n        if (paths.isEmpty() || paths.size() > 20) {\n            throw new RuntimeException(\n                    "شارك_ملفات مستنية قائمة مسارات من 1 لـ 20");\n        }\n        Map<String, Object> o = opts(a.length > 1 ? a[1] : null);\n        ArrayList<Uri> uris = new ArrayList<>();\n        String commonMime = null;\n        for (Object item : paths) {\n            String path = needText(item, "مسار ملف المشاركة", 1000);\n            uris.add(shareUriFor(path));\n            String mime = mimeFor(path, str(opt(o, "نوع", "mime")));\n            if (commonMime == null) commonMime = mime;\n            else if (!commonMime.equals(mime)) {\n                String top = mime.split("/")[0];\n                commonMime = commonMime.startsWith(top + "/")\n                        ? top + "/*" : "*/*";\n            }\n        }\n        Intent intent = new Intent(uris.size() == 1\n                ? Intent.ACTION_SEND : Intent.ACTION_SEND_MULTIPLE);\n        intent.setType(commonMime == null ? "*/*" : commonMime);\n        if (uris.size() == 1) {\n            intent.putExtra(Intent.EXTRA_STREAM, uris.get(0));\n        } else {\n            intent.putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris);\n        }\n        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);\n        String title = str(opt(o, "عنوان_الاختيار", "chooser_title",\n                "عنوان", "title"));\n        startIntent(Intent.createChooser(intent,\n                title.isEmpty() ? "شارك عبر" : title), "مشاركة الملفات");\n        Map<String, Object> out = result(true, "shared",\n                "اتفتحت ورقة المشاركة");\n        out.put("عدد", (long) uris.size());\n        out.put("count", (long) uris.size());\n        return out;\n    }\n\n    /** مزود محتوى خاص: بيخدم ملفات مجلدات التطبيق بس، قراءة فقط،\n     *  وبمنحة مؤقتة من نية المشاركة. من غير AndroidX/FileProvider. */\n    public static final class ShareProvider extends ContentProvider {\n        static String encodePath(File file) {\n            return android.util.Base64.encodeToString(\n                    file.getAbsolutePath().getBytes(\n                            java.nio.charset.StandardCharsets.UTF_8),\n                    android.util.Base64.URL_SAFE\n                            | android.util.Base64.NO_WRAP\n                            | android.util.Base64.NO_PADDING);\n        }\n\n        private File fileFor(Uri uri) {\n            try {\n                String encoded = uri.getLastPathSegment();\n                String path = new String(android.util.Base64.decode(\n                        encoded, android.util.Base64.URL_SAFE),\n                        java.nio.charset.StandardCharsets.UTF_8);\n                File file = new File(path).getCanonicalFile();\n                Context c = getContext();\n                if (c == null) return null;\n                List<File> roots = Arrays.asList(c.getFilesDir(),\n                        c.getCacheDir(), c.getExternalFilesDir(null),\n                        c.getExternalCacheDir());\n                for (File root : roots) {\n                    if (root != null && file.getPath().startsWith(\n                            root.getCanonicalPath() + File.separator)) {\n                        return file;\n                    }\n                }\n            } catch (Exception ignored) {}\n            return null;\n        }\n\n        @Override public boolean onCreate() { return true; }\n\n        @Override public ParcelFileDescriptor openFile(Uri uri,\n                String mode) throws FileNotFoundException {\n            File file = fileFor(uri);\n            if (file == null || !file.isFile()) {\n                throw new FileNotFoundException(\n                        "ملف المشاركة مش متاح: " + uri);\n            }\n            if (!"r".equals(mode) && !"rb".equals(mode)) {\n                throw new FileNotFoundException(\n                        "مزود مشاركة سهل للقراءة بس");\n            }\n            return ParcelFileDescriptor.open(file,\n                    ParcelFileDescriptor.MODE_READ_ONLY);\n        }\n\n        @Override public String getType(Uri uri) {\n            File file = fileFor(uri);\n            return file == null ? "application/octet-stream"\n                    : mimeFor(file.getName(), "");\n        }\n\n        @Override public Cursor query(Uri uri, String[] projection,\n                String selection, String[] selectionArgs,\n                String sortOrder) {\n            File file = fileFor(uri);\n            android.database.MatrixCursor cursor =\n                    new android.database.MatrixCursor(new String[]{\n                            OpenableColumns.DISPLAY_NAME,\n                            OpenableColumns.SIZE});\n            if (file != null) {\n                cursor.addRow(new Object[]{file.getName(), file.length()});\n            }\n            return cursor;\n        }\n\n        @Override public Uri insert(Uri uri, ContentValues values) {\n            throw new UnsupportedOperationException("قراءة بس");\n        }\n\n        @Override public int delete(Uri uri, String selection,\n                String[] selectionArgs) {\n            throw new UnsupportedOperationException("قراءة بس");\n        }\n\n        @Override public int update(Uri uri, ContentValues values,\n                String selection, String[] selectionArgs) {\n            throw new UnsupportedOperationException("قراءة بس");\n        }\n    }\n\n    // ================= اختصارات =================\n    private static List<Map<String, Object>> parseShortcuts(Object arg) {\n        List<Object> items = list(arg);\n        if (items.isEmpty() || items.size() > 5) {\n            throw new RuntimeException("الاختصارات قائمة من 1 لـ 5 "\n                    + "(حد أندرويد العملي للظاهر)");\n        }\n        List<Map<String, Object>> out = new ArrayList<>();\n        List<String> seen = new ArrayList<>();\n        for (Object item : items) {\n            Map<String, Object> o = opts(item);\n            String id = str(opt(o, "معرف", "id"));\n            if (!id.matches("[A-Za-z0-9][A-Za-z0-9._-]{0,63}")) {\n                throw new RuntimeException(\n                        "معرف اختصار مش سليم «" + id + "»");\n            }\n            if (seen.contains(id)) {\n                throw new RuntimeException("معرف الاختصار مكرر: " + id);\n            }\n            seen.add(id);\n            String title = needText(opt(o, "عنوان", "title",\n                    "short_label"), "عنوان اختصار «" + id + "»", 25);\n            String longTitle = str(opt(o, "عنوان_طويل", "long_title",\n                    "long_label"));\n            out.add(map("id", id, "title", title,\n                    "long_title", longTitle.isEmpty() ? title : longTitle,\n                    "page", str(opt(o, "صفحة", "page", "screen")),\n                    "data", str(opt(o, "بيانات", "data")),\n                    "rank", (long) num(opt(o, "ترتيب", "rank"),\n                            out.size())));\n        }\n        Collections.sort(out, (x, y) -> Long.compare(\n                (long) num(x.get("rank"), 0), (long) num(y.get("rank"), 0)));\n        return out;\n    }\n\n    public static Object defineShortcuts(Object... a) {\n        List<Map<String, Object>> specs = parseShortcuts(\n                a.length > 0 ? a[0] : null);\n        if (Build.VERSION.SDK_INT < 25) {\n            return result(false, "unsupported_android",\n                    "الاختصارات الديناميكية محتاجة أندرويد 7.1+");\n        }\n        ShortcutManager manager = ctx().getSystemService(\n                ShortcutManager.class);\n        if (manager == null) {\n            return result(false, "unsupported",\n                    "مفيش ShortcutManager على الجهاز ده");\n        }\n        int max = manager.getMaxShortcutCountPerActivity();\n        if (specs.size() > max) {\n            throw new RuntimeException("الجهاز بيقبل " + max\n                    + " اختصار بالكتير، جاله " + specs.size());\n        }\n        List<ShortcutInfo> shortcuts = new ArrayList<>();\n        for (Map<String, Object> spec : specs) {\n            Intent intent = new Intent(ctx(), act().getClass());\n            intent.setAction(Intent.ACTION_VIEW);\n            intent.putExtra("sahl_shortcut", str(spec.get("id")));\n            intent.putExtra("sahl_shortcut_page", str(spec.get("page")));\n            intent.putExtra("sahl_shortcut_data", str(spec.get("data")));\n            ShortcutInfo.Builder builder = new ShortcutInfo.Builder(\n                    ctx(), str(spec.get("id")))\n                    .setShortLabel(str(spec.get("title")))\n                    .setLongLabel(str(spec.get("long_title")))\n                    .setRank((int) num(spec.get("rank"), 0))\n                    .setIntent(intent);\n            try {\n                builder.setIcon(Icon.createWithResource(ctx(),\n                        ctx().getApplicationInfo().icon));\n            } catch (Throwable ignored) {}\n            shortcuts.add(builder.build());\n        }\n        boolean ok = manager.setDynamicShortcuts(shortcuts);\n        Map<String, Object> out = result(ok,\n                ok ? "defined" : "rate_limited",\n                ok ? "الاختصارات ظهرت على أيقونة التطبيق (ضغطة طويلة)"\n                   : "النظام رفض تحديث الاختصارات دلوقتي (حد معدل) — "\n                     + "جرّب بعد شوية");\n        out.put("عدد", (long) specs.size());\n        out.put("count", (long) specs.size());\n        out.put("أقصى", (long) max);\n        out.put("max", (long) max);\n        return out;\n    }\n\n    public static Object appShortcuts(Object... a) {\n        List<Object> out = new ArrayList<>();\n        if (Build.VERSION.SDK_INT >= 25) {\n            ShortcutManager manager = ctx().getSystemService(\n                    ShortcutManager.class);\n            if (manager != null) {\n                for (ShortcutInfo info : manager.getDynamicShortcuts()) {\n                    out.add(shortcutMap(info, "ديناميكي"));\n                }\n                for (ShortcutInfo info : manager.getManifestShortcuts()) {\n                    out.add(shortcutMap(info, "ثابت"));\n                }\n            }\n        }\n        return out;\n    }\n\n    private static Map<String, Object> shortcutMap(ShortcutInfo info,\n            String kind) {\n        return map("معرف", info.getId(), "id", info.getId(),\n                "عنوان", String.valueOf(info.getShortLabel()),\n                "title", String.valueOf(info.getShortLabel()),\n                "مفعل", info.isEnabled(), "enabled", info.isEnabled(),\n                "نوع", kind, "kind", kind,\n                "ترتيب", (long) info.getRank(),\n                "rank", (long) info.getRank());\n    }\n\n    public static Object clearShortcuts(Object... a) {\n        if (Build.VERSION.SDK_INT >= 25) {\n            ShortcutManager manager = ctx().getSystemService(\n                    ShortcutManager.class);\n            if (manager != null) manager.removeAllDynamicShortcuts();\n        }\n        return result(true, "cleared",\n                "اتمسحت الاختصارات الديناميكية (الثابتة من المانيفست "\n                + "مابتتمسحش وقت التشغيل)");\n    }\n\n    private static void captureShortcut(Intent intent) {\n        if (intent == null) return;\n        String id = intent.getStringExtra("sahl_shortcut");\n        if (id == null || id.isEmpty()) return;\n        Map<String, Object> info = map(\n                "معرف", id, "id", id,\n                "صفحة", str(intent.getStringExtra("sahl_shortcut_page")),\n                "page", str(intent.getStringExtra("sahl_shortcut_page")),\n                "بيانات", str(intent.getStringExtra("sahl_shortcut_data")),\n                "data", str(intent.getStringExtra("sahl_shortcut_data")));\n        if (shortcutCallback != null) deliver(shortcutCallback, info);\n        else pendingShortcut = info;\n    }\n\n    public static Object onShortcut(Object... a) {\n        shortcutCallback = callbackIn(a);\n        if (shortcutCallback == null) {\n            throw new RuntimeException("عند_اختصار مستنية دالة رد");\n        }\n        if (pendingShortcut != null) {\n            deliver(shortcutCallback, pendingShortcut);\n            pendingShortcut = null;\n        }\n        return true;\n    }\n\n    // ================= تقييم/تحديث/متجر =================\n    private static Class<?> playClass(String name) {\n        try { return Class.forName(name); }\n        catch (Throwable e) { return null; }\n    }\n\n    private static Map<String, Object> needsPlayCore(String library,\n            String dependency) {\n        Map<String, Object> out = result(false, "needs_play_core",\n                "محتاج مكتبة " + library + " مربوطة كتبعية Maven ("\n                + dependency + ") وتطبيق منشور على Play — مفيش نجاح "\n                + "متفبرك من غيرها");\n        out.put("مكتبة_موجودة", false);\n        out.put("library_present", false);\n        out.put("تبعية", dependency);\n        out.put("dependency", dependency);\n        return out;\n    }\n\n    /** بروكسي OnCompleteListener لمكتبات Play (مهام Task). */\n    private static Object taskListener(Class<?> listenerClass,\n            final java.util.function.Consumer<Object> handler) {\n        return Proxy.newProxyInstance(\n                SahlWave12Android.class.getClassLoader(),\n                new Class<?>[]{listenerClass},\n                (proxy, method, args) -> {\n                    if ("onComplete".equals(method.getName())\n                            && args != null && args.length == 1) {\n                        handler.accept(args[0]);\n                    }\n                    return null;\n                });\n    }\n\n    private static boolean taskSuccessful(Object task) {\n        try {\n            return Boolean.TRUE.equals(\n                    task.getClass().getMethod("isSuccessful")\n                            .invoke(task));\n        } catch (Exception e) { return false; }\n    }\n\n    private static Object taskResult(Object task) throws Exception {\n        return task.getClass().getMethod("getResult").invoke(task);\n    }\n\n    public static Object requestReview(Object... a) {\n        final Object fn = callbackIn(a);\n        Class<?> factory = playClass(\n                "com.google.android.play.core.review.ReviewManagerFactory");\n        if (factory == null) {\n            Map<String, Object> out = needsPlayCore("Play Review",\n                    "com.google.android.play:review");\n            out.put("بديل", "قيم_التطبيق()");\n            out.put("fallback", "rate_app()");\n            deliver(fn, out);\n            return out;\n        }\n        try {\n            Object manager = factory.getMethod("create", Context.class)\n                    .invoke(null, ctx());\n            Object task = manager.getClass()\n                    .getMethod("requestReviewFlow").invoke(manager);\n            Class<?> listener = Class.forName(\n                    "com.google.android.gms.tasks.OnCompleteListener");\n            Object proxy = taskListener(listener, completed -> {\n                if (!taskSuccessful(completed)) {\n                    deliver(fn, result(false, "review_unavailable",\n                            "Google ماوفرتش نافذة تقييم دلوقتي "\n                            + "(قرارها: حصص وسياسة عرض)"));\n                    return;\n                }\n                try {\n                    Object reviewInfo = taskResult(completed);\n                    Object launch = manager.getClass().getMethod(\n                            "launchReviewFlow", Activity.class,\n                            reviewInfo.getClass())\n                            .invoke(manager, act(), reviewInfo);\n                    Object done = taskListener(listener, finished ->\n                            deliver(fn, result(true, "flow_finished",\n                                    "خلصت نافذة التقييم — ظهورها "\n                                    + "وتقييم المستخدم مش معلومين "\n                                    + "للتطبيق (سياسة Google)")));\n                    launch.getClass().getMethod(\n                            "addOnCompleteListener", listener)\n                            .invoke(launch, done);\n                } catch (Exception e) {\n                    deliver(fn, result(false, "review_error",\n                            "فشل فتح نافذة التقييم: " + e.getMessage()));\n                }\n            });\n            task.getClass().getMethod("addOnCompleteListener", listener)\n                    .invoke(task, proxy);\n            return result(true, "requested",\n                    "اتطلبت نافذة التقييم — Google ممكن ماتظهرهاش");\n        } catch (Exception e) {\n            Map<String, Object> out = result(false, "review_error",\n                    "فشل طلب التقييم الداخلي: " + e.getMessage());\n            deliver(fn, out);\n            return out;\n        }\n    }\n\n    public static Object updateStatus(Object... a) {\n        final Object fn = callbackIn(a);\n        Class<?> factory = playClass(\n                "com.google.android.play.core.appupdate"\n                + ".AppUpdateManagerFactory");\n        if (factory == null) {\n            Map<String, Object> out = needsPlayCore("Play App Update",\n                    "com.google.android.play:app-update");\n            out.put("متاح", false); out.put("available", false);\n            deliver(fn, out);\n            return out;\n        }\n        try {\n            Object manager = factory.getMethod("create", Context.class)\n                    .invoke(null, ctx());\n            Object task = manager.getClass().getMethod("getAppUpdateInfo")\n                    .invoke(manager);\n            Class<?> listener = Class.forName(\n                    "com.google.android.gms.tasks.OnCompleteListener");\n            Object proxy = taskListener(listener, completed -> {\n                if (!taskSuccessful(completed)) {\n                    deliver(fn, result(false, "update_check_failed",\n                            "فحص التحديث فشل — التطبيق لازم يكون "\n                            + "منشور على Play بنفس التوقيع"));\n                    return;\n                }\n                try {\n                    Object info = taskResult(completed);\n                    int availability = (Integer) info.getClass()\n                            .getMethod("updateAvailability").invoke(info);\n                    int version = (Integer) info.getClass()\n                            .getMethod("availableVersionCode")\n                            .invoke(info);\n                    // 2 = UPDATE_AVAILABLE في Play Core\n                    Map<String, Object> out = result(true, "checked",\n                            availability == 2\n                                    ? "فيه تحديث متاح على Play"\n                                    : "مفيش تحديث متاح (أو مش منشور)");\n                    out.put("متاح", availability == 2);\n                    out.put("available", availability == 2);\n                    out.put("نسخة_متاحة", (long) version);\n                    out.put("available_version", (long) version);\n                    out.put("مكتبة_موجودة", true);\n                    out.put("library_present", true);\n                    deliver(fn, out);\n                } catch (Exception e) {\n                    deliver(fn, result(false, "update_error",\n                            "فشل قراءة حالة التحديث: " + e.getMessage()));\n                }\n            });\n            task.getClass().getMethod("addOnCompleteListener", listener)\n                    .invoke(task, proxy);\n            return result(true, "checking",\n                    "بيتفحص التحديث — النتيجة في دالة الرد");\n        } catch (Exception e) {\n            Map<String, Object> out = result(false, "update_error",\n                    "فشل فحص التحديث الداخلي: " + e.getMessage());\n            deliver(fn, out);\n            return out;\n        }\n    }\n\n    public static Object startUpdate(Object... a) {\n        String mode = "مرن";\n        for (Object arg : a) {\n            if (arg instanceof String) mode = (String) arg;\n        }\n        if (!Arrays.asList("مرن", "فوري", "flexible", "immediate")\n                .contains(mode)) {\n            throw new RuntimeException("نوع التحديث الداخلي «مرن» أو «فوري»");\n        }\n        final boolean immediate = mode.equals("فوري")\n                || mode.equals("immediate");\n        final Object fn = callbackIn(a);\n        Class<?> factory = playClass(\n                "com.google.android.play.core.appupdate"\n                + ".AppUpdateManagerFactory");\n        if (factory == null) {\n            Map<String, Object> out = needsPlayCore("Play App Update",\n                    "com.google.android.play:app-update");\n            deliver(fn, out);\n            return out;\n        }\n        try {\n            Object manager = factory.getMethod("create", Context.class)\n                    .invoke(null, ctx());\n            Object task = manager.getClass().getMethod("getAppUpdateInfo")\n                    .invoke(manager);\n            Class<?> listener = Class.forName(\n                    "com.google.android.gms.tasks.OnCompleteListener");\n            Object proxy = taskListener(listener, completed -> {\n                try {\n                    if (!taskSuccessful(completed)) {\n                        deliver(fn, result(false, "update_check_failed",\n                                "فحص التحديث فشل قبل البدء"));\n                        return;\n                    }\n                    Object info = taskResult(completed);\n                    int availability = (Integer) info.getClass()\n                            .getMethod("updateAvailability").invoke(info);\n                    if (availability != 2) {\n                        Map<String, Object> out = result(false,\n                                "no_update", "مفيش تحديث متاح للبدء");\n                        out.put("متاح", false);\n                        out.put("available", false);\n                        deliver(fn, out);\n                        return;\n                    }\n                    Class<?> optionsClass = Class.forName(\n                            "com.google.android.play.core.appupdate"\n                            + ".AppUpdateOptions");\n                    Object options = optionsClass.getMethod(\n                            "newBuilder", int.class)\n                            .invoke(null, immediate ? 1 : 0);\n                    options = options.getClass().getMethod("build")\n                            .invoke(options);\n                    manager.getClass().getMethod("startUpdateFlow",\n                            info.getClass(), Activity.class,\n                            optionsClass, int.class)\n                            .invoke(manager, info, act(), options,\n                                    REQ_UPDATE);\n                    deliver(fn, result(true, "started",\n                            immediate ? "بدأ التحديث الفوري"\n                                    : "بدأ التحديث المرن في الخلفية"));\n                } catch (Exception e) {\n                    deliver(fn, result(false, "update_error",\n                            "فشل بدء التحديث: " + e.getMessage()));\n                }\n            });\n            task.getClass().getMethod("addOnCompleteListener", listener)\n                    .invoke(task, proxy);\n            return result(true, "starting",\n                    "بيبدأ التحديث — النتيجة في دالة الرد");\n        } catch (Exception e) {\n            Map<String, Object> out = result(false, "update_error",\n                    "فشل بدء التحديث الداخلي: " + e.getMessage());\n            deliver(fn, out);\n            return out;\n        }\n    }\n\n    public static Object rateApp(Object... a) {\n        String pkg = a.length > 0 && a[0] instanceof String\n                ? (String) a[0] : ctx().getPackageName();\n        if (!pkg.matches("[a-z][a-z0-9_]*(\\\\.[a-z][a-z0-9_]*)+")) {\n            throw new RuntimeException("اسم حزمة مش سليم: " + pkg);\n        }\n        Intent market = new Intent(Intent.ACTION_VIEW,\n                Uri.parse("market://details?id=" + pkg));\n        market.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);\n        try {\n            act().startActivity(market);\n            return result(true, "store_opened", "اتفتحت صفحة المتجر");\n        } catch (android.content.ActivityNotFoundException e) {\n            Intent web = new Intent(Intent.ACTION_VIEW, Uri.parse(\n                    "https://play.google.com/store/apps/details?id="\n                    + pkg));\n            startIntent(web, "صفحة المتجر");\n            return result(true, "store_web_opened",\n                    "مفيش تطبيق Play — اتفتحت صفحة المتجر في المتصفح");\n        }\n    }\n\n    // ================= حافظة بسجل =================\n    private static SharedPreferences prefs() {\n        return ctx().getSharedPreferences(PREFS, Context.MODE_PRIVATE);\n    }\n\n    private static List<Map<String, Object>> readClipHistory() {\n        List<Map<String, Object>> out = new ArrayList<>();\n        try {\n            JSONArray array = new JSONArray(\n                    prefs().getString("clip_history", "[]"));\n            for (int i = 0; i < array.length(); i++) {\n                JSONObject item = array.optJSONObject(i);\n                if (item != null) {\n                    out.add(map("نص", item.optString("text"),\n                            "text", item.optString("text"),\n                            "عنوان", item.optString("label"),\n                            "label", item.optString("label"),\n                            "وقت", item.optLong("time") / 1000.0,\n                            "time", item.optLong("time") / 1000.0));\n                }\n            }\n        } catch (Exception ignored) {}\n        return out;\n    }\n\n    private static void recordClip(String text, String label) {\n        if (text == null || text.isEmpty()) return;\n        List<Map<String, Object>> history = readClipHistory();\n        history.removeIf(e -> text.equals(e.get("text")));\n        history.add(0, map("نص", text, "text", text,\n                "عنوان", label, "label", label,\n                "وقت", System.currentTimeMillis() / 1000.0,\n                "time", System.currentTimeMillis() / 1000.0));\n        while (history.size() > MAX_CLIP) {\n            history.remove(history.size() - 1);\n        }\n        try {\n            JSONArray array = new JSONArray();\n            for (Map<String, Object> e : history) {\n                array.put(new JSONObject()\n                        .put("text", e.get("text"))\n                        .put("label", e.get("label"))\n                        .put("time", (long) (num(e.get("time"), 0)\n                                * 1000)));\n            }\n            prefs().edit().putString("clip_history", array.toString())\n                    .apply();\n        } catch (Exception ignored) {}\n    }\n\n    private static void ensureClipboardListener() {\n        if (clipboardListening) return;\n        clipboardListening = true;\n        ClipboardManager manager = (ClipboardManager) ctx()\n                .getSystemService(Context.CLIPBOARD_SERVICE);\n        if (manager == null) return;\n        manager.addPrimaryClipChangedListener(() -> {\n            // أندرويد 10+: المستمع بيشتغل والتطبيق في المقدمة بس\n            try {\n                ClipData clip = manager.getPrimaryClip();\n                if (clip != null && clip.getItemCount() > 0) {\n                    CharSequence text = clip.getItemAt(0)\n                            .coerceToText(ctx());\n                    if (text != null && text.length() > 0) {\n                        recordClip(text.toString(), "");\n                        deliver(clipboardCallback, text.toString());\n                    }\n                }\n            } catch (Throwable ignored) {}\n        });\n    }\n\n    public static Object copyWithHistory(Object... a) {\n        String text = needText(a.length > 0 ? a[0] : null,\n                "نص النسخ", 20000);\n        String label = a.length > 1 ? str(a[1]) : "";\n        ClipboardManager manager = (ClipboardManager) ctx()\n                .getSystemService(Context.CLIPBOARD_SERVICE);\n        if (manager == null) {\n            throw new RuntimeException("مفيش خدمة حافظة على الجهاز");\n        }\n        ensureClipboardListener();\n        manager.setPrimaryClip(ClipData.newPlainText(\n                label.isEmpty() ? "سهل" : label, text));\n        recordClip(text, label);\n        return result(true, "copied", "اتنسخ واتسجل في سجل حافظة التطبيق");\n    }\n\n    public static Object clipboardHistory(Object... a) {\n        int limit = a.length > 0 ? (int) num(a[0], MAX_CLIP) : MAX_CLIP;\n        List<Map<String, Object>> history = readClipHistory();\n        List<Object> out = new ArrayList<>();\n        for (int i = 0; i < Math.min(history.size(),\n                Math.max(0, limit)); i++) {\n            out.add(history.get(i));\n        }\n        return out;\n    }\n\n    public static Object clearClipboardHistory(Object... a) {\n        prefs().edit().remove("clip_history").apply();\n        return result(true, "cleared",\n                "اتمسح سجل حافظة التطبيق (حافظة النظام نفسها زي ما هي)");\n    }\n\n    public static Object onClipboardChange(Object... a) {\n        clipboardCallback = callbackIn(a);\n        if (clipboardCallback == null) {\n            throw new RuntimeException("عند_تغير_الحافظة مستنية دالة رد");\n        }\n        ensureClipboardListener();\n        return true;\n    }\n\n    // ================= قنوات إشعارات =================\n    private static NotificationManager notificationManager() {\n        return (NotificationManager) ctx().getSystemService(\n                Context.NOTIFICATION_SERVICE);\n    }\n\n    private static int parseImportance(Object raw) {\n        if (raw instanceof Number) {\n            int value = ((Number) raw).intValue();\n            if (value < 0 || value > 5) {\n                throw new RuntimeException(\n                        "أهمية قناة الإشعارات من 0 لـ 5");\n            }\n            return value;\n        }\n        switch (str(raw)) {\n            case "صامتة": case "min": return 1;\n            case "منخفضة": case "low": return 2;\n            case "عالية": case "high": return 4;\n            case "قصوى": case "max": return 5;\n            case "معدومة": case "none": return 0;\n            case "": case "افتراضية": case "default": return 3;\n            default:\n                throw new RuntimeException("أهمية قناة مش معروفة «"\n                        + str(raw) + "» — صامتة، منخفضة، افتراضية، "\n                        + "عالية، قصوى");\n        }\n    }\n\n    public static Object createChannel(Object... a) {\n        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);\n        String id;\n        String name;\n        Map<String, Object> o;\n        if (!spec.isEmpty() && opt(spec, "معرف", "id") != null) {\n            id = str(opt(spec, "معرف", "id"));\n            name = str(opt(spec, "اسم", "name", "عنوان", "title"));\n            o = spec;\n        } else {\n            id = str(a.length > 0 ? a[0] : null);\n            name = a.length > 1 && a[1] instanceof String\n                    ? (String) a[1] : "";\n            o = opts(a.length > 2 ? a[2] : null);\n        }\n        if (!id.matches("[A-Za-z0-9][A-Za-z0-9._-]{0,63}")) {\n            throw new RuntimeException(\n                    "معرف قناة الإشعارات مش سليم «" + id + "»");\n        }\n        if (name.isEmpty()) name = id;\n        int importance = parseImportance(\n                opt(o, "أهمية", "اهميه", "importance"));\n        if (Build.VERSION.SDK_INT < 26) {\n            return result(false, "unsupported_android",\n                    "قنوات الإشعارات من أندرويد 8+ — قبل كده الإشعار "\n                    + "بيشتغل من غير قناة");\n        }\n        NotificationManager manager = notificationManager();\n        NotificationChannel existing = manager.getNotificationChannel(id);\n        NotificationChannel channel = new NotificationChannel(\n                id, name, importance);\n        String description = str(opt(o, "وصف", "description"));\n        if (!description.isEmpty()) channel.setDescription(description);\n        channel.enableVibration(bool(opt(o, "اهتزاز", "vibration"), true));\n        channel.setShowBadge(bool(opt(o, "شارة", "badge"), true));\n        if (!bool(opt(o, "صوت", "sound"), true)) {\n            channel.setSound(null, null);\n        }\n        manager.createNotificationChannel(channel);\n        NotificationChannel saved = manager.getNotificationChannel(id);\n        Map<String, Object> out = channelMap(saved);\n        out.put("ناجح", true); out.put("ok", true);\n        out.put("ملحوظة", existing == null\n                ? "اتعملت القناة"\n                : "القناة موجودة — أندرويد بيحدث الاسم والوصف بس، "\n                  + "الأهمية والصوت قرار المستخدم بعد الإنشاء");\n        return out;\n    }\n\n    private static Map<String, Object> channelMap(\n            NotificationChannel channel) {\n        if (channel == null) return map();\n        return map("معرف", channel.getId(), "id", channel.getId(),\n                "اسم", String.valueOf(channel.getName()),\n                "name", String.valueOf(channel.getName()),\n                "وصف", str(channel.getDescription()),\n                "description", str(channel.getDescription()),\n                "أهمية", (long) channel.getImportance(),\n                "importance", (long) channel.getImportance(),\n                "اهتزاز", channel.shouldVibrate(),\n                "vibration", channel.shouldVibrate(),\n                "شارة", channel.canShowBadge(),\n                "badge", channel.canShowBadge());\n    }\n\n    public static Object listChannels(Object... a) {\n        List<Object> out = new ArrayList<>();\n        if (Build.VERSION.SDK_INT >= 26) {\n            for (NotificationChannel channel\n                    : notificationManager().getNotificationChannels()) {\n                out.add(channelMap(channel));\n            }\n        }\n        return out;\n    }\n\n    public static Object deleteChannel(Object... a) {\n        String id = needText(a.length > 0 ? a[0] : null,\n                "معرف قناة الإشعارات", 64);\n        if (Build.VERSION.SDK_INT >= 26) {\n            notificationManager().deleteNotificationChannel(id);\n        }\n        return result(true, "deleted",\n                "اتمسحت القناة (لو اتعملت بنفس المعرف تاني أندرويد "\n                + "بيرجع إعدادات المستخدم القديمة)");\n    }\n\n    public static Object notificationsEnabled(Object... a) {\n        NotificationManager manager = notificationManager();\n        boolean enabled = manager != null\n                && manager.areNotificationsEnabled();\n        int importance = -1;\n        if (Build.VERSION.SDK_INT >= 24 && manager != null) {\n            importance = manager.getImportance();\n        }\n        return map("مفعلة", enabled, "enabled", enabled,\n                "أهمية_التطبيق", (long) importance,\n                "app_importance", (long) importance,\n                "ملحوظة", enabled ? "الإشعارات مفعلة للتطبيق"\n                        : "الإشعارات مقفولة — افتح اعدادات_الاشعارات()");\n    }\n\n    public static Object openNotificationSettings(Object... a) {\n        String channel = a.length > 0 ? str(a[0]) : "";\n        Intent intent;\n        if (!channel.isEmpty()\n                && Build.VERSION.SDK_INT >= 26) {\n            intent = new Intent(Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS)\n                    .putExtra(Settings.EXTRA_APP_PACKAGE,\n                            ctx().getPackageName())\n                    .putExtra(Settings.EXTRA_CHANNEL_ID, channel);\n        } else {\n            intent = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)\n                    .putExtra(Settings.EXTRA_APP_PACKAGE,\n                            ctx().getPackageName());\n        }\n        startIntent(intent, "إعدادات الإشعارات");\n        return result(true, "opened", "اتفتحت إعدادات إشعارات التطبيق");\n    }\n\n    // ================= منبه دقيق / بطارية =================\n    public static Object exactAlarmAllowed(Object... a) {\n        boolean allowed = true;\n        String note = "قبل أندرويد 12 المنبه الدقيق مسموح من غير إذن خاص";\n        if (Build.VERSION.SDK_INT >= 31) {\n            AlarmManager manager = (AlarmManager) ctx()\n                    .getSystemService(Context.ALARM_SERVICE);\n            allowed = manager != null && manager.canScheduleExactAlarms();\n            note = allowed ? "إذن المنبه الدقيق ممنوح"\n                    : "إذن المنبه الدقيق مش ممنوح — اطلب_منبه_دقيق() "\n                      + "بيفتح شاشة الإذن (أندرويد 12+)";\n        }\n        return map("مسموح", allowed, "allowed", allowed,\n                "ملحوظة", note, "note", note);\n    }\n\n    public static Object requestExactAlarm(Object... a) {\n        if (Build.VERSION.SDK_INT < 31) {\n            return result(true, "not_needed",\n                    "قبل أندرويد 12 مفيش إذن منبه دقيق خاص");\n        }\n        Intent intent = new Intent(\n                Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM,\n                Uri.parse("package:" + ctx().getPackageName()));\n        startIntent(intent, "إذن المنبه الدقيق");\n        return result(true, "settings_opened",\n                "اتفتحت شاشة إذن المنبه الدقيق — القرار للمستخدم، "\n                + "افحص منبه_دقيق_مسموح() بعد الرجوع");\n    }\n\n    public static Object batteryOptimization(Object... a) {\n        PowerManager manager = (PowerManager) ctx().getSystemService(\n                Context.POWER_SERVICE);\n        boolean exempt = manager != null && manager\n                .isIgnoringBatteryOptimizations(ctx().getPackageName());\n        boolean powerSave = manager != null && manager.isPowerSaveMode();\n        return map("مستثنى", exempt, "exempt", exempt,\n                "تحسين_مفعل", !exempt, "optimized", !exempt,\n                "وضع_توفير", powerSave, "power_save", powerSave,\n                "ملحوظة", exempt\n                        ? "التطبيق مستثنى من تحسين البطارية"\n                        : "تحسين البطارية شغال على التطبيق وممكن يأخر "\n                          + "العمل الخلفي");\n    }\n\n    public static Object requestBatteryExemption(Object... a) {\n        Intent intent = new Intent(\n                Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,\n                Uri.parse("package:" + ctx().getPackageName()));\n        startIntent(intent, "استثناء تحسين البطارية");\n        return result(true, "settings_opened",\n                "اتفتحت شاشة الاستثناء — القرار للمستخدم، وGoogle "\n                + "Play بيراجع مبرر الاستثناء ده بصرامة");\n    }\n\n    // ================= جهاز: شبكة/تخزين/حرارة/ذاكرة =================\n    public static Object networkInfo(Object... a) {\n        ConnectivityManager manager = (ConnectivityManager) ctx()\n                .getSystemService(Context.CONNECTIVITY_SERVICE);\n        boolean metered = manager != null\n                && manager.isActiveNetworkMetered();\n        String type = "غير_متصل";\n        String typeEn = "none";\n        boolean connected = false;\n        boolean validated = false;\n        boolean vpn = false;\n        long downKbps = 0;\n        long upKbps = 0;\n        if (manager != null && Build.VERSION.SDK_INT >= 23) {\n            Network network = manager.getActiveNetwork();\n            NetworkCapabilities caps = network == null ? null\n                    : manager.getNetworkCapabilities(network);\n            if (caps != null) {\n                connected = caps.hasCapability(\n                        NetworkCapabilities.NET_CAPABILITY_INTERNET);\n                validated = caps.hasCapability(\n                        NetworkCapabilities.NET_CAPABILITY_VALIDATED);\n                vpn = caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN);\n                downKbps = caps.getLinkDownstreamBandwidthKbps();\n                upKbps = caps.getLinkUpstreamBandwidthKbps();\n                if (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) {\n                    type = "واي_فاي"; typeEn = "wifi";\n                } else if (caps.hasTransport(\n                        NetworkCapabilities.TRANSPORT_CELLULAR)) {\n                    type = "بيانات_هاتف"; typeEn = "cellular";\n                } else if (caps.hasTransport(\n                        NetworkCapabilities.TRANSPORT_ETHERNET)) {\n                    type = "سلكي"; typeEn = "ethernet";\n                } else if (vpn) {\n                    type = "في_بي_ان"; typeEn = "vpn";\n                } else {\n                    type = "أخرى"; typeEn = "other";\n                }\n            }\n        }\n        return map("متصل", connected, "connected", connected,\n                "نوع", type, "type", typeEn,\n                "مقاسة", metered, "metered", metered,\n                "موثقة", validated, "validated", validated,\n                "في_بي_ان", vpn, "vpn", vpn,\n                "تنزيل_كيلوبت", downKbps, "downstream_kbps", downKbps,\n                "رفع_كيلوبت", upKbps, "upstream_kbps", upKbps,\n                "ملحوظة", "السرعات تقدير رابط النظام مش قياس فعلي، "\n                        + "و«مقاسة» يعني الشبكة محسوبة على الباقة");\n    }\n\n    private static long dirSize(File dir, int depth) {\n        if (dir == null || depth > 6 || !dir.exists()) return 0;\n        if (dir.isFile()) return dir.length();\n        long total = 0;\n        File[] children = dir.listFiles();\n        if (children != null) {\n            for (File child : children) total += dirSize(child, depth + 1);\n        }\n        return total;\n    }\n\n    public static Object storageStats(Object... a) {\n        File internal = Environment.getDataDirectory();\n        StatFs stat = new StatFs(internal.getPath());\n        long total = stat.getTotalBytes();\n        long free = stat.getAvailableBytes();\n        long appFiles = dirSize(ctx().getFilesDir(), 0)\n                + dirSize(ctx().getCacheDir(), 0);\n        File external = ctx().getExternalFilesDir(null);\n        long externalFree = 0;\n        if (external != null) {\n            try {\n                externalFree = new StatFs(external.getPath())\n                        .getAvailableBytes();\n            } catch (Exception ignored) {}\n        }\n        return map("كلي", total, "total_bytes", total,\n                "متاح", free, "free_bytes", free,\n                "مستخدم", total - free, "used_bytes", total - free,\n                "نسبة_المتاح", total == 0 ? 0.0\n                        : Math.round(free * 1000.0 / total) / 10.0,\n                "free_percent", total == 0 ? 0.0\n                        : Math.round(free * 1000.0 / total) / 10.0,\n                "حجم_التطبيق", appFiles, "app_bytes", appFiles,\n                "خارجي_متاح", externalFree,\n                "external_free_bytes", externalFree);\n    }\n\n    public static Object thermalStatus(Object... a) {\n        int level = -1;\n        String status = "غير_معروفة";\n        String statusEn = "unknown";\n        if (Build.VERSION.SDK_INT >= 29) {\n            PowerManager manager = (PowerManager) ctx()\n                    .getSystemService(Context.POWER_SERVICE);\n            if (manager != null) {\n                level = manager.getCurrentThermalStatus();\n                String[] ar = {"طبيعية", "خفيفة", "متوسطة", "شديدة",\n                        "حرجة", "طوارئ", "إغلاق"};\n                String[] en = {"none", "light", "moderate", "severe",\n                        "critical", "emergency", "shutdown"};\n                if (level >= 0 && level < ar.length) {\n                    status = ar[level];\n                    statusEn = en[level];\n                }\n            }\n        }\n        return map("حالة", status, "status", statusEn,\n                "مستوى", (long) level, "level", (long) level,\n                "ملحوظة", level < 0\n                        ? "حالة الحرارة من أندرويد 10+ بس"\n                        : "مستوى اختناق حراري من النظام (0 طبيعي)");\n    }\n\n    public static Object memoryStatus(Object... a) {\n        android.app.ActivityManager manager =\n                (android.app.ActivityManager) ctx().getSystemService(\n                        Context.ACTIVITY_SERVICE);\n        android.app.ActivityManager.MemoryInfo info =\n                new android.app.ActivityManager.MemoryInfo();\n        if (manager != null) manager.getMemoryInfo(info);\n        Runtime runtime = Runtime.getRuntime();\n        long heapUsed = runtime.totalMemory() - runtime.freeMemory();\n        return map("كلي", info.totalMem, "total_bytes", info.totalMem,\n                "متاح", info.availMem, "available_bytes", info.availMem,\n                "منخفضة", info.lowMemory, "low_memory", info.lowMemory,\n                "حد_الانخفاض", info.threshold,\n                "low_threshold_bytes", info.threshold,\n                "كومة_التطبيق", heapUsed, "app_heap_bytes", heapUsed,\n                "أقصى_كومة", runtime.maxMemory(),\n                "max_heap_bytes", runtime.maxMemory());\n    }\n\n    public static Object deviceInfo(Object... a) {\n        String versionName = "";\n        long versionCode = 0;\n        try {\n            PackageInfo info = ctx().getPackageManager()\n                    .getPackageInfo(ctx().getPackageName(), 0);\n            versionName = str(info.versionName);\n            versionCode = Build.VERSION.SDK_INT >= 28\n                    ? info.getLongVersionCode() : info.versionCode;\n        } catch (Exception ignored) {}\n        return map("موديل", Build.MODEL, "model", Build.MODEL,\n                "شركة", Build.MANUFACTURER,\n                "manufacturer", Build.MANUFACTURER,\n                "أندرويد", Build.VERSION.RELEASE,\n                "android_version", Build.VERSION.RELEASE,\n                "مستوى_واجهة", (long) Build.VERSION.SDK_INT,\n                "sdk", (long) Build.VERSION.SDK_INT,\n                "حزمة", ctx().getPackageName(),\n                "package", ctx().getPackageName(),\n                "نسخة_التطبيق", versionName,\n                "app_version", versionName,\n                "رقم_النسخة", versionCode,\n                "version_code", versionCode);\n    }\n\n    // ================= نافذة =================\n    public static Object windowBrightness(Object... a) {\n        float window = act().getWindow().getAttributes().screenBrightness;\n        int system = -1;\n        try {\n            system = Settings.System.getInt(ctx().getContentResolver(),\n                    Settings.System.SCREEN_BRIGHTNESS);\n        } catch (Exception ignored) {}\n        return map("سطوع", (double) window, "brightness", (double) window,\n                "نظام", window < 0, "system", window < 0,\n                "سطوع_النظام", (long) system,\n                "system_brightness_255", (long) system,\n                "ملحوظة", "سطوع النافذة -1 يعني ماشي على سطوع النظام؛ "\n                        + "سطوع النظام بيتقرا بس ومابيتكتبش من هنا");\n    }\n\n    public static Object setWindowBrightness(Object... a) {\n        Object raw = a.length > 0 ? a[0] : null;\n        float value;\n        if (raw instanceof String\n                && Arrays.asList("نظام", "system", "تلقائي", "auto")\n                        .contains(raw)) {\n            value = -1f;\n        } else {\n            double number = num(raw, -99);\n            if (number > 1 && number <= 100) number /= 100.0;\n            if (number < 0.01 || number > 1.0) {\n                throw new RuntimeException("سطوع النافذة من 0.01 لـ 1 "\n                        + "أو نسبة 1–100 أو «نظام»، جاله " + raw);\n            }\n            value = (float) number;\n        }\n        final float applied = value;\n        onMain(() -> {\n            Window window = act().getWindow();\n            WindowManager.LayoutParams params = window.getAttributes();\n            params.screenBrightness = applied;\n            window.setAttributes(params);\n        });\n        return map("سطوع", (double) applied,\n                "brightness", (double) applied,\n                "نظام", applied < 0, "system", applied < 0);\n    }\n\n    public static Object keepScreenOn(Object... a) {\n        boolean on = bool(a.length > 0 ? a[0] : null, true);\n        onMain(() -> {\n            if (on) {\n                act().getWindow().addFlags(\n                        WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);\n            } else {\n                act().getWindow().clearFlags(\n                        WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);\n            }\n        });\n        return map("ناجح", true, "ok", true, "مضاءة", on, "on", on,\n                "ملحوظة", "الشاشة بتفضل مضاءة طول ما النافذة ظاهرة "\n                        + "بس — اقفلها لما ماتحتاجهاش عشان البطارية");\n    }\n\n    public static Object setFullscreen(Object... a) {\n        boolean on = bool(a.length > 0 ? a[0] : null, true);\n        onMain(() -> {\n            Window window = act().getWindow();\n            if (Build.VERSION.SDK_INT >= 30) {\n                WindowInsetsController controller =\n                        window.getInsetsController();\n                if (controller != null) {\n                    if (on) {\n                        controller.setSystemBarsBehavior(\n                                WindowInsetsController\n                                        .BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);\n                        controller.hide(WindowInsets.Type.systemBars());\n                    } else {\n                        controller.show(WindowInsets.Type.systemBars());\n                    }\n                    return;\n                }\n            }\n            View decor = window.getDecorView();\n            decor.setSystemUiVisibility(on\n                    ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY\n                            | View.SYSTEM_UI_FLAG_FULLSCREEN\n                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION\n                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN\n                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION\n                            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE\n                    : View.SYSTEM_UI_FLAG_VISIBLE);\n        });\n        return map("ناجح", true, "ok", true, "ملء_الشاشة", on,\n                "fullscreen", on);\n    }\n\n    public static Object lockOrientation(Object... a) {\n        String raw = str(a.length > 0 ? a[0] : null);\n        int orientation;\n        String canonical;\n        switch (raw) {\n            case "عمودي": case "portrait":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_PORTRAIT;\n                canonical = "portrait"; break;\n            case "أفقي": case "landscape":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE;\n                canonical = "landscape"; break;\n            case "عمودي_معكوس": case "reverse_portrait":\n                orientation =\n                        ActivityInfo.SCREEN_ORIENTATION_REVERSE_PORTRAIT;\n                canonical = "reverse_portrait"; break;\n            case "أفقي_معكوس": case "reverse_landscape":\n                orientation =\n                        ActivityInfo.SCREEN_ORIENTATION_REVERSE_LANDSCAPE;\n                canonical = "reverse_landscape"; break;\n            case "حساس": case "sensor":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR;\n                canonical = "sensor"; break;\n            case "كامل": case "full_sensor":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR;\n                canonical = "full_sensor"; break;\n            case "مقفل": case "locked":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_LOCKED;\n                canonical = "locked"; break;\n            case "حر": case "unspecified":\n                orientation = ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED;\n                canonical = "unspecified"; break;\n            default:\n                throw new RuntimeException("اتجاه مش معروف «" + raw\n                        + "» — عمودي، أفقي، عمودي_معكوس، أفقي_معكوس، "\n                        + "حساس، كامل، حر، مقفل");\n        }\n        onMain(() -> act().setRequestedOrientation(orientation));\n        return map("ناجح", true, "ok", true, "اتجاه", canonical,\n                "orientation", canonical);\n    }\n\n    // ================= اهتزاز =================\n    private static Vibrator vibrator() {\n        if (Build.VERSION.SDK_INT >= 31) {\n            VibratorManager manager = (VibratorManager) ctx()\n                    .getSystemService(Context.VIBRATOR_MANAGER_SERVICE);\n            return manager == null ? null : manager.getDefaultVibrator();\n        }\n        return (Vibrator) ctx().getSystemService(Context.VIBRATOR_SERVICE);\n    }\n\n    private static long[] parseHaptic(Object raw) {\n        Map<String, long[]> presets = new LinkedHashMap<>();\n        presets.put("نقرة", new long[]{0, 30});\n        presets.put("click", new long[]{0, 30});\n        presets.put("نقرتين", new long[]{0, 30, 80, 30});\n        presets.put("double_click", new long[]{0, 30, 80, 30});\n        presets.put("نجاح", new long[]{0, 40, 90, 60});\n        presets.put("success", new long[]{0, 40, 90, 60});\n        presets.put("تنبيه", new long[]{0, 120, 100, 120});\n        presets.put("warning", new long[]{0, 120, 100, 120});\n        presets.put("خطأ", new long[]{0, 200, 80, 200, 80, 200});\n        presets.put("error", new long[]{0, 200, 80, 200, 80, 200});\n        presets.put("طويل", new long[]{0, 400});\n        presets.put("long", new long[]{0, 400});\n        if (raw instanceof String) {\n            long[] preset = presets.get(raw);\n            if (preset == null) {\n                throw new RuntimeException("نمط اهتزاز مش معروف «" + raw\n                        + "» — نقرة، نقرتين، نجاح، تنبيه، خطأ، طويل، "\n                        + "أو قائمة أزمنة");\n            }\n            return preset.clone();\n        }\n        List<Object> items = raw instanceof Number\n                ? Collections.<Object>singletonList(raw) : list(raw);\n        if (raw instanceof Number) {\n            items = Arrays.<Object>asList(0, raw);\n        }\n        if (items.isEmpty() || items.size() > 32) {\n            throw new RuntimeException(\n                    "نمط الاهتزاز قائمة أزمنة لحد 32 قيمة");\n        }\n        long[] timings = new long[items.size()];\n        long total = 0;\n        for (int i = 0; i < items.size(); i++) {\n            double value = num(items.get(i), -1);\n            if (value < 0 || value > 5000) {\n                throw new RuntimeException("زمن اهتزاز من 0 لـ 5000 "\n                        + "ملي ثانية، جاله " + items.get(i));\n            }\n            timings[i] = (long) value;\n            total += timings[i];\n        }\n        if (total > 10000) {\n            throw new RuntimeException("نمط الاهتزاز كله أطول من 10 ثواني");\n        }\n        return timings;\n    }\n\n    public static Object hapticPattern(Object... a) {\n        long[] timings = parseHaptic(a.length > 0 ? a[0] : null);\n        int amplitude = a.length > 1\n                ? (int) num(a[1], VibrationEffect.DEFAULT_AMPLITUDE)\n                : VibrationEffect.DEFAULT_AMPLITUDE;\n        if (amplitude != VibrationEffect.DEFAULT_AMPLITUDE\n                && (amplitude < 1 || amplitude > 255)) {\n            throw new RuntimeException("قوة الاهتزاز من 1 لـ 255");\n        }\n        Vibrator vibrator = vibrator();\n        if (vibrator == null || !vibrator.hasVibrator()) {\n            return result(false, "no_vibrator",\n                    "الجهاز مفيهوش محرك اهتزاز");\n        }\n        if (Build.VERSION.SDK_INT >= 26) {\n            int[] amplitudes = new int[timings.length];\n            for (int i = 0; i < timings.length; i++) {\n                amplitudes[i] = i % 2 == 1 ? amplitude : 0;\n            }\n            vibrator.vibrate(VibrationEffect.createWaveform(\n                    timings, amplitudes, -1));\n        } else {\n            vibrator.vibrate(timings, -1);\n        }\n        List<Object> shown = new ArrayList<>();\n        for (long t : timings) shown.add(t);\n        Map<String, Object> out = result(true, "vibrated",\n                "اتنفذ نمط الاهتزاز");\n        out.put("أزمنة", shown);\n        out.put("timings", shown);\n        return out;\n    }\n\n    public static Object cancelHaptics(Object... a) {\n        Vibrator vibrator = vibrator();\n        if (vibrator != null) vibrator.cancel();\n        return result(true, "canceled", "وقف الاهتزاز");\n    }\n\n    // ================= تنبيهات ورسائل سفلية بالدور =================\n    private static final ArrayDeque<Map<String, Object>> TOAST_QUEUE =\n            new ArrayDeque<>();\n    private static boolean toastShowing;\n    private static final ArrayDeque<Map<String, Object>> SNACK_QUEUE =\n            new ArrayDeque<>();\n    private static View snackView;\n\n    public static Object queuedToast(Object... a) {\n        String text = needText(a.length > 0 ? a[0] : null,\n                "نص التنبيه", 300);\n        boolean isLong = a.length > 1\n                && ("طويل".equals(str(a[1])) || "long".equals(str(a[1]))\n                        || bool(a[1], false) && a[1] instanceof Boolean);\n        synchronized (TOAST_QUEUE) {\n            TOAST_QUEUE.add(map("text", text, "long", isLong));\n        }\n        onMain(SahlWave12Android::drainToasts);\n        int queued;\n        synchronized (TOAST_QUEUE) { queued = TOAST_QUEUE.size(); }\n        return map("ناجح", true, "ok", true, "في_الطابور", (long) queued,\n                "queued", (long) queued);\n    }\n\n    private static void drainToasts() {\n        Map<String, Object> next;\n        synchronized (TOAST_QUEUE) {\n            if (toastShowing) return;\n            next = TOAST_QUEUE.poll();\n            if (next == null) return;\n            toastShowing = true;\n        }\n        boolean isLong = bool(next.get("long"), false);\n        Toast.makeText(ctx(), str(next.get("text")),\n                isLong ? Toast.LENGTH_LONG : Toast.LENGTH_SHORT).show();\n        MAIN.postDelayed(() -> {\n            synchronized (TOAST_QUEUE) { toastShowing = false; }\n            drainToasts();\n        }, isLong ? 3500 : 2000);\n    }\n\n    public static Object showSnackbar(Object... a) {\n        String text = needText(a.length > 0 ? a[0] : null,\n                "نص الرسالة السفلية", 300);\n        String action = "";\n        Object fn = null;\n        Map<String, Object> o = new LinkedHashMap<>();\n        for (int i = 1; i < a.length; i++) {\n            if (a[i] instanceof String) action = (String) a[i];\n            else if (a[i] instanceof SahlRT.SahlFn) fn = a[i];\n            else if (a[i] instanceof Map) o = opts(a[i]);\n        }\n        if (action.isEmpty()) {\n            action = str(opt(o, "اجراء", "إجراء", "action"));\n        }\n        long seconds = (long) num(opt(o, "ثواني", "seconds"), 4);\n        if (seconds < 1 || seconds > 30) {\n            throw new RuntimeException("مدة الرسالة السفلية من 1 لـ 30 ثانية");\n        }\n        Map<String, Object> item = map("text", text, "action", action,\n                "fn", fn, "seconds", seconds);\n        synchronized (SNACK_QUEUE) { SNACK_QUEUE.add(item); }\n        onMain(SahlWave12Android::drainSnacks);\n        int queued;\n        synchronized (SNACK_QUEUE) { queued = SNACK_QUEUE.size(); }\n        return map("ناجح", true, "ok", true, "في_الطابور", (long) queued,\n                "queued", (long) queued);\n    }\n\n    private static int dp(int value) {\n        return Math.round(value * ctx().getResources()\n                .getDisplayMetrics().density);\n    }\n\n    private static GradientDrawable rounded(int color, int radiusDp) {\n        GradientDrawable drawable = new GradientDrawable();\n        drawable.setColor(color);\n        drawable.setCornerRadius(dp(radiusDp));\n        return drawable;\n    }\n\n    private static void drainSnacks() {\n        if (snackView != null) return;\n        Map<String, Object> next;\n        synchronized (SNACK_QUEUE) {\n            next = SNACK_QUEUE.poll();\n            if (next == null) return;\n        }\n        Activity act = act();\n        LinearLayout bar = new LinearLayout(act);\n        bar.setOrientation(LinearLayout.HORIZONTAL);\n        bar.setGravity(Gravity.CENTER_VERTICAL);\n        bar.setPadding(dp(16), dp(10), dp(10), dp(10));\n        bar.setBackground(rounded(Color.rgb(38, 50, 46), 16));\n        bar.setElevation(dp(6));\n        TextView label = new TextView(act);\n        label.setText(str(next.get("text")));\n        label.setTextColor(Color.WHITE);\n        label.setTextSize(14);\n        bar.addView(label, new LinearLayout.LayoutParams(0,\n                ViewGroup.LayoutParams.WRAP_CONTENT, 1f));\n        String action = str(next.get("action"));\n        final Object fn = next.get("fn");\n        if (!action.isEmpty()) {\n            Button button = new Button(act);\n            button.setText(action);\n            button.setTextColor(Color.rgb(168, 216, 196));\n            button.setBackgroundColor(Color.TRANSPARENT);\n            button.setOnClickListener(v -> {\n                dismissSnack();\n                deliver(fn, map("اجراء", action, "action", action,\n                        "نص", str(next.get("text")),\n                        "text", str(next.get("text"))));\n            });\n            bar.addView(button);\n        }\n        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(\n                ViewGroup.LayoutParams.MATCH_PARENT,\n                ViewGroup.LayoutParams.WRAP_CONTENT,\n                Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);\n        params.setMargins(dp(14), 0, dp(14), dp(22));\n        ViewGroup decor = (ViewGroup) act.getWindow().getDecorView();\n        decor.addView(bar, params);\n        snackView = bar;\n        bar.setAlpha(0f);\n        bar.setTranslationY(dp(24));\n        bar.animate().alpha(1f).translationY(0).setDuration(220).start();\n        long seconds = (long) num(next.get("seconds"), 4);\n        MAIN.postDelayed(SahlWave12Android::dismissSnack, seconds * 1000);\n    }\n\n    private static void dismissSnack() {\n        if (snackView == null) return;\n        View view = snackView;\n        snackView = null;\n        view.animate().alpha(0f).translationY(dp(16)).setDuration(180)\n                .withEndAction(() -> {\n                    if (view.getParent() instanceof ViewGroup) {\n                        ((ViewGroup) view.getParent()).removeView(view);\n                    }\n                    drainSnacks();\n                }).start();\n    }\n\n    public static Object clearSnackbars(Object... a) {\n        synchronized (SNACK_QUEUE) { SNACK_QUEUE.clear(); }\n        onMain(SahlWave12Android::dismissSnack);\n        return result(true, "cleared", "اتمسح طابور الرسائل السفلية");\n    }\n\n    // ================= حوارات وشيتات خيارات =================\n    private static List<String> parseOptions(Object raw) {\n        List<Object> items = list(raw);\n        if (items.isEmpty() || items.size() > 50) {\n            throw new RuntimeException("الخيارات قائمة نصوص من 1 لـ 50");\n        }\n        List<String> out = new ArrayList<>();\n        for (Object item : items) {\n            out.add(needText(item, "خيار", 200));\n        }\n        return out;\n    }\n\n    private static Map<String, Object> choiceResult(String title,\n            List<String> options, int index) {\n        return map("ناجح", index >= 0, "ok", index >= 0,\n                "عنوان", title, "title", title,\n                "موضع", (long) index, "index", (long) index,\n                "خيار", index >= 0 ? options.get(index) : "",\n                "choice", index >= 0 ? options.get(index) : "");\n    }\n\n    public static Object optionsDialog(Object... a) {\n        String title = needText(a.length > 0 ? a[0] : null,\n                "عنوان الحوار", 200);\n        List<String> options = parseOptions(a.length > 1 ? a[1] : null);\n        Object fn = callbackIn(a);\n        onMain(() -> new AlertDialog.Builder(act())\n                .setTitle(title)\n                .setItems(options.toArray(new String[0]),\n                        (dialog, which) -> deliver(fn,\n                                choiceResult(title, options, which)))\n                .setNegativeButton("إلغاء", (dialog, which) ->\n                        deliver(fn, choiceResult(title, options, -1)))\n                .setOnCancelListener(dialog ->\n                        deliver(fn, choiceResult(title, options, -1)))\n                .show());\n        return result(true, "shown",\n                "اتفتح حوار الخيارات — الاختيار في دالة الرد");\n    }\n\n    public static Object optionsSheet(Object... a) {\n        String title = needText(a.length > 0 ? a[0] : null,\n                "عنوان الشيت", 200);\n        List<String> options = parseOptions(a.length > 1 ? a[1] : null);\n        Object fn = callbackIn(a);\n        onMain(() -> {\n            Dialog dialog = new Dialog(act());\n            LinearLayout root = new LinearLayout(act());\n            root.setOrientation(LinearLayout.VERTICAL);\n            root.setPadding(dp(20), dp(14), dp(20), dp(14));\n            root.setBackground(rounded(Color.WHITE, 24));\n            View handle = new View(act());\n            handle.setBackground(rounded(Color.rgb(205, 214, 210), 4));\n            LinearLayout.LayoutParams handleParams =\n                    new LinearLayout.LayoutParams(dp(44), dp(5));\n            handleParams.gravity = Gravity.CENTER_HORIZONTAL;\n            handleParams.bottomMargin = dp(12);\n            root.addView(handle, handleParams);\n            TextView heading = new TextView(act());\n            heading.setText(title);\n            heading.setTextSize(17);\n            heading.setTextColor(Color.rgb(32, 45, 40));\n            heading.setPadding(0, 0, 0, dp(8));\n            root.addView(heading);\n            ListView listView = new ListView(act());\n            listView.setDividerHeight(0);\n            listView.setAdapter(new ArrayAdapter<>(act(),\n                    android.R.layout.simple_list_item_1, options));\n            listView.setOnItemClickListener((parent, view, position, id) -> {\n                dialog.dismiss();\n                deliver(fn, choiceResult(title, options, position));\n            });\n            root.addView(listView, new LinearLayout.LayoutParams(\n                    ViewGroup.LayoutParams.MATCH_PARENT,\n                    Math.min(dp(52) * options.size(), dp(420))));\n            dialog.setContentView(root);\n            dialog.setOnCancelListener(d ->\n                    deliver(fn, choiceResult(title, options, -1)));\n            Window window = dialog.getWindow();\n            if (window != null) {\n                window.setBackgroundDrawableResource(\n                        android.R.color.transparent);\n                window.setGravity(Gravity.BOTTOM);\n                window.setLayout(ViewGroup.LayoutParams.MATCH_PARENT,\n                        ViewGroup.LayoutParams.WRAP_CONTENT);\n                window.getAttributes().windowAnimations =\n                        android.R.style.Animation_Dialog;\n            }\n            dialog.show();\n        });\n        return result(true, "shown",\n                "اتفتح شيت الخيارات — الاختيار في دالة الرد");\n    }\n\n    public static Object confirmDialog(Object... a) {\n        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);\n        String title;\n        String message;\n        String okLabel = "تأكيد";\n        String cancelLabel = "إلغاء";\n        if (!spec.isEmpty() && opt(spec, "عنوان", "title") != null) {\n            title = needText(opt(spec, "عنوان", "title"),\n                    "عنوان التأكيد", 200);\n            message = str(opt(spec, "نص", "message"));\n            String ok = str(opt(spec, "تأكيد", "ok", "ok_label"));\n            String cancel = str(opt(spec, "إلغاء", "الغاء", "cancel",\n                    "cancel_label"));\n            if (!ok.isEmpty()) okLabel = ok;\n            if (!cancel.isEmpty()) cancelLabel = cancel;\n        } else {\n            title = needText(a.length > 0 ? a[0] : null,\n                    "عنوان التأكيد", 200);\n            message = a.length > 1 && a[1] instanceof String\n                    ? (String) a[1] : "";\n        }\n        Object fn = callbackIn(a);\n        final String okText = okLabel;\n        final String cancelText = cancelLabel;\n        onMain(() -> {\n            AlertDialog.Builder builder = new AlertDialog.Builder(act())\n                    .setTitle(title)\n                    .setPositiveButton(okText, (dialog, which) ->\n                            deliver(fn, map("ناجح", true, "ok", true,\n                                    "مؤكد", true, "confirmed", true)))\n                    .setNegativeButton(cancelText, (dialog, which) ->\n                            deliver(fn, map("ناجح", false, "ok", false,\n                                    "مؤكد", false, "confirmed", false)))\n                    .setOnCancelListener(dialog ->\n                            deliver(fn, map("ناجح", false, "ok", false,\n                                    "مؤكد", false, "confirmed", false)));\n            if (!message.isEmpty()) builder.setMessage(message);\n            builder.show();\n        });\n        return result(true, "shown",\n                "اتفتح حوار التأكيد — النتيجة في دالة الرد");\n    }\n\n    // ================= منتقيات صورة/جهة اتصال =================\n    public static Object cropInfo(Object... a) {\n        double width = num(a.length > 0 ? a[0] : null, -1);\n        double height = num(a.length > 1 ? a[1] : null, -1);\n        double aspectW = a.length > 2 ? num(a[2], -1) : 1;\n        double aspectH = a.length > 3 ? num(a[3], -1) : 1;\n        double maxSide = a.length > 4 ? num(a[4], 0) : 0;\n        if (width <= 0 || height <= 0 || aspectW <= 0 || aspectH <= 0) {\n            throw new RuntimeException(\n                    "معلومات القص: عرض وطول ونسبة أرقام موجبة");\n        }\n        double target = aspectW / aspectH;\n        long cropW;\n        long cropH;\n        if (width / height > target) {\n            cropH = (long) height;\n            cropW = (long) (height * target);\n        } else {\n            cropW = (long) width;\n            cropH = (long) (width / target);\n        }\n        cropW = Math.max(1, cropW);\n        cropH = Math.max(1, cropH);\n        long outW = cropW;\n        long outH = cropH;\n        if (maxSide > 0) {\n            double scale = Math.min(1.0,\n                    maxSide / Math.max(cropW, cropH));\n            outW = Math.max(1, (long) (cropW * scale));\n            outH = Math.max(1, (long) (cropH * scale));\n        }\n        return map("عرض", (long) width, "width", (long) width,\n                "طول", (long) height, "height", (long) height,\n                "س", ((long) width - cropW) / 2,\n                "x", ((long) width - cropW) / 2,\n                "ص", ((long) height - cropH) / 2,\n                "y", ((long) height - cropH) / 2,\n                "عرض_القص", cropW, "crop_width", cropW,\n                "طول_القص", cropH, "crop_height", cropH,\n                "عرض_الإخراج", outW, "output_width", outW,\n                "طول_الإخراج", outH, "output_height", outH);\n    }\n\n    private static Map<String, Object> imageInfo(Uri uri) {\n        Map<String, Object> info = map(\n                "رابط", uri.toString(), "uri", uri.toString());\n        try (Cursor cursor = ctx().getContentResolver().query(uri,\n                new String[]{OpenableColumns.DISPLAY_NAME,\n                        OpenableColumns.SIZE}, null, null, null)) {\n            if (cursor != null && cursor.moveToFirst()) {\n                info.put("اسم", str(cursor.getString(0)));\n                info.put("name", str(cursor.getString(0)));\n                long size = cursor.isNull(1) ? 0 : cursor.getLong(1);\n                info.put("حجم", size);\n                info.put("size_bytes", size);\n            }\n        } catch (Exception ignored) {}\n        String mime = ctx().getContentResolver().getType(uri);\n        info.put("نوع", str(mime));\n        info.put("mime", str(mime));\n        try (java.io.InputStream stream = ctx().getContentResolver()\n                .openInputStream(uri)) {\n            BitmapFactory.Options bounds = new BitmapFactory.Options();\n            bounds.inJustDecodeBounds = true;\n            BitmapFactory.decodeStream(stream, null, bounds);\n            info.put("عرض", (long) bounds.outWidth);\n            info.put("width", (long) bounds.outWidth);\n            info.put("طول", (long) bounds.outHeight);\n            info.put("height", (long) bounds.outHeight);\n        } catch (Exception ignored) {}\n        return info;\n    }\n\n    public static Object pickImageCrop(Object... a) {\n        Object fn = callbackIn(a);\n        if (fn == null) {\n            throw new RuntimeException(\n                    "اختر_صورة_للقص مستنية دالة رد تستقبل معلومات الصورة");\n        }\n        Map<String, Object> o = new LinkedHashMap<>();\n        for (Object arg : a) {\n            if (arg instanceof Map) o = opts(arg);\n        }\n        List<Object> aspect = list(opt(o, "نسبة", "aspect"));\n        if (!aspect.isEmpty() && aspect.size() != 2) {\n            throw new RuntimeException(\n                    "نسبة القص قائمة [عرض، طول] زي [4, 3]");\n        }\n        pickImageCallback = fn;\n        pickImageOptions = o;\n        Intent intent;\n        if (Build.VERSION.SDK_INT >= 33) {\n            intent = new Intent(android.provider.MediaStore\n                    .ACTION_PICK_IMAGES);\n            intent.setType("image/*");\n        } else {\n            intent = new Intent(Intent.ACTION_GET_CONTENT);\n            intent.setType("image/*");\n            intent.addCategory(Intent.CATEGORY_OPENABLE);\n        }\n        try {\n            act().startActivityForResult(intent, REQ_PICK_IMAGE);\n        } catch (android.content.ActivityNotFoundException e) {\n            pickImageCallback = null;\n            throw new RuntimeException(\n                    "مفيش تطبيق صور/معرض على الجهاز للاختيار منه");\n        }\n        return result(true, "picker_opened",\n                "اتفتح منتقي الصور — المعلومات في دالة الرد");\n    }\n\n    private static void startCrop(Activity act, Uri uri,\n            Map<String, Object> info) {\n        List<Object> aspect = list(opt(pickImageOptions, "نسبة", "aspect"));\n        int aspectW = aspect.size() == 2 ? (int) num(aspect.get(0), 1) : 1;\n        int aspectH = aspect.size() == 2 ? (int) num(aspect.get(1), 1) : 1;\n        long width = (long) num(info.get("width"), 0);\n        long height = (long) num(info.get("height"), 0);\n        if (width > 0 && height > 0) {\n            info.put("قص", cropInfo((double) width, (double) height,\n                    (double) aspectW, (double) aspectH));\n            info.put("crop", info.get("قص"));\n        }\n        Intent crop = new Intent("com.android.camera.action.CROP");\n        crop.setDataAndType(uri, "image/*");\n        crop.putExtra("crop", "true");\n        crop.putExtra("aspectX", aspectW);\n        crop.putExtra("aspectY", aspectH);\n        crop.putExtra("return-data", false);\n        crop.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION\n                | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);\n        pendingCropInfo = info;\n        try {\n            act.startActivityForResult(crop, REQ_CROP);\n        } catch (android.content.ActivityNotFoundException e) {\n            pendingCropInfo = null;\n            info.put("ناجح", true);\n            info.put("ok", true);\n            info.put("مقصوصة", false);\n            info.put("cropped", false);\n            info.put("سبب", "crop_unsupported");\n            info.put("ملحوظة", "الجهاز مفيهوش تطبيق قص نظام — الصورة "\n                    + "الأصلية ومعلومات مستطيل القص في «قص»");\n            deliver(pickImageCallback, info);\n            pickImageCallback = null;\n        }\n    }\n\n    public static Object pickContact(Object... a) {\n        Object fn = callbackIn(a);\n        if (fn == null) {\n            throw new RuntimeException(\n                    "اختر_جهة_اتصال مستنية دالة رد تستقبل جهة الاتصال");\n        }\n        Map<String, Object> o = new LinkedHashMap<>();\n        for (Object arg : a) {\n            if (arg instanceof Map) o = opts(arg);\n        }\n        String kind = str(opt(o, "نوع", "kind"));\n        if (kind.isEmpty()) kind = "جهة";\n        Uri uri;\n        switch (kind) {\n            case "جهة": case "contact":\n                uri = ContactsContract.Contacts.CONTENT_URI; break;\n            case "هاتف": case "phone":\n                uri = ContactsContract.CommonDataKinds.Phone.CONTENT_URI;\n                break;\n            case "بريد": case "email":\n                uri = ContactsContract.CommonDataKinds.Email.CONTENT_URI;\n                break;\n            default:\n                throw new RuntimeException(\n                        "نوع اختيار جهة الاتصال: جهة، هاتف، أو بريد");\n        }\n        pickContactCallback = fn;\n        Intent intent = new Intent(Intent.ACTION_PICK, uri);\n        try {\n            act().startActivityForResult(intent, REQ_PICK_CONTACT);\n        } catch (android.content.ActivityNotFoundException e) {\n            pickContactCallback = null;\n            throw new RuntimeException(\n                    "مفيش تطبيق جهات اتصال على الجهاز");\n        }\n        return result(true, "picker_opened",\n                "اتفتح منتقي جهات الاتصال — النتيجة في دالة الرد");\n    }\n\n    private static Map<String, Object> contactInfo(Uri uri) {\n        Map<String, Object> info = map("ناجح", true, "ok", true,\n                "رابط", uri.toString(), "uri", uri.toString());\n        String[] columns = {\n                ContactsContract.Contacts.DISPLAY_NAME,\n                ContactsContract.CommonDataKinds.Phone.NUMBER,\n                ContactsContract.CommonDataKinds.Email.ADDRESS};\n        // المنتقي بيدي منحة قراءة للرابط المختار بس — بنقرا المتاح\n        for (String column : columns) {\n            try (Cursor cursor = ctx().getContentResolver().query(uri,\n                    new String[]{column}, null, null, null)) {\n                if (cursor != null && cursor.moveToFirst()\n                        && !cursor.isNull(0)) {\n                    String value = str(cursor.getString(0));\n                    if (column.endsWith("display_name")) {\n                        info.put("اسم", value);\n                        info.put("name", value);\n                    } else if (column.contains("data1")\n                            && value.contains("@")) {\n                        info.put("بريد", value);\n                        info.put("email", value);\n                    } else if (!value.isEmpty()\n                            && !info.containsKey("phone")) {\n                        info.put("هاتف", value);\n                        info.put("phone", value);\n                    }\n                }\n            } catch (Exception ignored) {}\n        }\n        return info;\n    }\n\n    // ================= نيات نظام =================\n    private static String parsePhone(Object raw) {\n        String phone = needText(raw, "رقم الهاتف", 30);\n        if (!phone.matches("[+0-9][0-9\\\\s\\\\-()]{2,24}")) {\n            throw new RuntimeException("رقم هاتف مش سليم: " + phone);\n        }\n        return phone.replace(" ", "");\n    }\n\n    public static Object addCalendarEvent(Object... a) {\n        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);\n        String title = needText(opt(spec, "عنوان", "title"),\n                "عنوان حدث التقويم", 200);\n        double begin = num(opt(spec, "بداية", "begin", "start"), -1);\n        if (begin <= 0) {\n            throw new RuntimeException("بداية حدث التقويم لازم وقت "\n                    + "بالملي ثانية موجب (الان())");\n        }\n        double end = num(opt(spec, "نهاية", "end"), begin + 3600000);\n        if (end < begin) {\n            throw new RuntimeException(\n                    "نهاية حدث التقويم لازم بعد البداية");\n        }\n        Intent intent = new Intent(Intent.ACTION_INSERT)\n                .setData(CalendarContract.Events.CONTENT_URI)\n                .putExtra(CalendarContract.Events.TITLE, title)\n                .putExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME,\n                        (long) begin)\n                .putExtra(CalendarContract.EXTRA_EVENT_END_TIME,\n                        (long) end)\n                .putExtra(CalendarContract.EXTRA_EVENT_ALL_DAY,\n                        bool(opt(spec, "يوم_كامل", "all_day"), false));\n        String description = str(opt(spec, "وصف", "description"));\n        if (!description.isEmpty()) {\n            intent.putExtra(CalendarContract.Events.DESCRIPTION,\n                    description);\n        }\n        String location = str(opt(spec, "مكان", "location"));\n        if (!location.isEmpty()) {\n            intent.putExtra(CalendarContract.Events.EVENT_LOCATION,\n                    location);\n        }\n        List<Object> guests = list(opt(spec, "مدعوون", "guests"));\n        if (!guests.isEmpty()) {\n            List<String> emails = new ArrayList<>();\n            for (Object guest : guests) emails.add(str(guest));\n            intent.putExtra(Intent.EXTRA_EMAIL,\n                    emails.toArray(new String[0]));\n        }\n        startIntent(intent, "التقويم");\n        return result(true, "calendar_opened",\n                "اتفتح التقويم بالحدث جاهز — الحفظ قرار المستخدم");\n    }\n\n    public static Object openDialer(Object... a) {\n        String phone = parsePhone(a.length > 0 ? a[0] : null);\n        Intent intent = new Intent(Intent.ACTION_DIAL,\n                Uri.parse("tel:" + Uri.encode(phone)));\n        startIntent(intent, "المتصل");\n        return result(true, "dialer_opened",\n                "اتفتح المتصل بالرقم — الاتصال نفسه قرار المستخدم");\n    }\n\n    public static Object composeSms(Object... a) {\n        String phone = parsePhone(a.length > 0 ? a[0] : null);\n        String body = a.length > 1 ? str(a[1]) : "";\n        Intent intent = new Intent(Intent.ACTION_SENDTO,\n                Uri.parse("smsto:" + Uri.encode(phone)));\n        if (!body.isEmpty()) intent.putExtra("sms_body", body);\n        startIntent(intent, "الرسائل");\n        return result(true, "sms_opened",\n                "اتفتح تطبيق الرسائل بالنص جاهز — الإرسال قرار المستخدم");\n    }\n\n    public static Object composeEmail(Object... a) {\n        Map<String, Object> spec = opts(a.length > 0 ? a[0] : null);\n        List<String> recipients = new ArrayList<>();\n        String subject;\n        String body;\n        if (!spec.isEmpty() && opt(spec, "إلى", "الى", "to") != null) {\n            Object to = opt(spec, "إلى", "الى", "to");\n            if (to instanceof List) {\n                for (Object item : list(to)) recipients.add(str(item));\n            } else {\n                recipients.add(str(to));\n            }\n            subject = str(opt(spec, "موضوع", "subject"));\n            body = str(opt(spec, "نص", "body"));\n        } else {\n            Object to = a.length > 0 ? a[0] : null;\n            if (to instanceof List) {\n                for (Object item : list(to)) recipients.add(str(item));\n            } else {\n                recipients.add(str(to));\n            }\n            subject = a.length > 1 ? str(a[1]) : "";\n            body = a.length > 2 ? str(a[2]) : "";\n        }\n        for (String recipient : recipients) {\n            if (!recipient.matches("[^@\\\\s]+@[^@\\\\s]+\\\\.[^@\\\\s]+")) {\n                throw new RuntimeException(\n                        "عنوان بريد مش سليم: " + recipient);\n            }\n        }\n        Intent intent = new Intent(Intent.ACTION_SENDTO,\n                Uri.parse("mailto:"));\n        intent.putExtra(Intent.EXTRA_EMAIL,\n                recipients.toArray(new String[0]));\n        if (!subject.isEmpty()) {\n            intent.putExtra(Intent.EXTRA_SUBJECT, subject);\n        }\n        if (!body.isEmpty()) intent.putExtra(Intent.EXTRA_TEXT, body);\n        startIntent(intent, "البريد");\n        return result(true, "email_opened",\n                "اتفتح تطبيق البريد بالرسالة جاهزة — الإرسال قرار المستخدم");\n    }\n\n    public static Object openAppSettings(Object... a) {\n        Intent intent = new Intent(\n                Settings.ACTION_APPLICATION_DETAILS_SETTINGS,\n                Uri.parse("package:" + ctx().getPackageName()));\n        startIntent(intent, "إعدادات التطبيق");\n        return result(true, "opened", "اتفتحت صفحة إعدادات التطبيق");\n    }\n}\n'


def runtime_java_source():
    """مصدر SahlWave12Android.java المولد للبناء/التكامل."""
    return JAVA_SOURCE


def write_runtime_java(path):
    """يكتب مصدر الـruntime في مسار (لأدوات البناء/التكامل)."""
    parent = os.path.dirname(os.path.abspath(str(path)))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(JAVA_SOURCE)
    return str(path)
