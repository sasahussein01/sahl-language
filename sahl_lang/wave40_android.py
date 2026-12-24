"""موجة 40 — أندرويد وتصميم: رسوم متقدمة وتقويم وكانبان وملفات ووسائط.

نفس الدلالات في runtime/com/sahl/runtime/SahlWave40.java:
- رسوم متقدمة: رادار، تشتت، شموع OHLC، منطقة (الأساسي
  رسم_بياني أعمدة/خط/دائري موجود قبل كده ومش مكرر).
- عرض تقويم شهري بشبكة أيام وأيام معلّمة (منتقي_تاريخ موجة 37
  منتقي نظامي، وتقويم_شهر بيانات بس — ده عرض تفاعلي).
- لوحة كانبان بنقل بطاقات بين أعمدة، متصفح ملفات بشجرة
  مجلدات معطاة، تحكم وسائط (تشغيل/إيقاف/التالي/السابق/تقديم)،
  موجة صوتية بتقدم قابل للسحب، جدول بيانات بترتيب أعمدة،
  شجرة عناصر قابلة للطي (أكورديون 38 أقسام نصية، دي شجرة
  عقد متداخلة)، لوحة ألوان (منتقي_لون 37 عجلة، دي عينات)،
  إدخال رمز تحقق بخانات، ولوحة توقيع باللمس.
- دوال نقية بنفس النتائج في المفسر وJava: أيام_في_شهر،
  أول_يوم_في_شهر، تنسيق_حجم، نسبة_تغير.

حدود صادقة: المفسر مابيرسمش ولا بيلمس ولا بيشغّل صوت —
بيحتفظ بحالة المكون وبينادي الرد عند التغيير من عين_*/اضغط_*/
انقل_*/تقدم_* بس، وبيطبع سطر معاينة. الرسم باللمس والتوقيع
والمؤقت الثانية-بثانية في APK بس. تحكم_وسائط واجهة حالة وردود،
مش مشغل صوت/فيديو في حد ذاته (التشغيل الحقيقي فيديو/شغل_صوت)؛
متصفح_ملفات بيعرض شجرة معطاة من التطبيق، مش نظام ملفات الجهاز
(ده اختر_ملف SAF)؛ لوحة_توقيع بتحتفظ بعدد الخطوط بس، مش صورة
توقيع محفوظة.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE40_ARITY", "WAVE40_CONTAINER", "check_wave40",
           "make_wave40_builtins", "month_day_count", "first_weekday",
           "format_size", "percent_change", "validate_radar",
           "validate_scatter", "validate_candles", "validate_area",
           "validate_kanban", "validate_files", "validate_table",
           "validate_tree", "validate_palette", "ANDROID40_COMPONENTS"]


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
def days_in_month(year, month):
    y, m = int(_num(year)), int(_num(month))
    if not 1 <= m <= 12:
        return 0
    if m == 2:
        leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
        return 29 if leap else 28
    return 30 if m in (4, 6, 9, 11) else 31


def first_weekday(year, month):
    """يوم أول الشهر: 0=الاثنين .. 6=الأحد؛ شهر غلط = -1."""
    y, m = int(_num(year)), int(_num(month))
    if not 1 <= m <= 12:
        return -1
    # Sakamoto: 0=الأحد
    t = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4]
    yy = y - 1 if m < 3 else y
    sun0 = (yy + yy // 4 - yy // 100 + yy // 400 + t[m - 1] + 1) % 7
    return (sun0 + 6) % 7


def format_size(byte_count):
    n = max(0.0, _num(byte_count))
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while n >= 1024 and i < len(units) - 1:
        n /= 1024
        i += 1
    if i == 0:
        return f"{int(n)} B"
    rounded = math.floor(n * 10 + 0.5) / 10
    text = str(int(rounded)) if rounded == int(rounded) \
        else f"{rounded:.1f}"
    return f"{text} {units[i]}"


def percent_change(old, new):
    o, n = _num(old), _num(new)
    if o == 0:
        return 0 if n == 0 else (100 if n > 0 else -100)
    return _norm(math.floor((n - o) / abs(o) * 1000 + 0.5) / 10
                 if n >= o else
                 -math.floor((o - n) / abs(o) * 1000 + 0.5) / 10)


# ---------------- تحقق مدخلات المكونات ----------------
def _nums(value, lo, hi, error, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(error, line)
    return [_norm(_num(v)) for v in value]


def validate_radar(values, labels=None, line=None):
    vals = _nums(values, 3, 8,
                 "رسم_رادار بياخد من 3 لـ8 قيم: "
                 "رسم_رادار([80، 60، 90])", line)
    if labels is None:
        labs = [str(i + 1) for i in range(len(vals))]
    else:
        if not isinstance(labels, (list, tuple)) \
                or len(labels) != len(vals):
            raise SahlError(
                "رسم_رادار التسميات لازم تكون بعدد القيم نفسه", line)
        labs = [_text(x) for x in labels]
    return vals, labs


def validate_scatter(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 100:
        raise SahlError(
            "رسم_تشتت بياخد من نقطة لـ100 نقطة: "
            "رسم_تشتت([[1، 2]، [3، 5]])", line)
    out = []
    for p in value:
        if isinstance(p, dict):
            x = p.get("س", p.get("x", 0))
            y = p.get("ص", p.get("y", 0))
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            x, y = p[0], p[1]
        else:
            raise SahlError(
                "نقطة تشتت لازم [س، ص] أو {\"س\": 1، \"ص\": 2}", line)
        out.append([_norm(_num(x)), _norm(_num(y))])
    return out


def validate_candles(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 60:
        raise SahlError(
            "رسم_شموع بياخد من شمعة لـ60 شمعة OHLC", line)
    out = []
    for c in value:
        if isinstance(c, dict):
            o = _num(c.get("فتح", c.get("open", 0)))
            h = _num(c.get("أعلى", c.get("high", 0)))
            lo = _num(c.get("أدنى", c.get("low", 0)))
            cl = _num(c.get("إغلاق", c.get("close", 0)))
        elif isinstance(c, (list, tuple)) and len(c) >= 4:
            o, h, lo, cl = (_num(c[0]), _num(c[1]),
                            _num(c[2]), _num(c[3]))
        else:
            raise SahlError(
                "شمعة لازم {فتح، أعلى، أدنى، إغلاق} أو "
                "[فتح، أعلى، أدنى، إغلاق]", line)
        if h < max(o, cl) or lo > min(o, cl) or h < lo:
            raise SahlError(
                "شمعة غلط: الأعلى لازم يغطي الفتح والإغلاق "
                "والأدنى تحت الاتنين", line)
        out.append({"فتح": _norm(o), "أعلى": _norm(h),
                    "أدنى": _norm(lo), "إغلاق": _norm(cl)})
    return out


def validate_area(values, labels=None, line=None):
    vals = _nums(values, 2, 60,
                 "رسم_منطقة بياخد من قيمتين لـ60 قيمة", line)
    if labels is None:
        labs = [str(i + 1) for i in range(len(vals))]
    else:
        if not isinstance(labels, (list, tuple)) \
                or len(labels) != len(vals):
            raise SahlError(
                "رسم_منطقة التسميات لازم تكون بعدد القيم نفسه", line)
        labs = [_text(x) for x in labels]
    return vals, labs


def validate_kanban(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 1 <= len(value) <= 6:
        raise SahlError(
            "لوحة_كانبان بتاخد من عمود لـ6 أعمدة: "
            "[{\"عنوان\": \"جديد\"، \"بطاقات\": [\"مهمة\"]}]", line)
    out, seen = [], set()
    for col in value:
        if not isinstance(col, dict):
            raise SahlError(
                "عمود كانبان لازم قاموس {عنوان، بطاقات}", line)
        title = _text(col.get("عنوان", col.get("title", "")))
        if not title:
            raise SahlError("عمود كانبان من غير عنوان", line)
        cards_raw = col.get("بطاقات", col.get("cards", []))
        if not isinstance(cards_raw, (list, tuple)) \
                or len(cards_raw) > 50:
            raise SahlError(
                "بطاقات عمود كانبان قائمة لحد 50 بطاقة", line)
        cards = []
        for card in cards_raw:
            name = _text(card.get("عنوان", card.get("title", ""))) \
                if isinstance(card, dict) else _text(card)
            if not name:
                raise SahlError("بطاقة كانبان من غير عنوان", line)
            if name in seen:
                raise SahlError(
                    f"بطاقة كانبان مكررة «{name}» — العناوين "
                    "لازم تكون فريدة عشان النقل بالاسم", line)
            seen.add(name)
            cards.append(name)
        out.append({"عنوان": title, "بطاقات": cards})
    titles = [c["عنوان"] for c in out]
    if len(set(titles)) != len(titles):
        raise SahlError("أعمدة كانبان بعناوين مكررة", line)
    return out


def _validate_file_entries(entries, line, depth):
    if depth > 8:
        raise SahlError("متصفح_ملفات عمق المجلدات لحد 8 مستويات",
                        line)
    if not isinstance(entries, (list, tuple)) \
            or not 1 <= len(entries) <= 50:
        raise SahlError(
            "متصفح_ملفات بياخد من عنصر لـ50 عنصراً في المستوى: "
            "[{\"اسم\": \"صور\"، \"نوع\": \"مجلد\"، \"أبناء\": []}]",
            line)
    out, names = [], set()
    for e in entries:
        if not isinstance(e, dict):
            raise SahlError(
                "عنصر ملفات لازم قاموس {اسم، نوع، حجم؟، أبناء؟}",
                line)
        name = _text(e.get("اسم", e.get("name", "")))
        kind = _text(e.get("نوع", e.get("type", "ملف")))
        if kind in ("folder", "dir"):
            kind = "مجلد"
        elif kind == "file":
            kind = "ملف"
        if not name or "/" in name:
            raise SahlError(
                "عنصر ملفات من غير اسم أو اسمه فيه «/»", line)
        if name in names:
            raise SahlError(
                f"عنصر ملفات مكرر في نفس المجلد «{name}»", line)
        if kind not in ("مجلد", "ملف"):
            raise SahlError(
                "نوع عنصر الملفات «مجلد» أو «ملف» بس", line)
        names.add(name)
        item = {"اسم": name, "نوع": kind,
                "حجم": _norm(max(0, _num(e.get(
                    "حجم", e.get("size", 0)))))}
        if kind == "مجلد":
            children = e.get("أبناء", e.get("children", []))
            item["أبناء"] = _validate_file_entries(
                children, line, depth + 1) if children else []
        out.append(item)
    return out


def validate_files(value, line=None):
    return _validate_file_entries(value, line, 0)


def validate_table(columns, rows, line=None):
    if not isinstance(columns, (list, tuple)) \
            or not 1 <= len(columns) <= 6:
        raise SahlError(
            "جدول_بيانات بياخد من عمود لـ6 أعمدة: "
            "جدول_بيانات([\"الاسم\"، \"النقاط\"]، [[\"سارة\"، 90]])",
            line)
    cols = [_text(c) for c in columns]
    if any(not c for c in cols) or len(set(cols)) != len(cols):
        raise SahlError("أعمدة جدول بيانات فاضية أو مكررة", line)
    if not isinstance(rows, (list, tuple)) or len(rows) > 200:
        raise SahlError("جدول_بيانات الصفوف قائمة لحد 200 صف", line)
    out = []
    for row in rows:
        if not isinstance(row, (list, tuple)) \
                or len(row) != len(cols):
            raise SahlError(
                "كل صف في جدول_بيانات لازم يكون بعدد الأعمدة نفسه",
                line)
        out.append(list(row))
    return cols, out


def validate_tree(value, line=None):
    seen = set()

    def walk(nodes, depth):
        if depth > 8:
            raise SahlError("شجرة_عناصر عمقها لحد 8 مستويات", line)
        if not isinstance(nodes, (list, tuple)) \
                or not 1 <= len(nodes) <= 50:
            raise SahlError(
                "شجرة_عناصر بتاخد من عقدة لـ50 عقدة في المستوى: "
                "[{\"عنوان\": \"جذر\"، \"أبناء\": []}]", line)
        out = []
        for node in nodes:
            if isinstance(node, dict):
                title = _text(node.get("عنوان",
                                       node.get("title", "")))
                children = node.get("أبناء",
                                    node.get("children", []))
            else:
                title, children = _text(node), []
            if not title:
                raise SahlError("عقدة شجرة من غير عنوان", line)
            if title in seen:
                raise SahlError(
                    f"عقدة شجرة مكررة «{title}» — العناوين فريدة "
                    "عشان الطي بالاسم", line)
            seen.add(title)
            out.append({"عنوان": title,
                        "أبناء": walk(children, depth + 1)
                        if children else []})
        return out

    return walk(value, 0)


_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_palette(value, line=None):
    if not isinstance(value, (list, tuple)) \
            or not 2 <= len(value) <= 24:
        raise SahlError(
            "لوحة_ألوان بتاخد من لونين لـ24 لوناً بصيغة #RRGGBB",
            line)
    out = []
    for c in value:
        text = _text(c).strip()
        if not _HEX.match(text):
            raise SahlError(
                f"لون لوحة مش #RRGGBB: «{text}»", line)
        out.append(text.upper())
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_رادار", "radar_value", "radarValue", 1, 1),
    ("حدث_رادار", "update_radar", "updateRadar", 2, 2),
    ("قيمة_تشتت", "scatter_value", "scatterValue", 1, 1),
    ("حدث_تشتت", "update_scatter", "updateScatter", 2, 2),
    ("قيمة_شموع", "candles_value", "candlesValue", 1, 1),
    ("حدث_شموع", "update_candles", "updateCandles", 2, 2),
    ("قيمة_منطقة", "area_value", "areaValue", 1, 1),
    ("حدث_رسم_منطقة", "update_area", "updateArea", 2, 2),
    ("قيمة_تقويم", "calendar_value", "calendarValue", 1, 1),
    ("شهر_تقويم", "calendar_month", "calendarMonth", 1, 1),
    ("عين_يوم_تقويم", "select_calendar_day",
     "selectCalendarDay", 2, 2),
    ("شهر_التالي_تقويم", "next_calendar_month",
     "nextCalendarMonth", 1, 1),
    ("شهر_السابق_تقويم", "prev_calendar_month",
     "prevCalendarMonth", 1, 1),
    ("قيمة_كانبان", "kanban_value", "kanbanValue", 1, 1),
    ("انقل_بطاقة_كانبان", "move_kanban_card", "moveKanbanCard", 3, 3),
    ("قيمة_ملفات", "file_browser_value", "fileBrowserValue", 1, 1),
    ("مسار_ملفات", "file_browser_path", "fileBrowserPath", 1, 1),
    ("عناصر_ملفات", "file_browser_items", "fileBrowserItems", 1, 1),
    ("اختر_عنصر_ملفات", "open_file_item", "openFileItem", 2, 2),
    ("ارجع_مجلد_ملفات", "file_browser_back", "fileBrowserBack", 1, 1),
    ("قيمة_وسائط", "media_position", "mediaPosition", 1, 1),
    ("حالة_وسائط", "media_state", "mediaState", 1, 1),
    ("شغل_وسائط", "play_media", "playMedia", 1, 1),
    ("اوقف_وسائط", "pause_media", "pauseMedia", 1, 1),
    ("بدل_وسائط", "toggle_media", "toggleMedia", 1, 1),
    ("التالي_وسائط", "next_media", "nextMedia", 1, 1),
    ("السابق_وسائط", "prev_media", "prevMedia", 1, 1),
    ("عين_موضع_وسائط", "seek_media", "seekMedia", 2, 2),
    ("تقدم_وسائط", "advance_media", "advanceMedia", 2, 2),
    ("قيمة_موجة", "waveform_value", "waveformValue", 1, 1),
    ("عين_تقدم_موجة", "set_waveform", "setWaveform", 2, 2),
    ("قيمة_جدول", "table_value", "tableValue", 1, 1),
    ("رتب_جدول", "sort_table", "sortTable", 2, 2),
    ("ترتيب_جدول", "table_sort_state", "tableSortState", 1, 1),
    ("اضغط_صف_جدول", "press_table_row", "pressTableRow", 2, 2),
    ("قيمة_شجرة", "tree_value", "treeValue", 1, 1),
    ("بدل_عقدة_شجرة", "toggle_tree_node", "toggleTreeNode", 2, 2),
    ("وسع_عقدة_شجرة", "expand_tree_node", "expandTreeNode", 2, 2),
    ("اطو_عقدة_شجرة", "collapse_tree_node",
     "collapseTreeNode", 2, 2),
    ("اضغط_عقدة_شجرة", "press_tree_node", "pressTreeNode", 2, 2),
    ("قيمة_لوحة_ألوان", "palette_value", "paletteValue", 1, 1),
    ("عين_لون_لوحة", "set_palette_color", "setPaletteColor", 2, 2),
    ("اضغط_لون_لوحة", "press_palette_color",
     "pressPaletteColor", 2, 2),
    ("قيمة_رمز", "otp_value", "otpValue", 1, 1),
    ("عين_رمز", "set_otp", "setOtp", 2, 2),
    ("اضف_رقم_رمز", "append_otp_digit", "appendOtpDigit", 2, 2),
    ("امسح_رقم_رمز", "backspace_otp", "backspaceOtp", 1, 1),
    ("امسح_رمز", "clear_otp", "clearOtp", 1, 1),
    ("هل_رمز_كامل", "otp_complete", "otpComplete", 1, 1),
    ("قيمة_توقيع", "signature_value", "signatureValue", 1, 1),
    ("ضف_خط_توقيع", "add_signature_stroke",
     "addSignatureStroke", 1, 1),
    ("امسح_توقيع", "clear_signature", "clearSignature", 1, 1),
    ("هل_توقيع_فاضي", "signature_empty", "signatureEmpty", 1, 1),
    ("أيام_في_شهر", "month_day_count", "daysInMonth", 2, 2),
    ("أول_يوم_في_شهر", "first_weekday", "firstWeekday", 2, 2),
    ("تنسيق_حجم", "format_size", "formatSize", 1, 1),
    ("نسبة_تغير", "percent_change", "percentChange", 2, 2),
    ("مكونات_أندرويد٤٠", "android40_components",
     "android40Components", 0, 0),
]
WAVE40_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE40_ARITY[_ar] = (_lo, _hi, f"SahlWave40.{_java}")
    WAVE40_ARITY[_en] = (_lo, _hi, f"SahlWave40.{_java}")

_CONTAINER_SPECS = [
    ("رسم_رادار", "radar_chart", "radarChart"),
    ("رسم_تشتت", "scatter_chart", "scatterChart"),
    ("رسم_شموع", "candlestick_chart", "candlestickChart"),
    ("رسم_منطقة", "area_chart", "areaChart"),
    ("عرض_تقويم", "calendar_view", "calendarView"),
    ("لوحة_كانبان", "kanban_board", "kanbanBoard"),
    ("متصفح_ملفات", "file_browser", "fileBrowser"),
    ("تحكم_وسائط", "media_controls", "mediaControls"),
    ("موجة_صوتية", "audio_waveform", "audioWaveform"),
    ("جدول_بيانات", "data_table", "dataTable"),
    ("شجرة_عناصر", "tree_view", "treeView"),
    ("لوحة_ألوان", "color_palette", "colorPalette"),
    ("إدخال_رمز", "otp_input", "otpInput"),
    ("لوحة_توقيع", "signature_pad", "signaturePad"),
]
WAVE40_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE40_CONTAINER[_ar] = f"SahlWave40.{_java}"
    WAVE40_CONTAINER[_en] = f"SahlWave40.{_java}"
ANDROID40_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave40(stmts, errors):
    """فحص دلالي للحرفيات: قوائم الرسوم/كانبان/ملفات/جدول/لوحة."""
    list_checks = {
        "رسم_تشتت": (validate_scatter, 0),
        "scatter_chart": (validate_scatter, 0),
        "رسم_شموع": (validate_candles, 0),
        "candlestick_chart": (validate_candles, 0),
        "لوحة_كانبان": (validate_kanban, 0),
        "kanban_board": (validate_kanban, 0),
        "متصفح_ملفات": (validate_files, 0),
        "file_browser": (validate_files, 0),
        "شجرة_عناصر": (validate_tree, 0),
        "tree_view": (validate_tree, 0),
        "لوحة_ألوان": (validate_palette, 0),
        "color_palette": (validate_palette, 0),
    }
    for stmt in walk_stmts(stmts):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] not in ("call", "safe_call") \
                        or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in list_checks and args:
                    fn, pos = list_checks[name]
                    if len(args) > pos:
                        lit = _literal(args[pos])
                        if lit is not _MISSING and lit is not None:
                            try:
                                fn(lit, node[3])
                            except SahlError as exc:
                                errors.append(exc)
                if name in ("رسم_رادار", "radar_chart", "رسم_منطقة",
                            "area_chart") and args:
                    lit = _literal(args[0])
                    if lit is not _MISSING and lit is not None:
                        try:
                            (validate_radar if "رادار" in name
                             or name == "radar_chart"
                             else validate_area)(lit, None, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("جدول_بيانات", "data_table") \
                        and len(args) > 1:
                    cols, rows = _literal(args[0]), _literal(args[1])
                    if cols is not _MISSING and rows is not _MISSING \
                            and cols is not None and rows is not None:
                        try:
                            validate_table(cols, rows, node[3])
                        except SahlError as exc:
                            errors.append(exc)
                if name in ("عرض_تقويم", "calendar_view") \
                        and len(args) > 1:
                    month = _literal(args[1])
                    if isinstance(month, (int, float)) \
                            and not 1 <= month <= 12:
                        errors.append(SahlError(
                            "عرض_تقويم الشهر من 1 لـ12", node[3]))
                if name in ("إدخال_رمز", "otp_input") and args:
                    length = _literal(args[0])
                    if isinstance(length, (int, float)) \
                            and not 4 <= length <= 8:
                        errors.append(SahlError(
                            "إدخال_رمز الطول من 4 لـ8 خانات", node[3]))


def make_wave40_builtins(out=None, call_value=None):
    """مفسر: حالة مكونات حقيقية + معاينة نصية؛ رسم/لمس/مؤقت APK بس."""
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
        h = {"__ui40": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui40") in kinds:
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

    def index_of(items, value, name, line, label, key="عنوان"):
        if isinstance(value, str) \
                and not value.strip().lstrip("-").isdigit():
            titles = [i[key] for i in items]
            if value not in titles:
                raise SahlError(f"{label} مش موجود «{value}»", line)
            return titles.index(value)
        return max(0, min(len(items) - 1, int(_num(value))))

    # ---------- رسوم متقدمة ----------
    def chart(kind, label, validate, with_labels):
        def make(a, line):
            a, cb = split_cb(a)
            arity(a, 1, 3 if kind == "رسم_رادار" else 2, kind, line)
            if with_labels:
                vals, labs = validate(
                    a[0], a[1] if len(a) > 1 else None, line)
                extra = {}
                if kind == "رسم_رادار":
                    top = _num(a[2]) if len(a) > 2 else max(vals)
                    if top <= 0:
                        top = 100
                    vals = [_clamp(v, 0, top) for v in vals]
                    extra["max"] = _norm(top)
                show(f"[{label}: {len(vals)} قيمة]")
                return handle(kind, value=vals, labels=labs,
                              __cb=cb, **extra)
            vals = validate(a[0], line)
            show(f"[{label}: {len(vals)}]")
            return handle(kind, value=vals, __cb=cb)
        return make

    def chart_update(kind, name, validate, with_labels):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], (kind,), name, line)
            if with_labels:
                vals, _labs = validate(a[1], None, line)
                if kind == "رسم_رادار":
                    if len(vals) != len(h["value"]):
                        raise SahlError(
                            "حدث_رادار عدد القيم لازم يفضل زي "
                            "الإنشاء", line)
                    vals = [_clamp(v, 0, h["max"]) for v in vals]
            else:
                vals = validate(a[1], line)
            h["value"] = vals
            fire(h, vals, line)
            return vals
        return fn

    def chart_value(kind, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], (kind,), name, line)
            return [dict(v) if isinstance(v, dict)
                    else list(v) if isinstance(v, list) else v
                    for v in h["value"]]
        return fn

    # ---------- عرض تقويم ----------
    def b_calendar(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "عرض_تقويم", line)
        year, month = int(_num(a[0])), int(_num(a[1]))
        if not 1 <= month <= 12:
            raise SahlError("عرض_تقويم الشهر من 1 لـ12", line)
        marked = []
        if len(a) > 2 and isinstance(a[2], (list, tuple)):
            for item in a[2]:
                if isinstance(item, str) and "-" in item:
                    parts = item.split("-")
                    if len(parts) == 3 and int(_num(parts[0])) == year \
                            and int(_num(parts[1])) == month:
                        marked.append(int(_num(parts[2])))
                else:
                    marked.append(int(_num(item)))
        marked = sorted({d for d in marked
                         if 1 <= d <= days_in_month(year, month)})
        show(f"[عرض تقويم: {year}-{month:02d}]")
        return handle("عرض_تقويم", year=year, month=month,
                      marked=marked, value="", __cb=cb)

    def cal_month_text(h):
        return f"{h['year']}-{h['month']:02d}"

    def b_cal_month(a, line):
        arity(a, 1, 1, "شهر_تقويم", line)
        return cal_month_text(as_handle(a[0], ("عرض_تقويم",),
                                        "شهر_تقويم", line))

    def b_cal_select(a, line):
        arity(a, 2, 2, "عين_يوم_تقويم", line)
        h = as_handle(a[0], ("عرض_تقويم",), "عين_يوم_تقويم", line)
        day = int(_num(a[1]))
        if not 1 <= day <= days_in_month(h["year"], h["month"]):
            raise SahlError(
                f"يوم {day} مش في شهر {cal_month_text(h)}", line)
        return set_value(
            h, "value",
            f"{h['year']}-{h['month']:02d}-{day:02d}", line)

    def cal_step(delta, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("عرض_تقويم",), name, line)
            total = h["year"] * 12 + (h["month"] - 1) + delta
            h["year"], h["month"] = total // 12, total % 12 + 1
            return cal_month_text(h)
        return fn

    # ---------- كانبان ----------
    def b_kanban(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_كانبان", line)
        cols = validate_kanban(a[0], line)
        show("[لوحة كانبان: "
             + "، ".join(c["عنوان"] for c in cols) + "]")
        return handle("لوحة_كانبان", columns=cols, __cb=cb)

    def b_kanban_value(a, line):
        arity(a, 1, 1, "قيمة_كانبان", line)
        h = as_handle(a[0], ("لوحة_كانبان",), "قيمة_كانبان", line)
        return {c["عنوان"]: list(c["بطاقات"])
                for c in h["columns"]}

    def b_kanban_move(a, line):
        arity(a, 3, 3, "انقل_بطاقة_كانبان", line)
        h = as_handle(a[0], ("لوحة_كانبان",),
                      "انقل_بطاقة_كانبان", line)
        card = _text(a[1])
        target = index_of(h["columns"], a[2],
                          "انقل_بطاقة_كانبان", line, "عمود كانبان")
        source = next((i for i, c in enumerate(h["columns"])
                       if card in c["بطاقات"]), None)
        if source is None:
            raise SahlError(
                f"بطاقة كانبان مش موجودة «{card}»", line)
        title = h["columns"][target]["عنوان"]
        if source == target:
            return title
        h["columns"][source]["بطاقات"].remove(card)
        h["columns"][target]["بطاقات"].append(card)
        fire(h, {"بطاقة": card, "عمود": title}, line)
        return title

    # ---------- متصفح ملفات ----------
    def b_files(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "متصفح_ملفات", line)
        entries = validate_files(a[0], line)
        show("[متصفح ملفات: "
             + "، ".join(e["اسم"] for e in entries) + "]")
        return handle("متصفح_ملفات", root=entries, path=[],
                      value="", __cb=cb)

    def current_entries(h):
        entries = h["root"]
        for name in h["path"]:
            entries = next(e["أبناء"] for e in entries
                           if e["اسم"] == name)
        return entries

    def files_path(h):
        return "/" + "/".join(h["path"]) if h["path"] else "/"

    def b_files_path(a, line):
        arity(a, 1, 1, "مسار_ملفات", line)
        return files_path(as_handle(a[0], ("متصفح_ملفات",),
                                    "مسار_ملفات", line))

    def b_files_items(a, line):
        arity(a, 1, 1, "عناصر_ملفات", line)
        h = as_handle(a[0], ("متصفح_ملفات",), "عناصر_ملفات", line)
        return [e["اسم"] for e in current_entries(h)]

    def b_files_open(a, line):
        arity(a, 2, 2, "اختر_عنصر_ملفات", line)
        h = as_handle(a[0], ("متصفح_ملفات",),
                      "اختر_عنصر_ملفات", line)
        entries = current_entries(h)
        idx = index_of(entries, a[1], "اختر_عنصر_ملفات", line,
                       "عنصر ملفات", key="اسم")
        item = entries[idx]
        if item["نوع"] == "مجلد":
            h["path"].append(item["اسم"])
            return files_path(h)
        full = (files_path(h).rstrip("/") + "/" + item["اسم"])
        h["value"] = full
        fire(h, full, line)
        return full

    def b_files_back(a, line):
        arity(a, 1, 1, "ارجع_مجلد_ملفات", line)
        h = as_handle(a[0], ("متصفح_ملفات",),
                      "ارجع_مجلد_ملفات", line)
        if h["path"]:
            h["path"].pop()
        return files_path(h)

    # ---------- تحكم وسائط ----------
    def b_media(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "تحكم_وسائط", line)
        duration = int(_num(a[1]))
        if duration <= 0:
            raise SahlError(
                "تحكم_وسائط المدة بالثواني لازم تكون موجبة", line)
        show(f"[تحكم وسائط: {_text(a[0])}]")
        return handle("تحكم_وسائط", title=_text(a[0]),
                      duration=duration, value=0, state="موقوف",
                      __cb=cb)

    def media_set_state(h, state, line):
        if h["state"] != state:
            h["state"] = state
            fire(h, state, line)
        return state

    def media_play(a, line):
        arity(a, 1, 1, "شغل_وسائط", line)
        h = as_handle(a[0], ("تحكم_وسائط",), "شغل_وسائط", line)
        if h["state"] == "خلص":
            h["value"] = 0
        return media_set_state(h, "شغال", line)

    def media_pause(a, line):
        arity(a, 1, 1, "اوقف_وسائط", line)
        h = as_handle(a[0], ("تحكم_وسائط",), "اوقف_وسائط", line)
        if h["state"] == "شغال":
            return media_set_state(h, "موقوف", line)
        return h["state"]

    def media_toggle(a, line):
        arity(a, 1, 1, "بدل_وسائط", line)
        h = as_handle(a[0], ("تحكم_وسائط",), "بدل_وسائط", line)
        return media_pause(a, line) if h["state"] == "شغال" \
            else media_play(a, line)

    def media_skip(event, name):
        def fn(a, line):
            arity(a, 1, 1, name, line)
            h = as_handle(a[0], ("تحكم_وسائط",), name, line)
            h["value"] = 0
            if h["state"] == "خلص":
                h["state"] = "موقوف"
            fire(h, event, line)
            return event
        return fn

    def media_seek(a, line):
        arity(a, 2, 2, "عين_موضع_وسائط", line)
        h = as_handle(a[0], ("تحكم_وسائط",), "عين_موضع_وسائط", line)
        h["value"] = int(_clamp(a[1], 0, h["duration"]))
        if h["value"] < h["duration"] and h["state"] == "خلص":
            h["state"] = "موقوف"
        return h["value"]

    def media_advance(a, line):
        arity(a, 2, 2, "تقدم_وسائط", line)
        h = as_handle(a[0], ("تحكم_وسائط",), "تقدم_وسائط", line)
        if h["state"] == "شغال":
            h["value"] = min(h["duration"],
                             h["value"] + max(0, int(_num(a[1]))))
            if h["value"] >= h["duration"] and h["state"] != "خلص":
                h["state"] = "خلص"
                fire(h, "خلص", line)
        return h["value"]

    # ---------- موجة صوتية ----------
    def b_waveform(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "موجة_صوتية", line)
        peaks = _nums(a[0], 8, 64,
                      "موجة_صوتية بتاخد من 8 لـ64 قمة بين 0 و1",
                      line)
        peaks = [_clamp(p, 0, 1) for p in peaks]
        progress = _clamp(a[1], 0, 1) if len(a) > 1 else 0
        show(f"[موجة صوتية: {len(peaks)} قمة]")
        return handle("موجة_صوتية", peaks=peaks, value=progress,
                      __cb=cb)

    def b_set_waveform(a, line):
        arity(a, 2, 2, "عين_تقدم_موجة", line)
        h = as_handle(a[0], ("موجة_صوتية",), "عين_تقدم_موجة", line)
        return set_value(h, "value", _clamp(a[1], 0, 1), line)

    # ---------- جدول بيانات ----------
    def b_table(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "جدول_بيانات", line)
        cols, rows = validate_table(a[0], a[1], line)
        show("[جدول بيانات: " + "، ".join(cols) + "]")
        return handle("جدول_بيانات", columns=cols, rows=rows,
                      sort_col=-1, sort_desc=False, __cb=cb)

    def b_table_value(a, line):
        arity(a, 1, 1, "قيمة_جدول", line)
        h = as_handle(a[0], ("جدول_بيانات",), "قيمة_جدول", line)
        return [list(r) for r in h["rows"]]

    def sort_key(cell):
        if isinstance(cell, bool):
            return (1, _text(cell))
        if isinstance(cell, (int, float)):
            return (0, float(cell))
        text = _text(cell).strip()
        try:
            return (0, float(text))
        except ValueError:
            return (1, text)

    def b_table_sort(a, line):
        arity(a, 2, 2, "رتب_جدول", line)
        h = as_handle(a[0], ("جدول_بيانات",), "رتب_جدول", line)
        cols = [{"عنوان": c} for c in h["columns"]]
        idx = index_of(cols, a[1], "رتب_جدول", line, "عمود جدول")
        desc = h["sort_col"] == idx and not h["sort_desc"]
        h["sort_col"], h["sort_desc"] = idx, desc
        # ترتيب ثابت: أرقام قبل نصوص تصاعدياً، والعكس تنازلياً
        numeric = [r for r in h["rows"]
                   if sort_key(r[idx])[0] == 0]
        textual = [r for r in h["rows"]
                   if sort_key(r[idx])[0] == 1]
        numeric.sort(key=lambda r: sort_key(r[idx])[1],
                     reverse=desc)
        textual.sort(key=lambda r: sort_key(r[idx])[1],
                     reverse=desc)
        h["rows"] = (textual + numeric) if desc \
            else (numeric + textual)
        fire(h, h["columns"][idx], line)
        return [list(r) for r in h["rows"]]

    def b_table_sort_state(a, line):
        arity(a, 1, 1, "ترتيب_جدول", line)
        h = as_handle(a[0], ("جدول_بيانات",), "ترتيب_جدول", line)
        if h["sort_col"] < 0:
            return ""
        return h["columns"][h["sort_col"]] + ":" + \
            ("تنازلي" if h["sort_desc"] else "تصاعدي")

    def b_table_press(a, line):
        arity(a, 2, 2, "اضغط_صف_جدول", line)
        h = as_handle(a[0], ("جدول_بيانات",), "اضغط_صف_جدول", line)
        if not h["rows"]:
            raise SahlError("جدول_بيانات فاضي، مفيش صف للضغط", line)
        idx = max(0, min(len(h["rows"]) - 1, int(_num(a[1]))))
        row = list(h["rows"][idx])
        fire(h, row, line)
        return row

    # ---------- شجرة عناصر ----------
    def b_tree(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "شجرة_عناصر", line)
        nodes = validate_tree(a[0], line)
        show("[شجرة عناصر: "
             + "، ".join(n["عنوان"] for n in nodes) + "]")
        return handle("شجرة_عناصر", nodes=nodes, expanded=set(),
                      __cb=cb)

    def tree_titles(nodes):
        out = []
        for n in nodes:
            out.append(n["عنوان"])
            out.extend(tree_titles(n["أبناء"]))
        return out

    def tree_node(h, title, name, line):
        title = _text(title)
        if title not in tree_titles(h["nodes"]):
            raise SahlError(f"عقدة شجرة مش موجودة «{title}»", line)
        return title

    def b_tree_value(a, line):
        arity(a, 1, 1, "قيمة_شجرة", line)
        h = as_handle(a[0], ("شجرة_عناصر",), "قيمة_شجرة", line)
        return [t for t in tree_titles(h["nodes"])
                if t in h["expanded"]]

    def tree_set(mode, name):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], ("شجرة_عناصر",), name, line)
            title = tree_node(h, a[1], name, line)
            if mode == "toggle":
                if title in h["expanded"]:
                    h["expanded"].discard(title)
                else:
                    h["expanded"].add(title)
            elif mode == "expand":
                h["expanded"].add(title)
            else:
                h["expanded"].discard(title)
            fire(h, title, line)
            return title in h["expanded"]
        return fn

    def b_tree_press(a, line):
        arity(a, 2, 2, "اضغط_عقدة_شجرة", line)
        h = as_handle(a[0], ("شجرة_عناصر",), "اضغط_عقدة_شجرة",
                      line)
        title = tree_node(h, a[1], "اضغط_عقدة_شجرة", line)
        fire(h, title, line)
        return title

    # ---------- لوحة ألوان ----------
    def b_palette(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "لوحة_ألوان", line)
        colors = validate_palette(a[0], line)
        selected = colors[0]
        if len(a) > 1:
            wanted = _text(a[1]).strip().upper()
            if wanted not in colors:
                raise SahlError(
                    f"لون مختار مش في اللوحة «{wanted}»", line)
            selected = wanted
        show("[لوحة ألوان: " + " ".join(colors) + "]")
        return handle("لوحة_ألوان", colors=colors, value=selected,
                      __cb=cb)

    def palette_pick(name, always_fire):
        def fn(a, line):
            arity(a, 2, 2, name, line)
            h = as_handle(a[0], ("لوحة_ألوان",), name, line)
            if isinstance(a[1], str) and a[1].strip().startswith("#"):
                wanted = a[1].strip().upper()
                if wanted not in h["colors"]:
                    raise SahlError(
                        f"لون مش في اللوحة «{wanted}»", line)
                color = wanted
            else:
                idx = max(0, min(len(h["colors"]) - 1,
                                 int(_num(a[1]))))
                color = h["colors"][idx]
            if always_fire:
                h["value"] = color
                fire(h, color, line)
                return color
            return set_value(h, "value", color, line)
        return fn

    # ---------- إدخال رمز ----------
    _arabic_digits = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

    def clean_digits(text):
        return "".join(c for c in _text(text).translate(
            _arabic_digits) if c.isdigit() and c.isascii())

    def b_otp(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 1, "إدخال_رمز", line)
        length = int(_num(a[0])) if a else 6
        if not 4 <= length <= 8:
            raise SahlError("إدخال_رمز الطول من 4 لـ8 خانات", line)
        show(f"[إدخال رمز: {length} خانات]")
        return handle("إدخال_رمز", length=length, value="",
                      __cb=cb)

    def otp_set(h, digits, line):
        was_complete = len(h["value"]) == h["length"]
        h["value"] = digits[:h["length"]]
        if len(h["value"]) == h["length"] and not was_complete:
            fire(h, h["value"], line)
        return h["value"]

    def b_otp_set(a, line):
        arity(a, 2, 2, "عين_رمز", line)
        h = as_handle(a[0], ("إدخال_رمز",), "عين_رمز", line)
        return otp_set(h, clean_digits(a[1]), line)

    def b_otp_append(a, line):
        arity(a, 2, 2, "اضف_رقم_رمز", line)
        h = as_handle(a[0], ("إدخال_رمز",), "اضف_رقم_رمز", line)
        digits = clean_digits(a[1])
        if not digits:
            raise SahlError("اضف_رقم_رمز محتاج رقماً واحداً", line)
        return otp_set(h, h["value"] + digits[0], line)

    def b_otp_back(a, line):
        arity(a, 1, 1, "امسح_رقم_رمز", line)
        h = as_handle(a[0], ("إدخال_رمز",), "امسح_رقم_رمز", line)
        h["value"] = h["value"][:-1]
        return h["value"]

    def b_otp_clear(a, line):
        arity(a, 1, 1, "امسح_رمز", line)
        h = as_handle(a[0], ("إدخال_رمز",), "امسح_رمز", line)
        h["value"] = ""
        return ""

    def b_otp_complete(a, line):
        arity(a, 1, 1, "هل_رمز_كامل", line)
        h = as_handle(a[0], ("إدخال_رمز",), "هل_رمز_كامل", line)
        return len(h["value"]) == h["length"]

    # ---------- لوحة توقيع ----------
    def b_signature(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 1, "لوحة_توقيع", line)
        title = _text(a[0]) if a else "التوقيع"
        show(f"[لوحة توقيع: {title}]")
        return handle("لوحة_توقيع", title=title, value=0, __cb=cb)

    def b_sig_add(a, line):
        arity(a, 1, 1, "ضف_خط_توقيع", line)
        h = as_handle(a[0], ("لوحة_توقيع",), "ضف_خط_توقيع", line)
        h["value"] += 1
        fire(h, h["value"], line)
        return h["value"]

    def b_sig_clear(a, line):
        arity(a, 1, 1, "امسح_توقيع", line)
        h = as_handle(a[0], ("لوحة_توقيع",), "امسح_توقيع", line)
        h["value"] = 0
        return 0

    def b_sig_empty(a, line):
        arity(a, 1, 1, "هل_توقيع_فاضي", line)
        h = as_handle(a[0], ("لوحة_توقيع",), "هل_توقيع_فاضي", line)
        return h["value"] == 0

    builtins = {
        "رسم_رادار": chart("رسم_رادار", "رسم رادار",
                           validate_radar, True),
        "radar_chart": chart("رسم_رادار", "رسم رادار",
                             validate_radar, True),
        "رسم_تشتت": chart("رسم_تشتت", "رسم تشتت",
                          validate_scatter, False),
        "scatter_chart": chart("رسم_تشتت", "رسم تشتت",
                               validate_scatter, False),
        "رسم_شموع": chart("رسم_شموع", "رسم شموع",
                          validate_candles, False),
        "candlestick_chart": chart("رسم_شموع", "رسم شموع",
                                   validate_candles, False),
        "رسم_منطقة": chart("رسم_منطقة", "رسم منطقة",
                           validate_area, True),
        "area_chart": chart("رسم_منطقة", "رسم منطقة",
                            validate_area, True),
        "عرض_تقويم": b_calendar, "calendar_view": b_calendar,
        "لوحة_كانبان": b_kanban, "kanban_board": b_kanban,
        "متصفح_ملفات": b_files, "file_browser": b_files,
        "تحكم_وسائط": b_media, "media_controls": b_media,
        "موجة_صوتية": b_waveform, "audio_waveform": b_waveform,
        "جدول_بيانات": b_table, "data_table": b_table,
        "شجرة_عناصر": b_tree, "tree_view": b_tree,
        "لوحة_ألوان": b_palette, "color_palette": b_palette,
        "إدخال_رمز": b_otp, "otp_input": b_otp,
        "لوحة_توقيع": b_signature, "signature_pad": b_signature,
        "قيمة_رادار": chart_value("رسم_رادار", "قيمة_رادار"),
        "radar_value": chart_value("رسم_رادار", "radar_value"),
        "حدث_رادار": chart_update("رسم_رادار", "حدث_رادار",
                                  validate_radar, True),
        "update_radar": chart_update("رسم_رادار", "update_radar",
                                     validate_radar, True),
        "قيمة_تشتت": chart_value("رسم_تشتت", "قيمة_تشتت"),
        "scatter_value": chart_value("رسم_تشتت", "scatter_value"),
        "حدث_تشتت": chart_update("رسم_تشتت", "حدث_تشتت",
                                  validate_scatter, False),
        "update_scatter": chart_update("رسم_تشتت", "update_scatter",
                                       validate_scatter, False),
        "قيمة_شموع": chart_value("رسم_شموع", "قيمة_شموع"),
        "candles_value": chart_value("رسم_شموع", "candles_value"),
        "حدث_شموع": chart_update("رسم_شموع", "حدث_شموع",
                                  validate_candles, False),
        "update_candles": chart_update("رسم_شموع", "update_candles",
                                       validate_candles, False),
        "قيمة_منطقة": chart_value("رسم_منطقة", "قيمة_منطقة"),
        "area_value": chart_value("رسم_منطقة", "area_value"),
        "حدث_رسم_منطقة": chart_update("رسم_منطقة", "حدث_رسم_منطقة",
                                   validate_area, True),
        "update_area": chart_update("رسم_منطقة", "update_area",
                                    validate_area, True),
        "قيمة_تقويم": getter("عرض_تقويم", "قيمة_تقويم"),
        "calendar_value": getter("عرض_تقويم", "calendar_value"),
        "شهر_تقويم": b_cal_month, "calendar_month": b_cal_month,
        "عين_يوم_تقويم": b_cal_select,
        "select_calendar_day": b_cal_select,
        "شهر_التالي_تقويم": cal_step(1, "شهر_التالي_تقويم"),
        "next_calendar_month": cal_step(1, "next_calendar_month"),
        "شهر_السابق_تقويم": cal_step(-1, "شهر_السابق_تقويم"),
        "prev_calendar_month": cal_step(-1, "prev_calendar_month"),
        "قيمة_كانبان": b_kanban_value, "kanban_value": b_kanban_value,
        "انقل_بطاقة_كانبان": b_kanban_move,
        "move_kanban_card": b_kanban_move,
        "قيمة_ملفات": getter("متصفح_ملفات", "قيمة_ملفات"),
        "file_browser_value": getter("متصفح_ملفات",
                                     "file_browser_value"),
        "مسار_ملفات": b_files_path, "file_browser_path": b_files_path,
        "عناصر_ملفات": b_files_items,
        "file_browser_items": b_files_items,
        "اختر_عنصر_ملفات": b_files_open,
        "open_file_item": b_files_open,
        "ارجع_مجلد_ملفات": b_files_back,
        "file_browser_back": b_files_back,
        "قيمة_وسائط": getter("تحكم_وسائط", "قيمة_وسائط"),
        "media_position": getter("تحكم_وسائط", "media_position"),
        "حالة_وسائط": getter("تحكم_وسائط", "حالة_وسائط", "state"),
        "media_state": getter("تحكم_وسائط", "media_state", "state"),
        "شغل_وسائط": media_play, "play_media": media_play,
        "اوقف_وسائط": media_pause, "pause_media": media_pause,
        "بدل_وسائط": media_toggle, "toggle_media": media_toggle,
        "التالي_وسائط": media_skip("التالي", "التالي_وسائط"),
        "next_media": media_skip("التالي", "next_media"),
        "السابق_وسائط": media_skip("السابق", "السابق_وسائط"),
        "prev_media": media_skip("السابق", "prev_media"),
        "عين_موضع_وسائط": media_seek, "seek_media": media_seek,
        "تقدم_وسائط": media_advance, "advance_media": media_advance,
        "قيمة_موجة": getter("موجة_صوتية", "قيمة_موجة"),
        "waveform_value": getter("موجة_صوتية", "waveform_value"),
        "عين_تقدم_موجة": b_set_waveform,
        "set_waveform": b_set_waveform,
        "قيمة_جدول": b_table_value, "table_value": b_table_value,
        "رتب_جدول": b_table_sort, "sort_table": b_table_sort,
        "ترتيب_جدول": b_table_sort_state,
        "table_sort_state": b_table_sort_state,
        "اضغط_صف_جدول": b_table_press,
        "press_table_row": b_table_press,
        "قيمة_شجرة": b_tree_value, "tree_value": b_tree_value,
        "بدل_عقدة_شجرة": tree_set("toggle", "بدل_عقدة_شجرة"),
        "toggle_tree_node": tree_set("toggle", "toggle_tree_node"),
        "وسع_عقدة_شجرة": tree_set("expand", "وسع_عقدة_شجرة"),
        "expand_tree_node": tree_set("expand", "expand_tree_node"),
        "اطو_عقدة_شجرة": tree_set("collapse", "اطو_عقدة_شجرة"),
        "collapse_tree_node": tree_set("collapse",
                                       "collapse_tree_node"),
        "اضغط_عقدة_شجرة": b_tree_press,
        "press_tree_node": b_tree_press,
        "قيمة_لوحة_ألوان": getter("لوحة_ألوان", "قيمة_لوحة_ألوان"),
        "palette_value": getter("لوحة_ألوان", "palette_value"),
        "عين_لون_لوحة": palette_pick("عين_لون_لوحة", False),
        "set_palette_color": palette_pick("set_palette_color", False),
        "اضغط_لون_لوحة": palette_pick("اضغط_لون_لوحة", True),
        "press_palette_color": palette_pick("press_palette_color",
                                            True),
        "قيمة_رمز": getter("إدخال_رمز", "قيمة_رمز"),
        "otp_value": getter("إدخال_رمز", "otp_value"),
        "عين_رمز": b_otp_set, "set_otp": b_otp_set,
        "اضف_رقم_رمز": b_otp_append,
        "append_otp_digit": b_otp_append,
        "امسح_رقم_رمز": b_otp_back, "backspace_otp": b_otp_back,
        "امسح_رمز": b_otp_clear, "clear_otp": b_otp_clear,
        "هل_رمز_كامل": b_otp_complete, "otp_complete": b_otp_complete,
        "قيمة_توقيع": getter("لوحة_توقيع", "قيمة_توقيع"),
        "signature_value": getter("لوحة_توقيع", "signature_value"),
        "ضف_خط_توقيع": b_sig_add,
        "add_signature_stroke": b_sig_add,
        "امسح_توقيع": b_sig_clear, "clear_signature": b_sig_clear,
        "هل_توقيع_فاضي": b_sig_empty,
        "signature_empty": b_sig_empty,
        "أيام_في_شهر": lambda a, ln: days_in_month(a[0], a[1]),
        "month_day_count": lambda a, ln: days_in_month(a[0], a[1]),
        "أول_يوم_في_شهر": lambda a, ln: first_weekday(a[0], a[1]),
        "first_weekday": lambda a, ln: first_weekday(a[0], a[1]),
        "تنسيق_حجم": lambda a, ln: format_size(a[0]),
        "format_size": lambda a, ln: format_size(a[0]),
        "نسبة_تغير": lambda a, ln: percent_change(a[0], a[1]),
        "percent_change": lambda a, ln: percent_change(a[0], a[1]),
        "مكونات_أندرويد٤٠": lambda a, ln: list(ANDROID40_COMPONENTS),
        "android40_components": lambda a, ln: list(
            ANDROID40_COMPONENTS),
    }
    return builtins
