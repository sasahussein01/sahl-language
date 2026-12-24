"""موجة 41 — أندرويد وتصميم: رسوم ومنتقيات وزجاج ووسائط ونماذج.

نفس الدلالات في runtime/com/sahl/runtime/SahlWave41.java:
- رسوم: أعمدة مكدسة، خطوط متعددة، قمع مراحل، خريطة حرارة
  (فوق رادار/تشتت/شموع/منطقة موجة 40 والأساسي أعمدة/خط/دائري).
- منتقيات ونماذج: مدة، شهر/سنة، هاتف مصري منسق ومتحقق،
  عملة بمبلغ مقروء ومنسق، وسوم، وخطوات نموذج.
- وسائط وزجاج: معرض وسائط بصور أصول حقيقية، قائمة تشغيل
  بتكرار وخلط حتمي، عارض قصص بأشرطة تقدم، بطاقة طقس زجاجية،
  مشغل زجاجي، ولوحة إحصائيات زجاجية.
- دوال نقية بنفس النتائج في المفسر وJava: تنسيق_مدة،
  هل_هاتف_مصري، تنسيق_هاتف_مصري، قراءة_مبلغ، تنسيق_مبلغ.

حدود صادقة: المفسر مابيرسمش ولا بيشغّل صوت ولا بيعد وقتاً
حقيقياً — بيحتفظ بحالة المكون وبينادي الرد عند التغيير من
عين_*/التالي_*/تقدم_* بس، وبيطبع سطر معاينة. رسم Canvas
والصور واللمس والمؤقت الثانية-بثانية في APK بس. المشغل
الزجاجي وقائمة التشغيل واجهتا حالة وردود، مش مشغل صوت في
حد ذاتهما (التشغيل الحقيقي شغل_صوت/فيديو)؛ معرض الوسائط
بيعرض صور أصول المشروع المعطاة، مش صور الجهاز (ده منتقي
صور SAF)؛ بطاقة الطقس بتعرض بيانات معطاة، مش خدمة طقس.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE41_ARITY", "WAVE41_CONTAINER", "check_wave41",
           "make_wave41_builtins", "format_duration",
           "is_egyptian_phone", "format_egyptian_phone",
           "parse_amount", "format_amount", "validate_series",
           "validate_funnel", "validate_heatmap",
           "validate_gallery", "validate_playlist",
           "validate_stories", "validate_glass_stats",
           "ANDROID41_COMPONENTS"]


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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def format_duration(seconds):
    total = max(0, int(_num(seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _phone_digits(value):
    text = _text(value).translate(_AR_DIGITS).strip()
    text = re.sub(r"[\s\-()]", "", text)
    if text.startswith("+20"):
        text = "0" + text[3:]
    elif text.startswith("0020"):
        text = "0" + text[4:]
    elif text.startswith("20") and len(text) == 12:
        text = "0" + text[2:]
    return text


def is_egyptian_phone(value):
    d = _phone_digits(value)
    return bool(re.fullmatch(r"01[0125]\d{8}", d))


def format_egyptian_phone(value):
    d = _phone_digits(value)
    if not re.fullmatch(r"01[0125]\d{8}", d):
        return d
    return f"{d[:4]} {d[4:7]} {d[7:]}"


def parse_amount(value):
    """يقرأ مبلغاً من نص (فواصل آلاف/عربية)؛ الغلط = -1."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _norm(round(float(value), 2)) if value >= 0 else -1
    text = _text(value).translate(_AR_DIGITS).strip()
    text = text.replace("٬", "").replace(",", "").replace(" ", "")
    text = text.replace("٫", ".")
    for suffix in ("ج.م", "جنيه", "EGP", "egp", "$", "€"):
        if text.endswith(suffix):
            text = text[: -len(suffix)].strip()
    if not re.fullmatch(r"\d+(\.\d{1,2})?", text):
        return -1
    return _norm(round(float(text), 2))


def format_amount(amount, currency="ج.م"):
    value = round(max(0.0, _num(amount)), 2)
    whole = int(value)
    cents = int(round((value - whole) * 100))
    if cents == 100:
        whole, cents = whole + 1, 0
    grouped = f"{whole:,}"
    text = grouped if cents == 0 else f"{grouped}.{cents:02d}"
    cur = _text(currency).strip()
    return f"{text} {cur}" if cur else text


# ---------------- تحقق مدخلات المكونات ----------------
def validate_series(value, line=None, nonnegative=False):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 6:
        raise SahlError(
            "الرسم بياخد من سلسلة لـ6 سلاسل: "
            "[{\"عنوان\": \"مبيعات\"، \"قيم\": [10، 20]}]", line)
    out, width, titles = [], None, set()
    for series in value:
        if not isinstance(series, dict):
            raise SahlError(
                "سلسلة رسم لازم قاموس {عنوان، قيم}", line)
        title = _text(series.get("عنوان", series.get("title", "")))
        values = series.get("قيم", series.get("values", []))
        if not title or title in titles:
            raise SahlError(
                "سلسلة رسم من غير عنوان أو عنوانها مكرر", line)
        if not isinstance(values, (list, tuple)) \
                or not 1 <= len(values) <= 12:
            raise SahlError(
                "قيم سلسلة الرسم قائمة من قيمة لـ12 قيمة", line)
        vals = [_norm(_num(v)) for v in values]
        if nonnegative and any(v < 0 for v in vals):
            raise SahlError(
                "الأعمدة المكدسة قيمها ماينفعش تكون سالبة", line)
        if width is None:
            width = len(vals)
        elif len(vals) != width:
            raise SahlError(
                "كل سلاسل الرسم لازم تكون بعدد القيم نفسه", line)
        titles.add(title)
        out.append({"عنوان": title, "قيم": vals})
    return out


def validate_funnel(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 2 <= len(value) <= 8:
        raise SahlError(
            "رسم_قمع بياخد من مرحلتين لـ8 مراحل: "
            "[{\"عنوان\": \"زيارات\"، \"قيمة\": 1000}]", line)
    out, titles = [], set()
    for stage in value:
        if isinstance(stage, dict):
            title = _text(stage.get("عنوان", stage.get("title", "")))
            amount = _num(stage.get("قيمة", stage.get("value", 0)))
        elif isinstance(stage, (list, tuple)) and len(stage) >= 2:
            title, amount = _text(stage[0]), _num(stage[1])
        else:
            raise SahlError(
                "مرحلة قمع لازم {عنوان، قيمة}", line)
        if not title or title in titles:
            raise SahlError(
                "مرحلة قمع من غير عنوان أو عنوانها مكرر", line)
        if amount <= 0:
            raise SahlError("قيمة مرحلة القمع لازم تكون موجبة", line)
        if out and amount > out[-1]["قيمة"]:
            raise SahlError(
                "مراحل القمع لازم تنقص أو تثبت، مش تزيد", line)
        titles.add(title)
        out.append({"عنوان": title, "قيمة": _norm(amount)})
    return out


def validate_heatmap(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 12:
        raise SahlError(
            "رسم_خريطة_حرارة بياخد من صف لـ12 صفاً: "
            "[[1، 5]، [3، 9]]", line)
    out, width = [], None
    for row in value:
        if not isinstance(row, (list, tuple)) \
                or not 1 <= len(row) <= 12:
            raise SahlError(
                "صف خريطة الحرارة قائمة من قيمة لـ12 قيمة", line)
        vals = [_norm(_num(v)) for v in row]
        if width is None:
            width = len(vals)
        elif len(vals) != width:
            raise SahlError(
                "كل صفوف خريطة الحرارة لازم تكون بعرض واحد", line)
        out.append(vals)
    return out


def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def validate_gallery(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 20, "معرض_وسائط", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            path = _text(item.get("صورة",
                                  item.get("image",
                                           item.get("path", ""))))
            caption = _text(item.get("نص", item.get("caption", "")))
        else:
            title, path, caption = _text(item), "", ""
        if not title or title in titles:
            raise SahlError(
                "عنصر معرض من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "صورة": path, "نص": caption})
    return out


def validate_playlist(value, line=None):
    out, titles = [], set()
    for track in _items(value, 1, 50, "قائمة_تشغيل", line):
        if isinstance(track, dict):
            title = _text(track.get("عنوان", track.get("title", "")))
            artist = _text(track.get("فنان",
                                     track.get("artist", "")))
            duration = int(_num(track.get(
                "مدة", track.get("duration", 0))))
        else:
            title, artist, duration = _text(track), "", 0
        if not title or title in titles:
            raise SahlError(
                "مقطع تشغيل من غير عنوان أو عنوانه مكرر", line)
        if duration < 0:
            raise SahlError("مدة مقطع التشغيل ماينفعش تكون سالبة",
                            line)
        titles.add(title)
        out.append({"عنوان": title, "فنان": artist,
                    "مدة": duration})
    return out


def validate_stories(value, line=None):
    out, titles = [], set()
    for item in _items(value, 1, 20, "عارض_قصص", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            text = _text(item.get("نص", item.get("text", "")))
            duration = int(_num(item.get(
                "مدة", item.get("duration", 5))))
        else:
            title, text, duration = _text(item), "", 5
        if not title or title in titles:
            raise SahlError(
                "قصة من غير عنوان أو عنوانها مكرر", line)
        if not 1 <= duration <= 60:
            raise SahlError("مدة القصة من ثانية لـ60 ثانية", line)
        titles.add(title)
        out.append({"عنوان": title, "نص": text, "مدة": duration})
    return out


def validate_glass_stats(value, line=None):
    out, titles = [], set()
    for stat in _items(value, 2, 6, "لوحة_زجاجية_إحصائيات", line):
        if not isinstance(stat, dict):
            raise SahlError(
                "إحصائية زجاجية لازم قاموس {عنوان، قيمة، أيقونة؟}",
                line)
        title = _text(stat.get("عنوان", stat.get("title", "")))
        if not title or title in titles:
            raise SahlError(
                "إحصائية زجاجية من غير عنوان أو عنوانها مكرر", line)
        titles.add(title)
        out.append({
            "عنوان": title,
            "قيمة": stat.get("قيمة", stat.get("value", "")),
            "أيقونة": _text(stat.get("أيقونة",
                                     stat.get("icon", "apps"))),
        })
    return out


def validate_hourly(value, line=None):
    if value is None:
        return []
    out = []
    for item in _items(value, 1, 12, "ساعات الطقس", line):
        if isinstance(item, dict):
            when = _text(item.get("وقت", item.get("time", "")))
            temp = _num(item.get("حرارة", item.get("temp", 0)))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            when, temp = _text(item[0]), _num(item[1])
        else:
            raise SahlError("ساعة طقس لازم {وقت، حرارة}", line)
        if not when:
            raise SahlError("ساعة طقس من غير وقت", line)
        out.append({"وقت": when, "حرارة": _norm(temp)})
    return out


def validate_labels(labels, width, line=None):
    if labels is None:
        return [str(i + 1) for i in range(width)]
    if not isinstance(labels, (list, tuple)) or len(labels) != width:
        raise SahlError(
            "تسميات الرسم لازم تكون بعدد القيم نفسه", line)
    return [_text(x) for x in labels]


def validate_tags(value, maximum, line=None):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise SahlError("حقل_وسوم الوسوم الابتدائية قائمة", line)
    out, seen = [], set()
    for raw in value:
        tag = _text(raw).strip()
        if not tag:
            raise SahlError("وسم فاضي في حقل_وسوم", line)
        if tag.lower() in seen:
            raise SahlError(f"وسم مكرر «{tag}»", line)
        seen.add(tag.lower())
        out.append(tag)
    if len(out) > maximum:
        raise SahlError(
            f"حقل_وسوم آخره {maximum} وسماً", line)
    return out


def validate_steps(value, line=None):
    out, seen = [], set()
    for raw in _items(value, 2, 8, "خطوات_نموذج", line):
        title = _text(raw.get("عنوان", raw.get("title", ""))) \
            if isinstance(raw, dict) else _text(raw)
        if not title or title in seen:
            raise SahlError(
                "خطوة نموذج من غير عنوان أو عنوانها مكرر", line)
        seen.add(title)
        out.append(title)
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_مكدسة", "stacked_value", "stackedValue", 1, 1),
    ("حدث_مكدسة", "update_stacked", "updateStacked", 2, 2),
    ("قيمة_خطوط_متعددة", "multi_line_value", "multiLineValue", 1, 1),
    ("حدث_خطوط_متعددة", "update_multi_line", "updateMultiLine", 2, 2),
    ("قيمة_قمع", "funnel_value", "funnelValue", 1, 1),
    ("حدث_قمع", "update_funnel", "updateFunnel", 2, 2),
    ("نسبة_قمع", "funnel_percent", "funnelPercent", 2, 2),
    ("قيمة_خريطة_حرارة", "heatmap_value", "heatmapValue", 1, 1),
    ("حدث_خريطة_حرارة", "update_heatmap", "updateHeatmap", 2, 2),
    ("قيمة_مدة", "duration_value", "durationValue", 1, 1),
    ("عين_مدة", "set_duration", "setDuration", 2, 2),
    ("زود_مدة", "add_duration", "addDuration", 2, 2),
    ("نص_مدة", "duration_text", "durationText", 1, 1),
    ("قيمة_شهر_سنة", "month_year_value", "monthYearValue", 1, 1),
    ("عين_شهر_سنة", "set_month_year", "setMonthYear", 3, 3),
    ("شهر_سنة_التالي", "next_month_year", "nextMonthYear", 1, 1),
    ("شهر_سنة_السابق", "prev_month_year", "prevMonthYear", 1, 1),
    ("قيمة_هاتف", "phone_value", "phoneValue", 1, 1),
    ("عين_هاتف", "set_phone", "setPhone", 2, 2),
    ("هل_هاتف_حقل_صحيح", "phone_field_valid", "phoneFieldValid", 1, 1),
    ("قيمة_عملة", "currency_value", "currencyValue", 1, 1),
    ("عين_مبلغ_عملة", "set_currency_amount", "setCurrencyAmount", 2, 2),
    ("نص_عملة", "currency_text", "currencyText", 1, 1),
    ("قيمة_وسوم", "tags_value", "tagsValue", 1, 1),
    ("ضف_وسم", "add_tag", "addTag", 2, 2),
    ("احذف_وسم", "remove_tag", "removeTag", 2, 2),
    ("امسح_وسوم", "clear_tags", "clearTags", 1, 1),
    ("قيمة_خطوات", "form_steps_value", "formStepsValue", 1, 1),
    ("التالي_خطوة", "next_form_step", "nextFormStep", 1, 1),
    ("السابق_خطوة", "prev_form_step", "prevFormStep", 1, 1),
    ("عين_خطوة", "set_form_step", "setFormStep", 2, 2),
    ("هل_خطوة_أخيرة", "is_last_form_step", "isLastFormStep", 1, 1),
    ("قيمة_معرض", "gallery_value", "galleryValue", 1, 1),
    ("التالي_معرض", "next_gallery", "nextGallery", 1, 1),
    ("السابق_معرض", "prev_gallery", "prevGallery", 1, 1),
    ("عين_معرض", "set_gallery", "setGallery", 2, 2),
    ("عنصر_معرض", "gallery_item", "galleryItem", 1, 1),
    ("قيمة_قائمة_تشغيل", "playlist_value", "playlistValue", 1, 1),
    ("اختر_مقطع", "select_track", "selectTrack", 2, 2),
    ("التالي_مقطع", "next_track", "nextTrack", 1, 1),
    ("السابق_مقطع", "prev_track", "prevTrack", 1, 1),
    ("مقطع_حالي", "current_track", "currentTrack", 1, 1),
    ("بدل_تكرار_تشغيل", "toggle_playlist_repeat",
     "togglePlaylistRepeat", 1, 1),
    ("بدل_خلط_تشغيل", "toggle_playlist_shuffle",
     "togglePlaylistShuffle", 1, 1),
    ("حالة_تشغيل_قائمة", "playlist_state", "playlistState", 1, 1),
    ("قيمة_قصص", "stories_value", "storiesValue", 1, 1),
    ("التالي_قصة", "next_story", "nextStory", 1, 1),
    ("السابق_قصة", "prev_story", "prevStory", 1, 1),
    ("تقدم_قصص", "advance_stories", "advanceStories", 2, 2),
    ("تقدم_قصة", "story_progress", "storyProgress", 1, 1),
    ("قيمة_طقس_زجاجي", "glass_weather_value", "glassWeatherValue", 1, 1),
    ("حدث_طقس_زجاجي", "update_glass_weather",
     "updateGlassWeather", 3, 3),
    ("قيمة_مشغل_زجاجي", "glass_player_value", "glassPlayerValue", 1, 1),
    ("حالة_مشغل_زجاجي", "glass_player_state", "glassPlayerState", 1, 1),
    ("شغل_مشغل_زجاجي", "play_glass_player", "playGlassPlayer", 1, 1),
    ("اوقف_مشغل_زجاجي", "pause_glass_player", "pauseGlassPlayer", 1, 1),
    ("بدل_مشغل_زجاجي", "toggle_glass_player", "toggleGlassPlayer", 1, 1),
    ("عين_موضع_مشغل_زجاجي", "seek_glass_player", "seekGlassPlayer", 2, 2),
    ("تقدم_مشغل_زجاجي", "advance_glass_player",
     "advanceGlassPlayer", 2, 2),
    ("قيمة_لوحة_زجاجية", "glass_stats_value", "glassStatsValue", 1, 1),
    ("عين_إحصائية_زجاجية", "set_glass_stat", "setGlassStat", 3, 3),
    ("تنسيق_مدة", "format_duration", "formatDuration", 1, 1),
    ("هل_هاتف_مصري", "is_egyptian_phone", "isEgyptianPhone", 1, 1),
    ("تنسيق_هاتف_مصري", "format_egyptian_phone",
     "formatEgyptianPhone", 1, 1),
    ("قراءة_مبلغ", "parse_amount", "parseAmount", 1, 1),
    ("تنسيق_مبلغ", "format_amount", "formatAmount", 1, 2),
    ("مكونات_أندرويد٤١", "android41_components",
     "android41Components", 0, 0),
]
WAVE41_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE41_ARITY[_ar] = (_lo, _hi, f"SahlWave41.{_java}")
    WAVE41_ARITY[_en] = (_lo, _hi, f"SahlWave41.{_java}")

_CONTAINER_SPECS = [
    ("رسم_أعمدة_مكدسة", "stacked_bar_chart", "stackedBarChart"),
    ("رسم_خطوط_متعددة", "multi_line_chart", "multiLineChart"),
    ("رسم_قمع", "funnel_chart", "funnelChart"),
    ("رسم_خريطة_حرارة", "heatmap_chart", "heatmapChart"),
    ("منتقي_مدة", "duration_picker", "durationPicker"),
    ("منتقي_شهر_سنة", "month_year_picker", "monthYearPicker"),
    ("حقل_هاتف", "phone_input", "phoneInput"),
    ("حقل_عملة", "currency_input", "currencyInput"),
    ("حقل_وسوم", "tags_input", "tagsInput"),
    ("خطوات_نموذج", "form_steps", "formSteps"),
    ("معرض_وسائط", "media_gallery", "mediaGallery"),
    ("قائمة_تشغيل", "playlist", "playlist"),
    ("عارض_قصص", "story_viewer", "storyViewer"),
    ("بطاقة_طقس_زجاجية", "glass_weather_card", "glassWeatherCard"),
    ("مشغل_زجاجي", "glass_player", "glassPlayer"),
    ("لوحة_زجاجية_إحصائيات", "glass_stats_panel", "glassStatsPanel"),
]
WAVE41_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE41_CONTAINER[_ar] = f"SahlWave41.{_java}"
    WAVE41_CONTAINER[_en] = f"SahlWave41.{_java}"
ANDROID41_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave41(stmts, errors):
    """فحص دلالي للحرفيات: سلاسل/قمع/حرارة/معرض/تشغيل/قصص/زجاج."""
    list_checks = {
        "رسم_أعمدة_مكدسة": lambda v, ln: validate_series(
            v, ln, nonnegative=True),
        "stacked_bar_chart": lambda v, ln: validate_series(
            v, ln, nonnegative=True),
        "رسم_خطوط_متعددة": validate_series,
        "multi_line_chart": validate_series,
        "رسم_قمع": validate_funnel, "funnel_chart": validate_funnel,
        "رسم_خريطة_حرارة": validate_heatmap,
        "heatmap_chart": validate_heatmap,
        "معرض_وسائط": validate_gallery,
        "media_gallery": validate_gallery,
        "قائمة_تشغيل": validate_playlist, "playlist": validate_playlist,
        "عارض_قصص": validate_stories, "story_viewer": validate_stories,
        "لوحة_زجاجية_إحصائيات": validate_glass_stats,
        "glass_stats_panel": validate_glass_stats,
        "خطوات_نموذج": validate_steps, "form_steps": validate_steps,
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in list_checks and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            list_checks[name](lit, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("منتقي_شهر_سنة", "month_year_picker") \
                        and len(args) > 1:
                    month = _literal(args[1])
                    if isinstance(month, (int, float)) \
                            and not 1 <= month <= 12:
                        errors.append(SahlError(
                            "منتقي_شهر_سنة الشهر من 1 لـ12", node[3]))
                if name in ("حقل_وسوم", "tags_input") and len(args) > 2:
                    maximum = _literal(args[2])
                    if isinstance(maximum, (int, float)) \
                            and not 1 <= maximum <= 30:
                        errors.append(SahlError(
                            "حقل_وسوم الحد الأقصى من 1 لـ30", node[3]))


def make_wave41_builtins(out=None, call_value=None):
    """مفسر: حالة مكونات حقيقية + معاينة نصية؛ رسم/صور/مؤقت APK بس."""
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
        h = {"__ui41": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui41") in kinds:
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

    def set_value(h, key, value, line):
        if h.get(key) != value:
            h[key] = value
            fire(h, value, line)
        return value

    def getter(kind, name, key="value"):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            return as_handle(a[0], (kind,), name, line)[key]
        return fn

    def index_of(titles, value, name, line, label):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(titles) - 1, int(_num(value))))

    # ---------- رسوم ----------
    def series_chart(kind, label, nonnegative):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 2, kind, line)
            series = validate_series(a[0], line, nonnegative)
            labels = validate_labels(
                a[1] if len(a) > 1 else None,
                len(series[0]["قيم"]), line)
            show(f"[{label}: {len(series)} سلسلة]")
            return handle(kind, value=series, labels=labels, __cb=cb)
        return make

    def series_update(kind, name, nonnegative):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            series = validate_series(a[1], line, nonnegative)
            if len(series[0]["قيم"]) != len(h["labels"]):
                raise SahlError(
                    f"{name} عدد القيم لازم يفضل زي الإنشاء", line)
            h["value"] = series
            fire(h, [dict(s, قيم=list(s["قيم"])) for s in series],
                 line)
            return [dict(s, قيم=list(s["قيم"])) for s in series]
        return fn

    def series_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(s, قيم=list(s["قيم"])) for s in h["value"]]
        return fn

    def b_funnel(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "رسم_قمع", line)
        stages = validate_funnel(a[0], line)
        show(f"[رسم قمع: {len(stages)} مرحلة]")
        return handle("رسم_قمع", value=stages, __cb=cb)

    def b_funnel_value(a, line):
        arity(a, 1, 1, "قيمة_قمع", line)
        h = as_handle(a[0], ("رسم_قمع",), "قيمة_قمع", line)
        return [dict(s) for s in h["value"]]

    def b_funnel_update(a, line):
        arity(a, 2, 2, "حدث_قمع", line)
        h = as_handle(a[0], ("رسم_قمع",), "حدث_قمع", line)
        h["value"] = validate_funnel(a[1], line)
        fire(h, [dict(s) for s in h["value"]], line)
        return [dict(s) for s in h["value"]]

    def b_funnel_percent(a, line):
        arity(a, 2, 2, "نسبة_قمع", line)
        h = as_handle(a[0], ("رسم_قمع",), "نسبة_قمع", line)
        idx = index_of([s["عنوان"] for s in h["value"]], a[1],
                       "نسبة_قمع", line, "مرحلة قمع")
        first = h["value"][0]["قيمة"]
        return _norm(math.floor(
            h["value"][idx]["قيمة"] / first * 1000 + 0.5) / 10)

    def b_heatmap(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "رسم_خريطة_حرارة", line)
        matrix = validate_heatmap(a[0], line)
        labels = validate_labels(a[1] if len(a) > 1 else None,
                                 len(matrix), line)
        show(f"[خريطة حرارة: {len(matrix)}×{len(matrix[0])}]")
        return handle("رسم_خريطة_حرارة", value=matrix,
                      labels=labels, __cb=cb)

    def b_heatmap_value(a, line):
        arity(a, 1, 1, "قيمة_خريطة_حرارة", line)
        h = as_handle(a[0], ("رسم_خريطة_حرارة",),
                      "قيمة_خريطة_حرارة", line)
        return [list(r) for r in h["value"]]

    def b_heatmap_update(a, line):
        arity(a, 2, 2, "حدث_خريطة_حرارة", line)
        h = as_handle(a[0], ("رسم_خريطة_حرارة",),
                      "حدث_خريطة_حرارة", line)
        matrix = validate_heatmap(a[1], line)
        if len(matrix) != len(h["value"]) \
                or len(matrix[0]) != len(h["value"][0]):
            raise SahlError(
                "حدث_خريطة_حرارة الأبعاد لازم تفضل زي الإنشاء", line)
        h["value"] = matrix
        fire(h, [list(r) for r in matrix], line)
        return [list(r) for r in matrix]

    # ---------- منتقيات ونماذج ----------
    def b_duration(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "منتقي_مدة", line)
        seconds = int(_clamp(a[1], 0, 86400)) if len(a) > 1 else 0
        show(f"[منتقي مدة: {_text(a[0])} {format_duration(seconds)}]")
        return handle("منتقي_مدة", title=_text(a[0]),
                      value=seconds, __cb=cb)

    def b_duration_set(a, line):
        arity(a, 2, 2, "عين_مدة", line)
        h = as_handle(a[0], ("منتقي_مدة",), "عين_مدة", line)
        return set_value(h, "value",
                         int(_clamp(a[1], 0, 86400)), line)

    def b_duration_add(a, line):
        arity(a, 2, 2, "زود_مدة", line)
        h = as_handle(a[0], ("منتقي_مدة",), "زود_مدة", line)
        return set_value(
            h, "value",
            int(_clamp(h["value"] + int(_num(a[1])), 0, 86400)),
            line)

    def b_duration_text(a, line):
        arity(a, 1, 1, "نص_مدة", line)
        h = as_handle(a[0], ("منتقي_مدة",), "نص_مدة", line)
        return format_duration(h["value"])

    def b_month_year(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "منتقي_شهر_سنة", line)
        year, month = int(_num(a[0])), int(_num(a[1]))
        if not 1 <= month <= 12:
            raise SahlError("منتقي_شهر_سنة الشهر من 1 لـ12", line)
        show(f"[منتقي شهر/سنة: {year}-{month:02d}]")
        return handle("منتقي_شهر_سنة", year=year, month=month,
                      value=f"{year}-{month:02d}", __cb=cb)

    def month_year_set(h, year, month, line):
        total = year * 12 + (month - 1)
        h["year"], h["month"] = total // 12, total % 12 + 1
        return set_value(
            h, "value", f"{h['year']}-{h['month']:02d}", line)

    def b_month_year_set(a, line):
        arity(a, 3, 3, "عين_شهر_سنة", line)
        h = as_handle(a[0], ("منتقي_شهر_سنة",), "عين_شهر_سنة", line)
        month = int(_num(a[2]))
        if not 1 <= month <= 12:
            raise SahlError("عين_شهر_سنة الشهر من 1 لـ12", line)
        return month_year_set(h, int(_num(a[1])), month, line)

    def month_year_step(delta, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("منتقي_شهر_سنة",), name, line)
            return month_year_set(h, h["year"],
                                  h["month"] + delta, line)
        return fn

    def b_phone(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "حقل_هاتف", line)
        digits = _phone_digits(a[1]) if len(a) > 1 else ""
        show(f"[حقل هاتف: {_text(a[0])}]")
        return handle("حقل_هاتف", title=_text(a[0]), value=digits,
                      __cb=cb)

    def b_phone_set(a, line):
        arity(a, 2, 2, "عين_هاتف", line)
        h = as_handle(a[0], ("حقل_هاتف",), "عين_هاتف", line)
        return set_value(h, "value", _phone_digits(a[1]), line)

    def b_phone_valid(a, line):
        arity(a, 1, 1, "هل_هاتف_حقل_صحيح", line)
        h = as_handle(a[0], ("حقل_هاتف",), "هل_هاتف_حقل_صحيح", line)
        return is_egyptian_phone(h["value"])

    def b_currency(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حقل_عملة", line)
        amount = parse_amount(a[1]) if len(a) > 1 else 0
        if amount == -1:
            raise SahlError(
                f"حقل_عملة مبلغ مش مفهوم «{_text(a[1])}»", line)
        currency = _text(a[2]).strip() if len(a) > 2 else "ج.م"
        show(f"[حقل عملة: {_text(a[0])}]")
        return handle("حقل_عملة", title=_text(a[0]), value=amount,
                      currency=currency or "ج.م", __cb=cb)

    def b_currency_set(a, line):
        arity(a, 2, 2, "عين_مبلغ_عملة", line)
        h = as_handle(a[0], ("حقل_عملة",), "عين_مبلغ_عملة", line)
        amount = parse_amount(a[1])
        if amount == -1:
            raise SahlError(
                f"عين_مبلغ_عملة مبلغ مش مفهوم «{_text(a[1])}»", line)
        return set_value(h, "value", amount, line)

    def b_currency_text(a, line):
        arity(a, 1, 1, "نص_عملة", line)
        h = as_handle(a[0], ("حقل_عملة",), "نص_عملة", line)
        return format_amount(h["value"], h["currency"])

    def b_tags(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "حقل_وسوم", line)
        maximum = int(_num(a[2])) if len(a) > 2 else 10
        if not 1 <= maximum <= 30:
            raise SahlError("حقل_وسوم الحد الأقصى من 1 لـ30", line)
        tags = validate_tags(a[1] if len(a) > 1 else None,
                             maximum, line)
        show(f"[حقل وسوم: {_text(a[0])}]")
        return handle("حقل_وسوم", title=_text(a[0]), value=tags,
                      maximum=maximum, __cb=cb)

    def b_tags_value(a, line):
        arity(a, 1, 1, "قيمة_وسوم", line)
        return list(as_handle(a[0], ("حقل_وسوم",),
                              "قيمة_وسوم", line)["value"])

    def b_tag_add(a, line):
        arity(a, 2, 2, "ضف_وسم", line)
        h = as_handle(a[0], ("حقل_وسوم",), "ضف_وسم", line)
        tag = _text(a[1]).strip()
        if not tag:
            raise SahlError("ضف_وسم وسم فاضي", line)
        if any(t.lower() == tag.lower() for t in h["value"]):
            raise SahlError(f"وسم موجود أصلاً «{tag}»", line)
        if len(h["value"]) >= h["maximum"]:
            raise SahlError(
                f"حقل_وسوم وصل لآخره {h['maximum']} وسماً", line)
        h["value"] = h["value"] + [tag]
        fire(h, list(h["value"]), line)
        return list(h["value"])

    def b_tag_remove(a, line):
        arity(a, 2, 2, "احذف_وسم", line)
        h = as_handle(a[0], ("حقل_وسوم",), "احذف_وسم", line)
        tag = _text(a[1]).strip()
        kept = [t for t in h["value"] if t.lower() != tag.lower()]
        if len(kept) == len(h["value"]):
            raise SahlError(f"وسم مش موجود «{tag}»", line)
        h["value"] = kept
        fire(h, list(kept), line)
        return list(kept)

    def b_tags_clear(a, line):
        arity(a, 1, 1, "امسح_وسوم", line)
        h = as_handle(a[0], ("حقل_وسوم",), "امسح_وسوم", line)
        if h["value"]:
            h["value"] = []
            fire(h, [], line)
        return []

    def b_steps(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "خطوات_نموذج", line)
        steps = validate_steps(a[0], line)
        current = int(_clamp(a[1], 0, len(steps) - 1)) \
            if len(a) > 1 else 0
        show("[خطوات نموذج: " + "، ".join(steps) + "]")
        return handle("خطوات_نموذج", steps=steps, value=current,
                      __cb=cb)

    def step_set(h, idx, line):
        return set_value(
            h, "value",
            max(0, min(len(h["steps"]) - 1, idx)), line)

    def b_step_next(a, line):
        arity(a, 1, 1, "التالي_خطوة", line)
        h = as_handle(a[0], ("خطوات_نموذج",), "التالي_خطوة", line)
        return step_set(h, h["value"] + 1, line)

    def b_step_prev(a, line):
        arity(a, 1, 1, "السابق_خطوة", line)
        h = as_handle(a[0], ("خطوات_نموذج",), "السابق_خطوة", line)
        return step_set(h, h["value"] - 1, line)

    def b_step_set(a, line):
        arity(a, 2, 2, "عين_خطوة", line)
        h = as_handle(a[0], ("خطوات_نموذج",), "عين_خطوة", line)
        idx = index_of(h["steps"], a[1], "عين_خطوة", line, "خطوة")
        return step_set(h, idx, line)

    def b_step_last(a, line):
        arity(a, 1, 1, "هل_خطوة_أخيرة", line)
        h = as_handle(a[0], ("خطوات_نموذج",), "هل_خطوة_أخيرة", line)
        return h["value"] == len(h["steps"]) - 1

    # ---------- وسائط وزجاج ----------
    def b_gallery(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "معرض_وسائط", line)
        items = validate_gallery(a[0], line)
        current = int(_clamp(a[1], 0, len(items) - 1)) \
            if len(a) > 1 else 0
        show(f"[معرض وسائط: {len(items)} عنصر]")
        return handle("معرض_وسائط", items=items, value=current,
                      __cb=cb)

    def gallery_step(delta, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("معرض_وسائط",), name, line)
            return set_value(
                h, "value",
                (h["value"] + delta) % len(h["items"]), line)
        return fn

    def b_gallery_set(a, line):
        arity(a, 2, 2, "عين_معرض", line)
        h = as_handle(a[0], ("معرض_وسائط",), "عين_معرض", line)
        idx = index_of([i["عنوان"] for i in h["items"]], a[1],
                       "عين_معرض", line, "عنصر معرض")
        return set_value(h, "value", idx, line)

    def b_gallery_item(a, line):
        arity(a, 1, 1, "عنصر_معرض", line)
        h = as_handle(a[0], ("معرض_وسائط",), "عنصر_معرض", line)
        return dict(h["items"][h["value"]])

    def b_playlist(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "قائمة_تشغيل", line)
        tracks = validate_playlist(a[0], line)
        current = int(_clamp(a[1], 0, len(tracks) - 1)) \
            if len(a) > 1 else 0
        show(f"[قائمة تشغيل: {len(tracks)} مقطع]")
        return handle("قائمة_تشغيل", tracks=tracks, value=current,
                      repeat=False, shuffle=False, __cb=cb)

    def b_track_select(a, line):
        arity(a, 2, 2, "اختر_مقطع", line)
        h = as_handle(a[0], ("قائمة_تشغيل",), "اختر_مقطع", line)
        idx = index_of([t["عنوان"] for t in h["tracks"]], a[1],
                       "اختر_مقطع", line, "مقطع")
        return set_value(h, "value", idx, line)

    def b_track_next(a, line):
        arity(a, 1, 1, "التالي_مقطع", line)
        h = as_handle(a[0], ("قائمة_تشغيل",), "التالي_مقطع", line)
        n = len(h["tracks"])
        if h["shuffle"] and n > 1:
            idx = (h["value"] * 7 + 3) % n
            if idx == h["value"]:
                idx = (idx + 1) % n
            return set_value(h, "value", idx, line)
        if h["value"] >= n - 1 and not h["repeat"]:
            return h["value"]
        return set_value(h, "value", (h["value"] + 1) % n, line)

    def b_track_prev(a, line):
        arity(a, 1, 1, "السابق_مقطع", line)
        h = as_handle(a[0], ("قائمة_تشغيل",), "السابق_مقطع", line)
        if h["value"] <= 0 and not h["repeat"]:
            return h["value"]
        return set_value(h, "value",
                         (h["value"] - 1) % len(h["tracks"]), line)

    def b_track_current(a, line):
        arity(a, 1, 1, "مقطع_حالي", line)
        h = as_handle(a[0], ("قائمة_تشغيل",), "مقطع_حالي", line)
        return dict(h["tracks"][h["value"]])

    def playlist_toggle(key, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("قائمة_تشغيل",), name, line)
            h[key] = not h[key]
            return h[key]
        return fn

    def b_playlist_state(a, line):
        arity(a, 1, 1, "حالة_تشغيل_قائمة", line)
        h = as_handle(a[0], ("قائمة_تشغيل",),
                      "حالة_تشغيل_قائمة", line)
        return {"تكرار": h["repeat"], "خلط": h["shuffle"]}

    def b_stories(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "عارض_قصص", line)
        items = validate_stories(a[0], line)
        show(f"[عارض قصص: {len(items)} قصة]")
        return handle("عارض_قصص", items=items, value=0,
                      elapsed=0, __cb=cb)

    def story_set(h, idx, line):
        idx = max(0, min(len(h["items"]) - 1, idx))
        h["elapsed"] = 0
        return set_value(h, "value", idx, line)

    def b_story_next(a, line):
        arity(a, 1, 1, "التالي_قصة", line)
        h = as_handle(a[0], ("عارض_قصص",), "التالي_قصة", line)
        return story_set(h, h["value"] + 1, line)

    def b_story_prev(a, line):
        arity(a, 1, 1, "السابق_قصة", line)
        h = as_handle(a[0], ("عارض_قصص",), "السابق_قصة", line)
        return story_set(h, h["value"] - 1, line)

    def b_stories_advance(a, line):
        arity(a, 2, 2, "تقدم_قصص", line)
        h = as_handle(a[0], ("عارض_قصص",), "تقدم_قصص", line)
        h["elapsed"] += max(0, _num(a[1]))
        while h["elapsed"] >= h["items"][h["value"]]["مدة"]:
            if h["value"] >= len(h["items"]) - 1:
                h["elapsed"] = h["items"][h["value"]]["مدة"]
                break
            h["elapsed"] -= h["items"][h["value"]]["مدة"]
            h["value"] += 1
            fire(h, h["value"], line)
        return h["value"]

    def b_story_progress(a, line):
        arity(a, 1, 1, "تقدم_قصة", line)
        h = as_handle(a[0], ("عارض_قصص",), "تقدم_قصة", line)
        return _norm(round(min(
            1.0, h["elapsed"] / h["items"][h["value"]]["مدة"]), 4))

    def b_weather(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 4, "بطاقة_طقس_زجاجية", line)
        hourly = validate_hourly(a[3] if len(a) > 3 else None, line)
        show(f"[بطاقة طقس زجاجية: {_text(a[0])}]")
        return handle("بطاقة_طقس_زجاجية", city=_text(a[0]),
                      temp=_norm(_num(a[1])),
                      condition=_text(a[2]), hourly=hourly,
                      __cb=cb)

    def b_weather_value(a, line):
        arity(a, 1, 1, "قيمة_طقس_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_طقس_زجاجية",),
                      "قيمة_طقس_زجاجي", line)
        return {"مدينة": h["city"], "حرارة": h["temp"],
                "حالة": h["condition"],
                "ساعات": [dict(x) for x in h["hourly"]]}

    def b_weather_update(a, line):
        arity(a, 3, 3, "حدث_طقس_زجاجي", line)
        h = as_handle(a[0], ("بطاقة_طقس_زجاجية",),
                      "حدث_طقس_زجاجي", line)
        h["temp"], h["condition"] = _norm(_num(a[1])), _text(a[2])
        fire(h, b_weather_value([h], line), line)
        return b_weather_value([h], line)

    def b_glass_player(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 3, "مشغل_زجاجي", line)
        duration = int(_num(a[2]))
        if duration <= 0:
            raise SahlError(
                "مشغل_زجاجي المدة بالثواني لازم تكون موجبة", line)
        show(f"[مشغل زجاجي: {_text(a[0])}]")
        return handle("مشغل_زجاجي", title=_text(a[0]),
                      artist=_text(a[1]), duration=duration,
                      value=0, state="موقوف", __cb=cb)

    def player_state(h, state, line):
        if h["state"] != state:
            h["state"] = state
            fire(h, state, line)
        return state

    def b_player_play(a, line):
        arity(a, 1, 1, "شغل_مشغل_زجاجي", line)
        h = as_handle(a[0], ("مشغل_زجاجي",), "شغل_مشغل_زجاجي", line)
        if h["state"] == "خلص":
            h["value"] = 0
        return player_state(h, "شغال", line)

    def b_player_pause(a, line):
        arity(a, 1, 1, "اوقف_مشغل_زجاجي", line)
        h = as_handle(a[0], ("مشغل_زجاجي",), "اوقف_مشغل_زجاجي", line)
        return player_state(h, "موقوف", line) \
            if h["state"] == "شغال" else h["state"]

    def b_player_toggle(a, line):
        arity(a, 1, 1, "بدل_مشغل_زجاجي", line)
        h = as_handle(a[0], ("مشغل_زجاجي",), "بدل_مشغل_زجاجي", line)
        return b_player_pause(a, line) if h["state"] == "شغال" \
            else b_player_play(a, line)

    def b_player_seek(a, line):
        arity(a, 2, 2, "عين_موضع_مشغل_زجاجي", line)
        h = as_handle(a[0], ("مشغل_زجاجي",),
                      "عين_موضع_مشغل_زجاجي", line)
        h["value"] = int(_clamp(a[1], 0, h["duration"]))
        if h["value"] < h["duration"] and h["state"] == "خلص":
            h["state"] = "موقوف"
        return h["value"]

    def b_player_advance(a, line):
        arity(a, 2, 2, "تقدم_مشغل_زجاجي", line)
        h = as_handle(a[0], ("مشغل_زجاجي",), "تقدم_مشغل_زجاجي", line)
        if h["state"] == "شغال":
            h["value"] = min(h["duration"],
                             h["value"] + max(0, int(_num(a[1]))))
            if h["value"] >= h["duration"]:
                player_state(h, "خلص", line)
        return h["value"]

    def b_glass_stats(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_زجاجية_إحصائيات", line)
        stats = validate_glass_stats(a[0], line)
        show(f"[لوحة زجاجية: {len(stats)} إحصائية]")
        return handle("لوحة_زجاجية_إحصائيات", stats=stats, __cb=cb)

    def b_glass_stats_value(a, line):
        arity(a, 1, 1, "قيمة_لوحة_زجاجية", line)
        h = as_handle(a[0], ("لوحة_زجاجية_إحصائيات",),
                      "قيمة_لوحة_زجاجية", line)
        return [dict(s) for s in h["stats"]]

    def b_glass_stat_set(a, line):
        arity(a, 3, 3, "عين_إحصائية_زجاجية", line)
        h = as_handle(a[0], ("لوحة_زجاجية_إحصائيات",),
                      "عين_إحصائية_زجاجية", line)
        idx = index_of([s["عنوان"] for s in h["stats"]], a[1],
                       "عين_إحصائية_زجاجية", line, "إحصائية")
        if h["stats"][idx]["قيمة"] != a[2]:
            h["stats"][idx]["قيمة"] = a[2]
            fire(h, [dict(s) for s in h["stats"]], line)
        return [dict(s) for s in h["stats"]]

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "رسم_أعمدة_مكدسة": series_chart("رسم_أعمدة_مكدسة",
                                        "أعمدة مكدسة", True),
        "stacked_bar_chart": series_chart("رسم_أعمدة_مكدسة",
                                          "أعمدة مكدسة", True),
        "رسم_خطوط_متعددة": series_chart("رسم_خطوط_متعددة",
                                         "خطوط متعددة", False),
        "multi_line_chart": series_chart("رسم_خطوط_متعددة",
                                         "خطوط متعددة", False),
        "رسم_قمع": b_funnel, "funnel_chart": b_funnel,
        "رسم_خريطة_حرارة": b_heatmap, "heatmap_chart": b_heatmap,
        "منتقي_مدة": b_duration, "duration_picker": b_duration,
        "منتقي_شهر_سنة": b_month_year,
        "month_year_picker": b_month_year,
        "حقل_هاتف": b_phone, "phone_input": b_phone,
        "حقل_عملة": b_currency, "currency_input": b_currency,
        "حقل_وسوم": b_tags, "tags_input": b_tags,
        "خطوات_نموذج": b_steps, "form_steps": b_steps,
        "معرض_وسائط": b_gallery, "media_gallery": b_gallery,
        "قائمة_تشغيل": b_playlist, "playlist": b_playlist,
        "عارض_قصص": b_stories, "story_viewer": b_stories,
        "بطاقة_طقس_زجاجية": b_weather,
        "glass_weather_card": b_weather,
        "مشغل_زجاجي": b_glass_player, "glass_player": b_glass_player,
        "لوحة_زجاجية_إحصائيات": b_glass_stats,
        "glass_stats_panel": b_glass_stats,
        "قيمة_مكدسة": series_value("رسم_أعمدة_مكدسة", "قيمة_مكدسة"),
        "stacked_value": series_value("رسم_أعمدة_مكدسة",
                                      "stacked_value"),
        "حدث_مكدسة": series_update("رسم_أعمدة_مكدسة", "حدث_مكدسة",
                                   True),
        "update_stacked": series_update("رسم_أعمدة_مكدسة",
                                        "update_stacked", True),
        "قيمة_خطوط_متعددة": series_value("رسم_خطوط_متعددة",
                                          "قيمة_خطوط_متعددة"),
        "multi_line_value": series_value("رسم_خطوط_متعددة",
                                         "multi_line_value"),
        "حدث_خطوط_متعددة": series_update("رسم_خطوط_متعددة",
                                          "حدث_خطوط_متعددة", False),
        "update_multi_line": series_update("رسم_خطوط_متعددة",
                                           "update_multi_line", False),
        "قيمة_قمع": b_funnel_value, "funnel_value": b_funnel_value,
        "حدث_قمع": b_funnel_update, "update_funnel": b_funnel_update,
        "نسبة_قمع": b_funnel_percent,
        "funnel_percent": b_funnel_percent,
        "قيمة_خريطة_حرارة": b_heatmap_value,
        "heatmap_value": b_heatmap_value,
        "حدث_خريطة_حرارة": b_heatmap_update,
        "update_heatmap": b_heatmap_update,
        "قيمة_مدة": getter("منتقي_مدة", "قيمة_مدة"),
        "duration_value": getter("منتقي_مدة", "duration_value"),
        "عين_مدة": b_duration_set, "set_duration": b_duration_set,
        "زود_مدة": b_duration_add, "add_duration": b_duration_add,
        "نص_مدة": b_duration_text, "duration_text": b_duration_text,
        "قيمة_شهر_سنة": getter("منتقي_شهر_سنة", "قيمة_شهر_سنة"),
        "month_year_value": getter("منتقي_شهر_سنة",
                                   "month_year_value"),
        "عين_شهر_سنة": b_month_year_set,
        "set_month_year": b_month_year_set,
        "شهر_سنة_التالي": month_year_step(1, "شهر_سنة_التالي"),
        "next_month_year": month_year_step(1, "next_month_year"),
        "شهر_سنة_السابق": month_year_step(-1, "شهر_سنة_السابق"),
        "prev_month_year": month_year_step(-1, "prev_month_year"),
        "قيمة_هاتف": getter("حقل_هاتف", "قيمة_هاتف"),
        "phone_value": getter("حقل_هاتف", "phone_value"),
        "عين_هاتف": b_phone_set, "set_phone": b_phone_set,
        "هل_هاتف_حقل_صحيح": b_phone_valid,
        "phone_field_valid": b_phone_valid,
        "قيمة_عملة": getter("حقل_عملة", "قيمة_عملة"),
        "currency_value": getter("حقل_عملة", "currency_value"),
        "عين_مبلغ_عملة": b_currency_set,
        "set_currency_amount": b_currency_set,
        "نص_عملة": b_currency_text, "currency_text": b_currency_text,
        "قيمة_وسوم": b_tags_value, "tags_value": b_tags_value,
        "ضف_وسم": b_tag_add, "add_tag": b_tag_add,
        "احذف_وسم": b_tag_remove, "remove_tag": b_tag_remove,
        "امسح_وسوم": b_tags_clear, "clear_tags": b_tags_clear,
        "قيمة_خطوات": getter("خطوات_نموذج", "قيمة_خطوات"),
        "form_steps_value": getter("خطوات_نموذج",
                                   "form_steps_value"),
        "التالي_خطوة": b_step_next, "next_form_step": b_step_next,
        "السابق_خطوة": b_step_prev, "prev_form_step": b_step_prev,
        "عين_خطوة": b_step_set, "set_form_step": b_step_set,
        "هل_خطوة_أخيرة": b_step_last,
        "is_last_form_step": b_step_last,
        "قيمة_معرض": getter("معرض_وسائط", "قيمة_معرض"),
        "gallery_value": getter("معرض_وسائط", "gallery_value"),
        "التالي_معرض": gallery_step(1, "التالي_معرض"),
        "next_gallery": gallery_step(1, "next_gallery"),
        "السابق_معرض": gallery_step(-1, "السابق_معرض"),
        "prev_gallery": gallery_step(-1, "prev_gallery"),
        "عين_معرض": b_gallery_set, "set_gallery": b_gallery_set,
        "عنصر_معرض": b_gallery_item, "gallery_item": b_gallery_item,
        "قيمة_قائمة_تشغيل": getter("قائمة_تشغيل",
                                    "قيمة_قائمة_تشغيل"),
        "playlist_value": getter("قائمة_تشغيل", "playlist_value"),
        "اختر_مقطع": b_track_select, "select_track": b_track_select,
        "التالي_مقطع": b_track_next, "next_track": b_track_next,
        "السابق_مقطع": b_track_prev, "prev_track": b_track_prev,
        "مقطع_حالي": b_track_current,
        "current_track": b_track_current,
        "بدل_تكرار_تشغيل": playlist_toggle("repeat",
                                            "بدل_تكرار_تشغيل"),
        "toggle_playlist_repeat": playlist_toggle(
            "repeat", "toggle_playlist_repeat"),
        "بدل_خلط_تشغيل": playlist_toggle("shuffle",
                                          "بدل_خلط_تشغيل"),
        "toggle_playlist_shuffle": playlist_toggle(
            "shuffle", "toggle_playlist_shuffle"),
        "حالة_تشغيل_قائمة": b_playlist_state,
        "playlist_state": b_playlist_state,
        "قيمة_قصص": getter("عارض_قصص", "قيمة_قصص"),
        "stories_value": getter("عارض_قصص", "stories_value"),
        "التالي_قصة": b_story_next, "next_story": b_story_next,
        "السابق_قصة": b_story_prev, "prev_story": b_story_prev,
        "تقدم_قصص": b_stories_advance,
        "advance_stories": b_stories_advance,
        "تقدم_قصة": b_story_progress,
        "story_progress": b_story_progress,
        "قيمة_طقس_زجاجي": b_weather_value,
        "glass_weather_value": b_weather_value,
        "حدث_طقس_زجاجي": b_weather_update,
        "update_glass_weather": b_weather_update,
        "قيمة_مشغل_زجاجي": getter("مشغل_زجاجي", "قيمة_مشغل_زجاجي"),
        "glass_player_value": getter("مشغل_زجاجي",
                                     "glass_player_value"),
        "حالة_مشغل_زجاجي": getter("مشغل_زجاجي",
                                   "حالة_مشغل_زجاجي", "state"),
        "glass_player_state": getter("مشغل_زجاجي",
                                     "glass_player_state", "state"),
        "شغل_مشغل_زجاجي": b_player_play,
        "play_glass_player": b_player_play,
        "اوقف_مشغل_زجاجي": b_player_pause,
        "pause_glass_player": b_player_pause,
        "بدل_مشغل_زجاجي": b_player_toggle,
        "toggle_glass_player": b_player_toggle,
        "عين_موضع_مشغل_زجاجي": b_player_seek,
        "seek_glass_player": b_player_seek,
        "تقدم_مشغل_زجاجي": b_player_advance,
        "advance_glass_player": b_player_advance,
        "قيمة_لوحة_زجاجية": b_glass_stats_value,
        "glass_stats_value": b_glass_stats_value,
        "عين_إحصائية_زجاجية": b_glass_stat_set,
        "set_glass_stat": b_glass_stat_set,
        "تنسيق_مدة": pure(format_duration, 1, 1, "تنسيق_مدة"),
        "format_duration": pure(format_duration, 1, 1,
                                "format_duration"),
        "هل_هاتف_مصري": pure(is_egyptian_phone, 1, 1,
                              "هل_هاتف_مصري"),
        "is_egyptian_phone": pure(is_egyptian_phone, 1, 1,
                                  "is_egyptian_phone"),
        "تنسيق_هاتف_مصري": pure(format_egyptian_phone, 1, 1,
                                 "تنسيق_هاتف_مصري"),
        "format_egyptian_phone": pure(format_egyptian_phone, 1, 1,
                                      "format_egyptian_phone"),
        "قراءة_مبلغ": pure(parse_amount, 1, 1, "قراءة_مبلغ"),
        "parse_amount": pure(parse_amount, 1, 1, "parse_amount"),
        "تنسيق_مبلغ": pure(format_amount, 1, 2, "تنسيق_مبلغ"),
        "format_amount": pure(format_amount, 1, 2, "format_amount"),
        "مكونات_أندرويد٤١": lambda a, line: (
            arity(a, 0, 0, "مكونات_أندرويد٤١", line)
            or list(ANDROID41_COMPONENTS)),
        "android41_components": lambda a, line: (
            arity(a, 0, 0, "android41_components", line)
            or list(ANDROID41_COMPONENTS)),
    }
    return builtins
