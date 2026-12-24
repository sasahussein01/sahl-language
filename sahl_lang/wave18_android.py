"""موجة 18 — أندرويد متقدم (wave5 of 12h mission): فجوات كاميرا/وسائط/
خرائط/إشعارات/خلفية/ويدجت/نيات/صلاحيات/أمان فوق الموجود فعلاً
(wave11 VPN/عمل محفوظ/فوترة، wave12 قنوات/اختصارات/نيات أساسية،
CameraX/Media3/WorkManager جسور، ويدجت ثابت، بصمة، تخزين آمن).

طبقتان بنفس الدلالات:
- نقي (مفسر + Java بلا أندرويد ``SahlWave18Pure``، قابل لاختبار JVM):
  جغرافيا (مسافة/اتجاه/نقطة وجهة/نطاق)، رابط اتجاهات، قوة كلمة سر،
  رمز تحقق زمني TOTP، كتالوج صلاحيات، مواصفة نية متحقق منها،
  تنسيق مدة وسائط ونسبة أبعاد.
- جهاز (APK بس، ``SahlWave18Android``): منتقي وسائط النظام، تسجيل
  فيديو/صوت، حفظ في المعرض/التنزيلات بـMediaStore، صوت وتركيز صوتي،
  ترميز جغرافي، إشعار برد/مجموعة/تقدم/نشطة، منبه إشعار، مدير
  تنزيلات النظام، قفل استيقاظ، تثبيت ويدجت، فتح تطبيق/إعدادات نظام،
  حالة/طلب صلاحيات متعددة، منع لقطة شاشة، بصمة توقيع/مصدر تثبيت/
  قفل شاشة، مراقبة شبكة/بطارية، معلومات كاميرات/شاشة.

حدود صريحة: المفسر بيتحقق ويرجع «غير_متاح_في_المفسر» لدوال الجهاز
(مفيش نجاح متفبرك). حفظ المعرض/التنزيلات MediaStore من غير صلاحية
تخزين محتاج أندرويد 10+ (API 29)؛ تحتها حالة صريحة. الترميز
الجغرافي محتاج خدمة خلفية على الجهاز وممكن يرجع فاضي. المنبه الدقيق
محتاج موافقة المستخدم من أندرويد 12+ وسياسة Play. تثبيت الويدجت
قرار اللانشر والمستخدم. كشف المحاكي تخمين معلّم كده، مش حقيقة.
"""
import base64
import binascii
import hashlib
import hmac as _hmac
import math
import re
import time
import urllib.parse

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE18_ARITY", "WAVE18_BUILTIN_PERMISSIONS",
           "make_wave18_builtins", "collect_wave18",
           "wave18_components_xml", "PERMISSION_CATALOG"]

EARTH_R = 6371000.0


def _err(msg, line=None):
    raise SahlError(msg, line)


def _num(v, name, line=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _err(f"«{name}» بتاخد رقم، جالها {v!r}", line)
    return float(v)


def _text(v, name, line=None, max_len=4000):
    if not isinstance(v, str) or not v.strip():
        _err(f"«{name}» بتاخد نص مش فاضي", line)
    if len(v) > max_len:
        _err(f"«{name}» أطول من {max_len} حرف", line)
    return v


def _opt(o, *keys, default=None):
    if isinstance(o, dict):
        for k in keys:
            if k in o and o[k] is not None:
                return o[k]
    return default


def _clean(v):
    if isinstance(v, float) and v == int(v) and abs(v) < 9e15:
        return int(v)
    return v


def _round(v, places):
    f = 10 ** places
    return _clean(math.floor(v * f + 0.5) / f if v >= 0
                  else -math.floor(-v * f + 0.5) / f)


def _lat(v, line=None):
    n = _num(v, "خط العرض", line)
    if not -90 <= n <= 90:
        _err(f"خط العرض من -90 لـ 90، جاله {n}", line)
    return n


def _lng(v, line=None):
    n = _num(v, "خط الطول", line)
    if not -180 <= n <= 180:
        _err(f"خط الطول من -180 لـ 180، جاله {n}", line)
    return n


# ---------------------------------------------------------------- جغرافيا
def geo_distance(lat1, lng1, lat2, lng2, line=None):
    """مسافة هافرساين بالمتر (عدد صحيح مقرب)."""
    p1, p2 = math.radians(_lat(lat1, line)), math.radians(_lat(lat2, line))
    dp = p2 - p1
    dl = math.radians(_lng(lng2, line) - _lng(lng1, line))
    a = (math.sin(dp / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2)
    return int(math.floor(2 * EARTH_R * math.asin(min(1.0, math.sqrt(a)))
                          + 0.5))


def geo_bearing(lat1, lng1, lat2, lng2, line=None):
    """اتجاه البوصلة من نقطة لنقطة بالدرجات 0..360 (منزلة عشرية)."""
    p1, p2 = math.radians(_lat(lat1, line)), math.radians(_lat(lat2, line))
    dl = math.radians(_lng(lng2, line) - _lng(lng1, line))
    y = math.sin(dl) * math.cos(p2)
    x = (math.cos(p1) * math.sin(p2)
         - math.sin(p1) * math.cos(p2) * math.cos(dl))
    return _round((math.degrees(math.atan2(y, x)) + 360) % 360, 1)


def geo_destination(lat, lng, bearing, meters, line=None):
    """نقطة الوجهة بعد مسافة واتجاه — قاموس خط_عرض/خط_طول 6 منازل."""
    p1 = math.radians(_lat(lat, line))
    l1 = math.radians(_lng(lng, line))
    br = math.radians(_num(bearing, "الاتجاه", line) % 360)
    d = _num(meters, "المسافة بالمتر", line)
    if d < 0 or d > 20040000:
        _err("المسافة بالمتر من 0 لـ 20040000", line)
    dr = d / EARTH_R
    p2 = math.asin(math.sin(p1) * math.cos(dr)
                   + math.cos(p1) * math.sin(dr) * math.cos(br))
    l2 = l1 + math.atan2(math.sin(br) * math.sin(dr) * math.cos(p1),
                         math.cos(dr) - math.sin(p1) * math.sin(p2))
    lng2 = (math.degrees(l2) + 540) % 360 - 180
    return {"خط_عرض": _round(math.degrees(p2), 6),
            "خط_طول": _round(lng2, 6),
            "lat": _round(math.degrees(p2), 6),
            "lng": _round(lng2, 6)}


def geo_within(lat, lng, center_lat, center_lng, radius_m, line=None):
    r = _num(radius_m, "نصف القطر بالمتر", line)
    if r < 0:
        _err("نصف القطر لازم صفر أو أكتر", line)
    return geo_distance(lat, lng, center_lat, center_lng, line) <= r


_TRAVEL = {"قيادة": "driving", "driving": "driving", "مشي": "walking",
           "walking": "walking", "عجلة": "bicycling",
           "bicycling": "bicycling", "مواصلات": "transit",
           "transit": "transit"}


def _coord_pair(v, line=None):
    if isinstance(v, (list, tuple)) and len(v) == 2:
        return _lat(v[0], line), _lng(v[1], line)
    if isinstance(v, dict):
        return (_lat(_opt(v, "خط_عرض", "lat"), line),
                _lng(_opt(v, "خط_طول", "lng", "lon"), line))
    _err("الإحداثيات [خط_عرض، خط_طول] أو قاموس {خط_عرض، خط_طول}", line)


def _fmt_coord(v):
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def directions_url(lat, lng, options=None, line=None):
    """رابط اتجاهات خرائط جوجل الرسمي (api=1) — نقي، بيفتحه
    اتجاهات_متقدمة في APK أو افتح_رابط في أي مكان."""
    dest = f"{_fmt_coord(_lat(lat, line))},{_fmt_coord(_lng(lng, line))}"
    o = options if isinstance(options, dict) else {}
    mode = str(_opt(o, "وضع", "mode", "travelmode", default="قيادة"))
    if mode not in _TRAVEL:
        _err(f"وضع اتجاهات مش معروف «{mode}» — قيادة، مشي، عجلة، "
             "مواصلات", line)
    params = [("api", "1"), ("destination", dest),
              ("travelmode", _TRAVEL[mode])]
    origin = _opt(o, "من", "origin", "بداية")
    if origin is not None:
        a, b = _coord_pair(origin, line)
        params.append(("origin", f"{_fmt_coord(a)},{_fmt_coord(b)}"))
    points = _opt(o, "نقاط", "waypoints", default=[])
    if points:
        if not isinstance(points, list) or len(points) > 9:
            _err("نقاط الاتجاهات قائمة لحد 9 نقاط (حد خرائط جوجل)", line)
        joined = "|".join(
            f"{_fmt_coord(a)},{_fmt_coord(b)}"
            for a, b in (_coord_pair(p, line) for p in points))
        params.append(("waypoints", joined))
    return ("https://www.google.com/maps/dir/?"
            + urllib.parse.urlencode(params, safe=",.|"))


# ---------------------------------------------------------------- أمان نقي
def password_strength(password, line=None):
    """درجة 0..4 + وصف عربي + ملاحظات — تقدير محلي، مش فحص تسريب."""
    pw = password if isinstance(password, str) else ""
    notes = []
    score = 0
    if len(pw) >= 8:
        score += 1
    else:
        notes.append("خليها 8 حروف على الأقل")
    if len(pw) >= 12:
        score += 1
    classes = sum(bool(re.search(p, pw)) for p in
                  (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^A-Za-z0-9]"))
    if classes >= 3:
        score += 1
    elif classes == 2 and len(pw) >= 10:
        score += 1
    else:
        notes.append("اخلط حروف كبيرة وصغيرة وأرقام ورموز")
    common = ("123456", "password", "qwerty", "12345678", "111111",
              "abc123", "letmein", "admin")
    if pw.lower() in common or re.fullmatch(r"(.)\1+", pw or "x"):
        score = 0
        notes.append("كلمة سر شائعة أو مكررة — غيرها فوراً")
    elif len(pw) >= 16 and classes >= 3:
        score += 1
    score = max(0, min(4, score))
    labels = ["ضعيفة جداً", "ضعيفة", "متوسطة", "قوية", "قوية جداً"]
    return {"درجة": score, "score": score, "وصف": labels[score],
            "label": labels[score], "ملاحظات": notes, "notes": notes,
            "طول": len(pw), "length": len(pw)}


def _totp_at(secret, epoch, digits, period, line=None):
    raw = re.sub(r"[\s-]", "", str(secret or "")).upper()
    if not raw or not re.fullmatch(r"[A-Z2-7]+=*", raw):
        _err("سر رمز التحقق لازم base32 (حروف A-Z وأرقام 2-7)", line)
    try:
        key = base64.b32decode(raw + "=" * (-len(raw) % 8))
    except (binascii.Error, ValueError):
        _err("سر رمز التحقق base32 مش سليم", line)
    counter = int(epoch) // int(period)
    digest = _hmac.new(key, counter.to_bytes(8, "big"),
                       hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (int.from_bytes(digest[offset:offset + 4], "big")
            & 0x7FFFFFFF) % (10 ** digits)
    return str(code).zfill(digits)


def _totp_opts(options, line=None):
    o = options if isinstance(options, dict) else {}
    digits = int(_num(_opt(o, "أرقام", "digits", default=6),
                      "أرقام الرمز", line))
    period = int(_num(_opt(o, "فترة", "period", default=30),
                      "فترة الرمز", line))
    epoch = _opt(o, "وقت", "epoch", "time")
    epoch = time.time() if epoch is None else _num(epoch, "الوقت", line)
    if digits not in (6, 7, 8):
        _err("أرقام رمز التحقق 6 أو 7 أو 8", line)
    if not 10 <= period <= 300:
        _err("فترة رمز التحقق من 10 لـ 300 ثانية", line)
    return digits, period, epoch


def totp_code(secret, options=None, line=None):
    """رمز تحقق زمني TOTP (RFC 6238، HMAC-SHA1) من سر base32."""
    digits, period, epoch = _totp_opts(options, line)
    return _totp_at(secret, epoch, digits, period, line)


def totp_verify(secret, code, options=None, line=None):
    """تحقق TOTP بنافذة فترة قبل/بعد (انحراف ساعة) — مقارنة ثابتة."""
    digits, period, epoch = _totp_opts(options, line)
    given = str(code or "").strip()
    if not re.fullmatch(r"\d{%d}" % digits, given):
        return False
    return any(_hmac.compare_digest(
        _totp_at(secret, epoch + shift * period, digits, period, line),
        given) for shift in (-1, 0, 1))


# ---------------------------------------------------------------- صلاحيات
# (عربي, english, android, خطرة, وصف)
PERMISSION_CATALOG = [
    ("كاميرا", "camera", "android.permission.CAMERA", True,
     "تصوير وفيديو"),
    ("ميكروفون", "microphone", "android.permission.RECORD_AUDIO", True,
     "تسجيل صوت"),
    ("موقع_دقيق", "fine_location",
     "android.permission.ACCESS_FINE_LOCATION", True, "GPS دقيق"),
    ("موقع_تقريبي", "coarse_location",
     "android.permission.ACCESS_COARSE_LOCATION", True, "موقع تقريبي"),
    ("اشعارات", "notifications",
     "android.permission.POST_NOTIFICATIONS", True,
     "إظهار إشعارات (أندرويد 13+)"),
    ("جهات_اتصال", "contacts", "android.permission.READ_CONTACTS", True,
     "قراءة جهات الاتصال"),
    ("صور", "photos", "android.permission.READ_MEDIA_IMAGES", True,
     "صور الجهاز (أندرويد 13+)"),
    ("فيديو_وسائط", "media_video",
     "android.permission.READ_MEDIA_VIDEO", True, "فيديوهات الجهاز"),
    ("صوت_وسائط", "media_audio",
     "android.permission.READ_MEDIA_AUDIO", True, "ملفات صوت الجهاز"),
    ("بلوتوث", "bluetooth_connect",
     "android.permission.BLUETOOTH_CONNECT", True, "الاتصال بالبلوتوث"),
    ("انترنت", "internet", "android.permission.INTERNET", False,
     "شبكة — من غير موافقة وقت تشغيل"),
    ("حالة_شبكة", "network_state",
     "android.permission.ACCESS_NETWORK_STATE", False, "حالة الاتصال"),
    ("اهتزاز", "vibrate", "android.permission.VIBRATE", False, "اهتزاز"),
    ("بصمة", "biometric", "android.permission.USE_BIOMETRIC", False,
     "بصمة حيوية"),
    ("قفل_استيقاظ", "wake_lock", "android.permission.WAKE_LOCK", False,
     "إبقاء المعالج صاحي مؤقتاً"),
    ("منبه_دقيق", "exact_alarm",
     "android.permission.SCHEDULE_EXACT_ALARM", False,
     "منبهات دقيقة — موافقة خاصة من أندرويد 12+"),
    ("خدمة_أمامية", "foreground_service",
     "android.permission.FOREGROUND_SERVICE", False, "خدمة أمامية"),
    ("تشغيل_تلقائي", "boot_completed",
     "android.permission.RECEIVE_BOOT_COMPLETED", False,
     "الاستيقاظ بعد إعادة التشغيل"),
]
_PERM_BY_NAME = {}
for _ar, _en, _android, _danger, _desc in PERMISSION_CATALOG:
    _entry = {"اسم": _ar, "name": _en, "أندرويد": _android,
              "android": _android, "خطرة": _danger,
              "dangerous": _danger, "وصف": _desc, "description": _desc,
              "وقت_تشغيل": _danger, "runtime": _danger}
    _PERM_BY_NAME[_ar] = _entry
    _PERM_BY_NAME[_en] = _entry
    _PERM_BY_NAME[_android] = _entry
_PERM_BY_NAME["موقع"] = _PERM_BY_NAME["موقع_دقيق"]
_PERM_BY_NAME["location"] = _PERM_BY_NAME["موقع_دقيق"]
_PERM_BY_NAME["إشعارات"] = _PERM_BY_NAME["اشعارات"]
_PERM_BY_NAME["جهات"] = _PERM_BY_NAME["جهات_اتصال"]


def permission_catalog(line=None):
    seen, out = set(), []
    for ar, *_ in PERMISSION_CATALOG:
        if ar not in seen:
            seen.add(ar)
            out.append(dict(_PERM_BY_NAME[ar]))
    return out


def permission_info(name, line=None):
    entry = _PERM_BY_NAME.get(str(name or ""))
    if entry is None:
        _err(f"صلاحية مش معروفة «{name}» — شوف كتالوج_صلاحيات()", line)
    return dict(entry)


def normalize_permissions(names, line=None):
    if isinstance(names, str):
        names = [names]
    if not isinstance(names, list) or not names or len(names) > 12:
        _err("الصلاحيات قائمة أسماء من 1 لـ 12 (من كتالوج_صلاحيات)", line)
    out, seen = [], set()
    for name in names:
        entry = permission_info(name, line)
        if entry["android"] not in seen:
            seen.add(entry["android"])
            out.append(entry)
    return out


# ---------------------------------------------------------------- نيات
SETTINGS_SCREENS = {
    "واي_فاي": "android.settings.WIFI_SETTINGS",
    "wifi": "android.settings.WIFI_SETTINGS",
    "بلوتوث": "android.settings.BLUETOOTH_SETTINGS",
    "bluetooth": "android.settings.BLUETOOTH_SETTINGS",
    "موقع": "android.settings.LOCATION_SOURCE_SETTINGS",
    "location": "android.settings.LOCATION_SOURCE_SETTINGS",
    "اشعارات": "android.settings.APP_NOTIFICATION_SETTINGS",
    "notifications": "android.settings.APP_NOTIFICATION_SETTINGS",
    "بطارية": "android.settings.BATTERY_SAVER_SETTINGS",
    "battery": "android.settings.BATTERY_SAVER_SETTINGS",
    "تاريخ": "android.settings.DATE_SETTINGS",
    "date": "android.settings.DATE_SETTINGS",
    "لغة": "android.settings.LOCALE_SETTINGS",
    "locale": "android.settings.LOCALE_SETTINGS",
    "عرض": "android.settings.DISPLAY_SETTINGS",
    "display": "android.settings.DISPLAY_SETTINGS",
    "صوت": "android.settings.SOUND_SETTINGS",
    "sound": "android.settings.SOUND_SETTINGS",
    "أمان": "android.settings.SECURITY_SETTINGS",
    "security": "android.settings.SECURITY_SETTINGS",
    "تطبيقات": "android.settings.APPLICATION_SETTINGS",
    "apps": "android.settings.APPLICATION_SETTINGS",
    "عام": "android.settings.SETTINGS",
    "settings": "android.settings.SETTINGS",
}
_PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


def intent_spec(kind, options=None, line=None):
    """مواصفة نية نظام متحقق منها (نقي) — افتح_نية في APK بينفذها.
    أنواع: إعدادات (شاشة)، فتح_تطبيق/صفحة_متجر (حزمة)، رابط (https)."""
    kind = _text(kind, "نوع النية", line, 60)
    o = options if isinstance(options, dict) else {}
    if kind in ("إعدادات", "اعدادات", "settings"):
        screen = str(_opt(o, "شاشة", "screen", default="عام"))
        if screen not in SETTINGS_SCREENS:
            _err(f"شاشة إعدادات مش معروفة «{screen}» — واي_فاي، "
                 "بلوتوث، موقع، اشعارات، بطارية، تاريخ، لغة، عرض، "
                 "صوت، أمان، تطبيقات، عام", line)
        return {"نوع": "إعدادات", "kind": "settings", "شاشة": screen,
                "screen": screen, "action": SETTINGS_SCREENS[screen]}
    if kind in ("فتح_تطبيق", "open_app", "صفحة_متجر", "store_page"):
        package = str(_opt(o, "حزمة", "package", default="") or "")
        if not _PACKAGE_RE.match(package):
            _err(f"اسم حزمة مش سليم «{package}»", line)
        store = kind in ("صفحة_متجر", "store_page")
        return {"نوع": "صفحة_متجر" if store else "فتح_تطبيق",
                "kind": "store_page" if store else "open_app",
                "حزمة": package, "package": package,
                "رابط": f"https://play.google.com/store/apps/details"
                        f"?id={package}" if store else ""}
    if kind in ("رابط", "url", "link"):
        url = str(_opt(o, "رابط", "url", default="") or "")
        if not url.startswith("https://"):
            _err("نية الرابط https بس", line)
        return {"نوع": "رابط", "kind": "url", "رابط": url, "url": url}
    _err(f"نوع نية مش معروف «{kind}» — إعدادات، فتح_تطبيق، "
         "صفحة_متجر، رابط", line)


def media_duration(seconds, line=None):
    """ثواني -> «02:03» أو «1:02:03» (تنسيق مشغل وسائط)."""
    total = int(_num(seconds, "المدة بالثواني", line))
    if total < 0:
        _err("المدة لازم صفر أو أكتر", line)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def aspect_ratio(width, height, line=None):
    w = int(_num(width, "العرض", line))
    h = int(_num(height, "الارتفاع", line))
    if w <= 0 or h <= 0:
        _err("العرض والارتفاع لازم أرقام موجبة", line)
    g = math.gcd(w, h)
    return {"نص": f"{w // g}:{h // g}", "text": f"{w // g}:{h // g}",
            "نسبة": _round(w / h, 4), "ratio": _round(w / h, 4),
            "عرض": w, "ارتفاع": h}


# ---------------------------------------------------------------- مواصفات
# (عربي, english, java method, lo, hi, pure fn or None)
_SPECS = [
    ("مسافة_جغرافية", "geo_distance", "geoDistance", 4, 4, geo_distance),
    ("اتجاه_جغرافي", "geo_bearing", "geoBearing", 4, 4, geo_bearing),
    ("نقطة_وجهة", "geo_destination", "geoDestination", 4, 4,
     geo_destination),
    ("داخل_نطاق_جغرافي", "geo_within", "geoWithin", 5, 5, geo_within),
    ("رابط_اتجاهات", "directions_url", "directionsUrl", 2, 3,
     directions_url),
    ("قوة_كلمة_سر", "password_strength", "passwordStrength", 1, 1,
     password_strength),
    ("رمز_تحقق_زمني", "totp_code", "totpCode", 1, 2, totp_code),
    ("تحقق_رمز_زمني", "totp_verify", "totpVerify", 2, 3, totp_verify),
    ("كتالوج_صلاحيات", "permission_catalog", "permissionCatalog", 0, 0,
     lambda line=None: permission_catalog(line)),
    ("معلومات_صلاحية", "permission_info", "permissionInfo", 1, 1,
     permission_info),
    ("مواصفة_نية", "intent_spec", "intentSpec", 1, 2, intent_spec),
    ("تنسيق_مدة_وسائط", "media_duration", "mediaDuration", 1, 1,
     media_duration),
    ("نسبة_أبعاد", "aspect_ratio", "aspectRatio", 2, 2, aspect_ratio),
    # جهاز (APK) — المفسر: تحقق + حالة صريحة
    ("اختر_وسائط", "pick_media", "pickMedia", 0, 2, None),
    ("سجل_فيديو", "record_video", "recordVideo", 0, 2, None),
    ("احفظ_في_المعرض", "save_to_gallery", "saveToGallery", 1, 2, None),
    ("احفظ_نص_في_التنزيلات", "save_text_downloads", "saveTextDownloads",
     2, 2, None),
    ("سجل_صوت", "record_audio", "recordAudio", 0, 2, None),
    ("اوقف_تسجيل_صوت", "stop_record_audio", "stopRecordAudio", 0, 1,
     None),
    ("حالة_تسجيل_صوت", "audio_record_status", "audioRecordStatus", 0, 0,
     None),
    ("مستوى_الصوت", "volume_level", "volumeLevel", 0, 1, None),
    ("عين_مستوى_الصوت", "set_volume", "setVolume", 1, 2, None),
    ("كتم_الصوت", "mute_volume", "muteVolume", 1, 2, None),
    ("تركيز_صوتي", "request_audio_focus", "requestAudioFocus", 0, 1,
     None),
    ("حرر_تركيز_صوتي", "abandon_audio_focus", "abandonAudioFocus", 0, 0,
     None),
    ("حول_إحداثيات_لعنوان", "reverse_geocode", "reverseGeocode", 3, 3,
     None),
    ("ابحث_عن_مكان", "search_place", "searchPlace", 2, 2, None),
    ("اتجاهات_متقدمة", "open_directions", "openDirections", 2, 3, None),
    ("اشعار_برد", "notify_with_reply", "notifyWithReply", 2, 3, None),
    ("عند_رد_اشعار", "on_notification_reply", "onNotificationReply",
     1, 1, None),
    ("اشعار_مجموع", "grouped_notify", "groupedNotify", 2, 3, None),
    ("الغ_مجموعة_اشعارات", "cancel_notification_group",
     "cancelNotificationGroup", 1, 1, None),
    ("حدث_تقدم_اشعار", "update_notify_progress", "updateNotifyProgress",
     2, 3, None),
    ("اشعارات_نشطة", "active_notifications", "activeNotifications",
     0, 0, None),
    ("منبه_اشعار", "alarm_notify", "alarmNotify", 3, 4, None),
    ("الغ_منبه_اشعار", "cancel_alarm_notify", "cancelAlarmNotify", 1, 1,
     None),
    ("نزل_ملف_نظام", "system_download", "systemDownload", 1, 2, None),
    ("حالة_تنزيل", "download_status", "downloadStatus", 1, 1, None),
    ("الغ_تنزيل", "cancel_download", "cancelDownload", 1, 1, None),
    ("قفل_استيقاظ", "acquire_wake_lock", "acquireWakeLock", 0, 1, None),
    ("حرر_قفل_استيقاظ", "release_wake_lock", "releaseWakeLock", 0, 0,
     None),
    ("ثبت_ويدجت", "pin_widget", "pinWidget", 0, 1, None),
    ("ويدجتات_مثبتة", "pinned_widgets", "pinnedWidgets", 0, 0, None),
    ("تطبيق_مثبت", "app_installed", "appInstalled", 1, 1, None),
    ("افتح_تطبيق", "open_app", "openApp", 1, 1, None),
    ("افتح_نية", "open_intent", "openIntent", 1, 2, None),
    ("افتح_اعدادات_نظام", "open_system_settings", "openSystemSettings",
     1, 1, None),
    ("حالة_صلاحيات", "permission_status", "permissionStatus", 1, 1,
     None),
    ("اطلب_صلاحيات", "request_permissions", "requestPermissions", 1, 2,
     None),
    ("يحتاج_شرح_صلاحية", "permission_rationale", "permissionRationale",
     1, 1, None),
    ("امنع_لقطة_شاشة", "block_screenshot", "blockScreenshot", 1, 1, None),
    ("بصمة_توقيع_التطبيق", "app_signature", "appSignature", 0, 0, None),
    ("مصدر_تثبيت", "installer_source", "installerSource", 0, 0, None),
    ("حالة_قفل_الشاشة", "screen_lock_status", "screenLockStatus", 0, 0,
     None),
    ("حالة_أمان_الجهاز", "device_security_status",
     "deviceSecurityStatus", 0, 0, None),
    ("حالة_خلفية", "background_status", "backgroundStatus", 0, 0, None),
    ("عند_تغير_شبكة", "on_network_change", "onNetworkChange", 1, 1,
     None),
    ("اوقف_مراقبة_شبكة", "stop_network_watch", "stopNetworkWatch", 0, 0,
     None),
    ("عند_تغير_بطارية", "on_battery_change", "onBatteryChange", 1, 1,
     None),
    ("اوقف_مراقبة_بطارية", "stop_battery_watch", "stopBatteryWatch",
     0, 0, None),
    ("معلومات_كاميرات", "camera_info", "cameraInfo", 0, 0, None),
    ("معلومات_شاشة", "screen_info", "screenInfo", 0, 0, None),
]

WAVE18_ARITY = {}
for _ar, _en, _java, _lo, _hi, _fn in _SPECS:
    _cls = "SahlWave18Pure" if _fn is not None else "SahlWave18Android"
    WAVE18_ARITY[_ar] = (_lo, _hi, f"{_cls}.{_java}")
    WAVE18_ARITY[_en] = (_lo, _hi, f"{_cls}.{_java}")

WAVE18_BUILTINS = {ar: ("pure" if fn else "device")
                   for ar, _e, _j, _l, _h, fn in _SPECS}
WAVE18_BUILTINS.update({en: ("pure" if fn else "device")
                        for _a, en, _j, _l, _h, fn in _SPECS})

_POST = ["android.permission.POST_NOTIFICATIONS"]
WAVE18_BUILTIN_PERMISSIONS = {
    "سجل_صوت": ["android.permission.RECORD_AUDIO"],
    "record_audio": ["android.permission.RECORD_AUDIO"],
    "اشعار_برد": _POST, "notify_with_reply": _POST,
    "اشعار_مجموع": _POST, "grouped_notify": _POST,
    "حدث_تقدم_اشعار": _POST, "update_notify_progress": _POST,
    "منبه_اشعار": _POST + ["android.permission.SCHEDULE_EXACT_ALARM",
                           "android.permission.RECEIVE_BOOT_COMPLETED"],
    "alarm_notify": _POST + ["android.permission.SCHEDULE_EXACT_ALARM",
                             "android.permission.RECEIVE_BOOT_COMPLETED"],
    "قفل_استيقاظ": ["android.permission.WAKE_LOCK"],
    "acquire_wake_lock": ["android.permission.WAKE_LOCK"],
    "عند_تغير_شبكة": ["android.permission.ACCESS_NETWORK_STATE"],
    "on_network_change": ["android.permission.ACCESS_NETWORK_STATE"],
    "نزل_ملف_نظام": ["android.permission.INTERNET"],
    "system_download": ["android.permission.INTERNET"],
    "حول_إحداثيات_لعنوان": ["android.permission.INTERNET"],
    "reverse_geocode": ["android.permission.INTERNET"],
    "ابحث_عن_مكان": ["android.permission.INTERNET"],
    "search_place": ["android.permission.INTERNET"],
}
# اطلب_صلاحيات/حالة_صلاحيات: الصلاحيات المطلوبة بتتعلن من أسماء
# حرفية في الكود (collect_wave18) — من غيرها أندرويد بيرفض الطلب.


def _literal_str_list(node):
    if not node or node[0] != "list":
        return None
    out = []
    for item in node[1]:
        if not item or item[0] != "str":
            return None
        out.append(item[1])
    return out


def scan_wave18(stmts):
    used, groups, literal_perms = set(), set(), []
    for stmt in walk_stmts(stmts or []):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] != "call" or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in WAVE18_BUILTINS:
                    used.add(name)
                    groups.add(WAVE18_BUILTINS[name])
                if name in ("اطلب_صلاحيات", "request_permissions",
                            "حالة_صلاحيات", "permission_status") and args:
                    names = _literal_str_list(args[0])
                    if names:
                        for entry in normalize_permissions(names):
                            if entry["android"] not in literal_perms:
                                literal_perms.append(entry["android"])
                if name in ("يحتاج_شرح_صلاحية",
                            "permission_rationale") and args \
                        and args[0][0] == "str":
                    entry = permission_info(args[0][1])
                    if entry["android"] not in literal_perms:
                        literal_perms.append(entry["android"])
    return {"used": used, "groups": groups,
            "literal_permissions": literal_perms}


def collect_wave18(raw_config, stmts):
    scan = scan_wave18(stmts)
    permissions = []
    for name in sorted(scan["used"]):
        for perm in WAVE18_BUILTIN_PERMISSIONS.get(name, []):
            if perm not in permissions:
                permissions.append(perm)
    for perm in scan["literal_permissions"]:
        if perm not in permissions:
            permissions.append(perm)
    return {"groups": sorted(scan["groups"]),
            "used": sorted(scan["used"]),
            "permissions": permissions,
            "needs_reply_receiver": bool(scan["used"] & {
                "اشعار_برد", "notify_with_reply", "عند_رد_اشعار",
                "on_notification_reply"}),
            "needs_alarm_receiver": bool(scan["used"] & {
                "منبه_اشعار", "alarm_notify", "الغ_منبه_اشعار",
                "cancel_alarm_notify"})}


def wave18_components_xml(components, package=""):
    """مستقبلات مشروطة بالاستخدام: رد إشعار + منبه إشعار (غير مصدرة)."""
    comp = components or {}
    out = []
    if comp.get("needs_reply_receiver"):
        out.append(
            '        <receiver android:name='
            '"com.sahl.runtime.SahlWave18Android$ReplyReceiver"\n'
            '            android:exported="false" />')
    if comp.get("needs_alarm_receiver"):
        out.append(
            '        <receiver android:name='
            '"com.sahl.runtime.SahlWave18Android$AlarmReceiver"\n'
            '            android:exported="false">\n'
            '            <intent-filter>\n'
            '                <action android:name='
            '"android.intent.action.BOOT_COMPLETED" />\n'
            '            </intent-filter>\n'
            '        </receiver>')
    return "\n".join(out)


# ---------------------------------------------------------------- مفسر
def _is_fn(v):
    return type(v).__name__ == "SahlFunction" or (
        isinstance(v, tuple) and bool(v) and v[0] == "builtin")


def make_wave18_builtins(out=None):
    """النقي بيشتغل فعلاً؛ الجهاز بيتحقق من المدخلات ويرجع حالة
    صريحة غير_متاح_في_المفسر (والدالة الراجعة بتستلمها)."""
    state = {"recording": False, "wake": False, "secure": False,
             "reply_cb": None}

    def unavailable(action, note=None):
        return {"ناجح": False, "ok": False,
                "سبب": "غير_متاح_في_المفسر",
                "reason": "unavailable_in_interpreter",
                "إجراء": action, "action": action,
                "بيئة": "مفسر", "environment": "interpreter",
                "ملحوظة": note or "دي قدرة جهاز أندرويد — بتشتغل في "
                                   "الـAPK بس، والمفسر اتأكد من "
                                   "المدخلات بس"}

    def device(name, validate=None):
        def builtin(a, line):
            if validate:
                validate(a, line)
            result = unavailable(name)
            for arg in a:
                if _is_fn(arg):
                    return ("__sahl_call__", arg, [result], line)
            return result
        return builtin

    def v_media(a, line):
        o = a[0] if a and isinstance(a[0], dict) else {}
        kind = str(_opt(o, "نوع", "kind", default="صور"))
        if kind not in ("صور", "فيديو", "الكل", "images", "video",
                        "all"):
            _err("نوع الوسائط صور أو فيديو أو الكل", line)

    def v_url(a, line):
        url = _text(a[0], "رابط التنزيل", line, 2000)
        if not url.startswith("https://"):
            _err("تنزيل ملف النظام https بس", line)

    def v_perms(a, line):
        normalize_permissions(a[0], line)

    def v_package(a, line):
        if not _PACKAGE_RE.match(str(a[0] or "")):
            _err(f"اسم حزمة مش سليم «{a[0]}»", line)

    def v_alarm(a, line):
        when = _num(a[0], "وقت المنبه بالملي", line)
        if when <= 0:
            _err("وقت المنبه بالملي لازم رقم موجب (epoch)", line)
        _text(a[1], "عنوان المنبه", line, 200)

    def v_notify(a, line):
        _text(a[0], "عنوان الإشعار", line, 200)
        _text(a[1], "نص الإشعار", line, 2000)

    def v_progress(a, line):
        pct = _num(a[1], "تقدم الإشعار", line)
        if not -1 <= pct <= 100:
            _err("تقدم الإشعار من 0 لـ 100 (أو -1 لغير محدد)", line)

    def v_volume(a, line):
        pct = _num(a[0], "مستوى الصوت", line)
        if not 0 <= pct <= 100:
            _err("مستوى الصوت نسبة من 0 لـ 100", line)

    def v_geo_cb(a, line):
        _lat(a[0], line)
        _lng(a[1], line)

    def v_directions(a, line):
        directions_url(a[0], a[1], a[2] if len(a) > 2 else None, line)

    def v_intent(a, line):
        if isinstance(a[0], dict):
            return
        intent_spec(a[0], a[1] if len(a) > 1 else None, line)

    def v_settings(a, line):
        if str(a[0]) not in SETTINGS_SCREENS:
            _err(f"شاشة إعدادات مش معروفة «{a[0]}»", line)

    def v_gallery(a, line):
        path = _text(a[0], "مسار الصورة", line, 1000)
        if ".." in path.split("/"):
            _err("مسار فيه «..» مرفوض", line)

    validators = {
        "اختر_وسائط": v_media, "نزل_ملف_نظام": v_url,
        "حالة_صلاحيات": v_perms, "اطلب_صلاحيات": v_perms,
        "يحتاج_شرح_صلاحية": lambda a, line: permission_info(a[0], line),
        "تطبيق_مثبت": v_package, "افتح_تطبيق": v_package,
        "منبه_اشعار": v_alarm, "اشعار_برد": v_notify,
        "اشعار_مجموع": v_notify, "حدث_تقدم_اشعار": v_progress,
        "عين_مستوى_الصوت": v_volume,
        "حول_إحداثيات_لعنوان": v_geo_cb, "اتجاهات_متقدمة": v_directions,
        "افتح_نية": v_intent, "افتح_اعدادات_نظام": v_settings,
        "احفظ_في_المعرض": v_gallery,
        "ابحث_عن_مكان": lambda a, line: _text(a[0], "اسم المكان",
                                              line, 200),
        "احفظ_نص_في_التنزيلات": lambda a, line: _text(
            a[0], "اسم الملف", line, 200),
    }
    en_of = {ar: en for ar, en, *_ in _SPECS}

    builtins = {}
    for ar, en, _java, lo, hi, fn in _SPECS:
        def make(ar=ar, lo=lo, hi=hi, fn=fn):
            def builtin(a, line):
                if not lo <= len(a) <= hi:
                    want = str(lo) if lo == hi else f"{lo}..{hi}"
                    _err(f"الدالة «{ar}» بتاخد {want} قيمة، "
                         f"جالها {len(a)}", line)
                if fn is not None:
                    return fn(*a, line=line)
                # حالة محلية صادقة لبعض دوال الجهاز
                if ar == "سجل_صوت":
                    state["recording"] = True
                elif ar == "اوقف_تسجيل_صوت":
                    was, state["recording"] = state["recording"], False
                    result = unavailable(ar)
                    result["كان_بيسجل"] = was
                    for arg in a:
                        if _is_fn(arg):
                            return ("__sahl_call__", arg, [result], line)
                    return result
                elif ar == "حالة_تسجيل_صوت":
                    return {"بيسجل": state["recording"],
                            "recording": state["recording"],
                            "بيئة": "مفسر",
                            "environment": "interpreter"}
                elif ar == "قفل_استيقاظ":
                    state["wake"] = True
                elif ar == "حرر_قفل_استيقاظ":
                    state["wake"] = False
                elif ar == "امنع_لقطة_شاشة":
                    state["secure"] = bool(a[0])
                elif ar == "عند_رد_اشعار":
                    state["reply_cb"] = a[0]
                    return True
                return device(ar, validators.get(ar))(a, line)
            return builtin
        builtins[ar] = builtins[en] = make()
    return builtins
