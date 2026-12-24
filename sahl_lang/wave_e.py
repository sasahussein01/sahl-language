"""موجة E (3 ساعات) — ألعاب ووسائط وذكاء وويب: 16 مكوناً
جديداً مميزاً عن موجة 42 (اللي كانت رسوم/حقول/زجاج):
ألعاب (لوحة نقاط، شريط حياة، خريطة مستويات، عصا تحكم
افتراضية)، وسائط (شريط ترجمة فيديو، قص صوت تفاعلي،
مقارنة صور قبل/بعد، منتقي فلتر صورة)، ذكاء (بطاقة نموذج،
محرر طلب بقالب ومتغيرات، مقياس ثقة، قائمة أدوات)، وويب
(شريط روابط محفوظة، مدير تبويبات، بطاقة مقال، مؤشر
تحميل). نفس الدلالات في runtime/com/sahl/runtime/
SahlWaveE.java.

حدود صادقة: المفسر بيحتفظ بحالة المكون وبينادي الرد عند
التغيير وبيطبع سطر معاينة بس — مابيرسمش Canvas ولا بيعرض
صور أصول ولا بيشغل صوت/فيديو. الرسم واللمس والصور الحقيقية
في APK بس. بطاقة النموذج ومحرر الطلب وقائمة الأدوات حالة
وإعدادات محلية، مش نموذج ذكاء ولا اتصال بأي خدمة؛ مدير
التبويبات وشريط الروابط حالة تنقل من بيانات معطاة (روابط
https بس) مش محرك متصفح، ومؤشر التحميل حالة معروضة مش
تنزيل فعلي، وقص الصوت اختيار مدى مش تحرير ملف صوت.
"""
import math
import re

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError

__all__ = ["WAVE_E_ARITY", "WAVE_E_CONTAINER", "check_wave_e",
           "make_wave_e_builtins", "WAVE_E_COMPONENTS",
           "health_percent", "points_winner", "joystick_direction",
           "format_media_time", "fill_prompt_template",
           "prompt_variables", "confidence_level",
           "article_reading_minutes", "validate_players",
           "validate_levels_e", "validate_cues", "validate_tools",
           "validate_links", "normalize_https"]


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


# ---------------- دوال نقية (مفسر = Java بالحرف) ----------------
def normalize_https(value):
    """ينضف رابطاً لـhttps بس؛ أي مخطط تاني أو مضيف غلط = \"\"."""
    text = _text(value).strip().replace(" ", "")
    if not text:
        return ""
    if text.lower().startswith("http://"):
        text = "https://" + text[7:]
    elif "://" in text:
        if not text.lower().startswith("https://"):
            return ""
    elif ":" in text.split("/")[0]:
        return ""
    else:
        text = "https://" + text
    rest = text[8:]
    host = rest.split("/")[0].split("?")[0].split("#")[0]
    if not host or "." not in host or host.startswith(".") \
            or host.endswith(".") or ".." in host:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9.\-]+(:\d{1,5})?", host):
        return ""
    return text


def health_percent(current, maximum):
    maximum = _num(maximum)
    if maximum <= 0:
        return 0
    pct = max(0.0, min(100.0, _num(current) / maximum * 100))
    return _round1(pct)


def _player_pair(item):
    if isinstance(item, dict):
        name = _text(item.get("اسم", item.get(
            "name", item.get("عنوان", item.get("title", "")))))
        score = _num(item.get("نقاط", item.get(
            "score", item.get("قيمة", item.get("value", 0)))))
        return name, score
    if isinstance(item, (list, tuple)) and len(item) >= 2:
        return _text(item[0]), _num(item[1])
    return "", 0.0


def points_winner(players):
    """اسم صاحب أعلى نقاط (الأول عند التعادل) أو \"\" لو فاضية."""
    if not isinstance(players, (list, tuple)) or not players:
        return ""
    best_name, best_score = "", None
    for item in players:
        name, score = _player_pair(item)
        if best_score is None or score > best_score:
            best_name, best_score = name, score
    return best_name


def joystick_direction(x, y, deadzone=0.15):
    """اتجاه عصا من إحداثيات شاشة (-1..1، ص موجب لتحت)."""
    x, y = _num(x), _num(y)
    zone = max(0.0, min(0.9, _num(deadzone)))
    if math.hypot(x, y) <= zone:
        return "ثابت"
    angle = math.degrees(math.atan2(-y, x))  # فوق = موجب
    if angle < 0:
        angle += 360
    names = ["يمين", "يمين فوق", "فوق", "يسار فوق",
             "يسار", "يسار تحت", "تحت", "يمين تحت"]
    return names[int((angle + 22.5) // 45) % 8]


def format_media_time(seconds):
    total = int(max(0.0, _num(seconds)))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


_VAR_RE = re.compile(r"\{([^{}]+)\}")


def prompt_variables(template):
    out = []
    for name in _VAR_RE.findall(_text(template)):
        name = name.strip()
        if name and name not in out:
            out.append(name)
    return out


def fill_prompt_template(template, values):
    """يملأ {متغير} من قاموس؛ الناقص يفضل زي ما هو {متغير}."""
    vals = values if isinstance(values, dict) else {}

    def repl(match):
        name = match.group(1).strip()
        if name in vals:
            return _text(vals[name])
        return match.group(0)
    return _VAR_RE.sub(repl, _text(template))


def confidence_level(percent):
    pct = max(0.0, min(100.0, _num(percent)))
    if pct < 50:
        return "منخفضة"
    if pct < 75:
        return "متوسطة"
    if pct < 90:
        return "عالية"
    return "عالية جداً"


def article_reading_minutes(words):
    words = _num(words)
    if words <= 0:
        return 0
    return max(1, math.ceil(words / 200))


# ---------------- تحقق مدخلات المكونات ----------------
def _items(value, lo, hi, label, line):
    if not isinstance(value, (list, tuple)) \
            or not lo <= len(value) <= hi:
        raise SahlError(
            f"{label} بياخد من {lo} لـ{hi} عنصراً", line)
    return value


def validate_players(value, line=None):
    out, names = [], set()
    for item in _items(value, 2, 8, "لوحة_نقاط_لعبة", line):
        name, score = _player_pair(item)
        if not name or name in names:
            raise SahlError(
                "لاعب لوحة نقاط من غير اسم أو اسمه مكرر", line)
        if score < 0:
            raise SahlError("نقاط اللاعب ماينفعش تكون سالبة", line)
        names.add(name)
        out.append({"اسم": name, "نقاط": _norm(score)})
    return out


def validate_levels_e(value, line=None):
    out, titles = [], set()
    for item in _items(value, 2, 30, "خريطة_مستوى_لعبة", line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            stars = int(_clamp(item.get("نجوم",
                                        item.get("stars", 0)), 0, 3))
        else:
            title, stars = _text(item), 0
        if not title or title in titles:
            raise SahlError(
                "مستوى لعبة من غير عنوان أو عنوانه مكرر", line)
        titles.add(title)
        out.append({"عنوان": title, "نجوم": stars})
    return out


def validate_cues(value, line=None):
    out, last = [], None
    for item in _items(value, 1, 100, "شريط_ترجمة_فيديو", line):
        if isinstance(item, dict):
            at = _num(item.get("وقت", item.get("time", -1)))
            text = _text(item.get("نص", item.get("text", "")))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            at, text = _num(item[0]), _text(item[1])
        else:
            raise SahlError("سطر ترجمة لازم {وقت، نص}", line)
        if at < 0 or not text:
            raise SahlError(
                "سطر ترجمة وقته سالب أو نصه فاضي", line)
        if last is not None and at < last:
            raise SahlError(
                "أسطر الترجمة لازم مرتبة بالوقت تصاعدياً", line)
        last = at
        out.append({"وقت": _norm(at), "نص": text})
    return out


def validate_filters(value, line=None):
    out, seen = [], set()
    for item in _items(value, 2, 12, "منتقي_فلتر_صورة", line):
        title = _text(item.get("عنوان", item.get("title", ""))) \
            if isinstance(item, dict) else _text(item)
        if not title or title in seen:
            raise SahlError("فلتر صورة فاضي أو مكرر", line)
        seen.add(title)
        out.append(title)
    return out


def validate_tools(value, line=None):
    out, names = [], set()
    for item in _items(value, 1, 20, "قائمة_أدوات_ذكاء", line):
        if isinstance(item, dict):
            name = _text(item.get("اسم", item.get(
                "name", item.get("عنوان", item.get("title", "")))))
            desc = _text(item.get("وصف", item.get("desc", "")))
            on = item.get("مفعل", item.get("enabled", True))
            on = True if on is None else bool(on)
        else:
            name, desc, on = _text(item), "", True
        if not name or name in names:
            raise SahlError(
                "أداة ذكاء من غير اسم أو اسمها مكرر", line)
        names.add(name)
        out.append({"اسم": name, "وصف": desc, "مفعل": on})
    return out


def validate_links(value, lo, hi, label, line=None):
    out, titles = [], set()
    for item in _items(value, lo, hi, label, line):
        if isinstance(item, dict):
            title = _text(item.get("عنوان", item.get("title", "")))
            url = normalize_https(item.get(
                "رابط", item.get("url", "")))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            title, url = _text(item[0]), normalize_https(item[1])
        else:
            raise SahlError(f"عنصر {label} لازم {{عنوان، رابط}}", line)
        if not title or title in titles:
            raise SahlError(
                f"عنصر {label} من غير عنوان أو عنوانه مكرر", line)
        if not url:
            raise SahlError(
                f"{label} روابط https بس: «{title}»", line)
        titles.add(title)
        out.append({"عنوان": title, "رابط": url})
    return out


# اسم سهل/إنجليزي -> (أدنى، أقصى، دالة Java) — من غير حاوية
_SPECS = [
    ("قيمة_نقاط_لعبة", "scoreboard_value", "scoreboardValue", 1, 1),
    ("ضف_نقاط_لعبة", "add_game_points", "addGamePoints", 3, 3),
    ("فائز_لوحة_نقاط", "scoreboard_winner", "scoreboardWinner", 1, 1),
    ("صفر_نقاط_لعبة", "reset_scoreboard", "resetScoreboard", 1, 1),
    ("حدث_نقاط_لعبة", "update_scoreboard", "updateScoreboard", 2, 2),
    ("قيمة_حياة", "health_value", "healthValue", 1, 1),
    ("عين_حياة", "set_health", "setHealth", 2, 2),
    ("ضرر_لعبة", "damage_game", "damageGame", 2, 2),
    ("شفاء_لعبة", "heal_game", "healGame", 2, 2),
    ("نسبة_حياة_شريط", "health_bar_percent", "healthBarPercent", 1, 1),
    ("هل_حي_لعبة", "is_game_alive", "isGameAlive", 1, 1),
    ("قيمة_مستوى_لعبة", "level_map_value", "levelMapValue", 1, 1),
    ("اختر_مستوى_لعبة", "select_game_level", "selectGameLevel", 2, 2),
    ("اكمل_مستوى_لعبة", "complete_game_level",
     "completeGameLevel", 1, 2),
    ("تقدم_مستويات", "level_map_progress", "levelMapProgress", 1, 1),
    ("قيمة_عصا_تحكم", "joystick_value", "joystickValue", 1, 1),
    ("حرك_عصا_تحكم", "move_joystick", "moveJoystick", 3, 3),
    ("صفر_عصا_تحكم", "reset_joystick", "resetJoystick", 1, 1),
    ("اتجاه_عصا_حالية", "joystick_current_direction",
     "joystickCurrentDirection", 1, 1),
    ("قيمة_ترجمة_فيديو", "subtitle_value", "subtitleValue", 1, 1),
    ("انتقل_ترجمة_فيديو", "seek_subtitle", "seekSubtitle", 2, 2),
    ("ترجمة_تالية", "next_subtitle", "nextSubtitle", 1, 1),
    ("ترجمة_سابقة", "previous_subtitle", "previousSubtitle", 1, 1),
    ("قيمة_قص_صوت", "audio_trim_value", "audioTrimValue", 1, 1),
    ("عين_قص_صوت", "set_audio_trim", "setAudioTrim", 3, 3),
    ("مدة_قص_صوت", "audio_trim_length", "audioTrimLength", 1, 1),
    ("قيمة_مقارنة_صور", "image_compare_value",
     "imageCompareValue", 1, 1),
    ("عين_مقارنة_صور", "set_image_compare", "setImageCompare", 2, 2),
    ("قيمة_فلتر_صورة", "image_filter_value", "imageFilterValue", 1, 1),
    ("اختر_فلتر_صورة", "select_image_filter",
     "selectImageFilter", 2, 2),
    ("عين_شدة_فلتر", "set_filter_intensity",
     "setFilterIntensity", 2, 2),
    ("قيمة_نموذج_ذكاء", "ai_model_value", "aiModelValue", 1, 1),
    ("عين_حرارة_نموذج", "set_model_temperature",
     "setModelTemperature", 2, 2),
    ("قيمة_طلب_ذكاء", "ai_prompt_value", "aiPromptValue", 1, 1),
    ("عين_متغير_طلب", "set_prompt_variable",
     "setPromptVariable", 3, 3),
    ("متغيرات_طلب_ناقصة", "prompt_missing_variables",
     "promptMissingVariables", 1, 1),
    ("قالب_طلب_حالي", "prompt_template", "promptTemplate", 1, 1),
    ("قيمة_ثقة_ذكاء", "ai_confidence_value", "aiConfidenceValue", 1, 1),
    ("عين_ثقة_ذكاء", "set_ai_confidence", "setAiConfidence", 2, 2),
    ("وصف_ثقة_ذكاء", "ai_confidence_label", "aiConfidenceLabel", 1, 1),
    ("قيمة_أدوات_ذكاء", "ai_tools_value", "aiToolsValue", 1, 1),
    ("بدل_أداة_ذكاء", "toggle_ai_tool", "toggleAiTool", 2, 2),
    ("عين_أداة_ذكاء", "set_ai_tool", "setAiTool", 3, 3),
    ("أدوات_مفعلة", "enabled_ai_tools", "enabledAiTools", 1, 1),
    ("قيمة_روابط_ويب", "bookmarks_value", "bookmarksValue", 1, 1),
    ("افتح_رابط_محفوظ", "open_bookmark", "openBookmark", 2, 2),
    ("ضف_رابط_محفوظ", "add_bookmark", "addBookmark", 3, 3),
    ("رابط_محفوظ_حالي", "current_bookmark", "currentBookmark", 1, 1),
    ("قيمة_تبويبات_ويب", "web_tabs_value", "webTabsValue", 1, 1),
    ("اختر_تبويب_ويب", "select_web_tab", "selectWebTab", 2, 2),
    ("ضف_تبويب_ويب", "add_web_tab", "addWebTab", 3, 3),
    ("اقفل_تبويب_ويب", "close_web_tab", "closeWebTab", 2, 2),
    ("قيمة_مقال_ويب", "web_article_value", "webArticleValue", 1, 1),
    ("بدل_حفظ_مقال", "toggle_save_article", "toggleSaveArticle", 1, 1),
    ("هل_مقال_محفوظ", "is_article_saved", "isArticleSaved", 1, 1),
    ("قيمة_تحميل_ويب", "web_download_value", "webDownloadValue", 1, 1),
    ("حدث_تحميل_ويب", "update_web_download",
     "updateWebDownload", 2, 2),
    ("اوقف_تحميل_ويب", "pause_web_download", "pauseWebDownload", 1, 1),
    ("استأنف_تحميل_ويب", "resume_web_download",
     "resumeWebDownload", 1, 1),
    ("افشل_تحميل_ويب", "fail_web_download", "failWebDownload", 1, 1),
    ("نسبة_حياة", "health_percent", "healthPercent", 2, 2),
    ("فائز_نقاط", "points_winner", "pointsWinner", 1, 1),
    ("اتجاه_عصا", "joystick_direction", "joystickDirection", 2, 3),
    ("تنسيق_وقت_وسائط", "format_media_time", "formatMediaTime", 1, 1),
    ("ملء_قالب_طلب", "fill_prompt_template",
     "fillPromptTemplate", 2, 2),
    ("متغيرات_قالب_طلب", "prompt_variables", "promptVariables", 1, 1),
    ("مستوى_ثقة", "confidence_level", "confidenceLevel", 1, 1),
    ("وقت_قراءة_مقال", "article_reading_minutes",
     "articleReadingMinutes", 1, 1),
    ("مكونات_ألعاب_وسائط_ذكاء_ويب", "wave_e_components",
     "waveEComponents", 0, 0),
]
WAVE_E_ARITY = {}
for _ar, _en, _java, _lo, _hi in _SPECS:
    WAVE_E_ARITY[_ar] = (_lo, _hi, f"SahlWaveE.{_java}")
    WAVE_E_ARITY[_en] = (_lo, _hi, f"SahlWaveE.{_java}")

_CONTAINER_SPECS = [
    ("لوحة_نقاط_لعبة", "game_scoreboard", "gameScoreboard"),
    ("شريط_حياة_لعبة", "game_health_bar", "gameHealthBar"),
    ("خريطة_مستوى_لعبة", "game_level_map", "gameLevelMap"),
    ("عصا_تحكم_افتراضية", "virtual_joystick", "virtualJoystick"),
    ("شريط_ترجمة_فيديو", "video_subtitle_track", "videoSubtitleTrack"),
    ("قص_صوت_تفاعلي", "audio_trimmer", "audioTrimmer"),
    ("مقارنة_صور_قبل_بعد", "before_after_image", "beforeAfterImage"),
    ("منتقي_فلتر_صورة", "image_filter_picker", "imageFilterPicker"),
    ("بطاقة_نموذج_ذكاء", "ai_model_card", "aiModelCard"),
    ("محرر_طلب_ذكاء", "ai_prompt_editor", "aiPromptEditor"),
    ("مقياس_ثقة_ذكاء", "ai_confidence_meter", "aiConfidenceMeter"),
    ("قائمة_أدوات_ذكاء", "ai_tool_list", "aiToolList"),
    ("شريط_روابط_ويب", "web_bookmark_rail", "webBookmarkRail"),
    ("مدير_تبويبات_ويب", "web_tab_manager", "webTabManager"),
    ("بطاقة_مقال_ويب", "web_article_card", "webArticleCard"),
    ("مؤشر_تحميل_ويب", "web_download_indicator",
     "webDownloadIndicator"),
]
WAVE_E_CONTAINER = {}
for _ar, _en, _java in _CONTAINER_SPECS:
    WAVE_E_CONTAINER[_ar] = f"SahlWaveE.{_java}"
    WAVE_E_CONTAINER[_en] = f"SahlWaveE.{_java}"
WAVE_E_COMPONENTS = [ar for ar, _en, _java in _CONTAINER_SPECS]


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


def check_wave_e(stmts, errors):
    """فحص دلالي للحرفيات: لاعبين/مستويات/ترجمة/أدوات/روابط."""
    list_checks = {
        "لوحة_نقاط_لعبة": validate_players,
        "game_scoreboard": validate_players,
        "خريطة_مستوى_لعبة": validate_levels_e,
        "game_level_map": validate_levels_e,
        "شريط_ترجمة_فيديو": validate_cues,
        "video_subtitle_track": validate_cues,
        "منتقي_فلتر_صورة": validate_filters,
        "image_filter_picker": validate_filters,
        "قائمة_أدوات_ذكاء": validate_tools,
        "ai_tool_list": validate_tools,
        "شريط_روابط_ويب": lambda v, ln: validate_links(
            v, 1, 24, "شريط_روابط_ويب", ln),
        "web_bookmark_rail": lambda v, ln: validate_links(
            v, 1, 24, "شريط_روابط_ويب", ln),
        "مدير_تبويبات_ويب": lambda v, ln: validate_links(
            v, 1, 12, "مدير_تبويبات_ويب", ln),
        "web_tab_manager": lambda v, ln: validate_links(
            v, 1, 12, "مدير_تبويبات_ويب", ln),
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
                if name in ("بطاقة_مقال_ويب", "web_article_card") \
                        and len(args) > 2:
                    lit = _literal(args[2])
                    if isinstance(lit, str) and lit \
                            and not normalize_https(lit):
                        errors.append(SahlError(
                            "بطاقة_مقال_ويب رابط https بس: "
                            f"«{lit}»", node[3]))
                if name in ("شريط_حياة_لعبة", "game_health_bar") \
                        and len(args) > 2:
                    maximum = _literal(args[2])
                    if isinstance(maximum, (int, float)) \
                            and maximum <= 0:
                        errors.append(SahlError(
                            "شريط_حياة_لعبة الحد الأقصى لازم موجب",
                            node[3]))


def make_wave_e_builtins(out=None, call_value=None):
    """مفسر: حالة حقيقية + معاينة نصية؛ رسم/لمس/صور APK بس."""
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
        h = {"__ui_e": _kind}
        h.update(kw)
        return h

    def as_handle(v, kinds, name, line):
        if isinstance(v, dict) and v.get("__ui_e") in kinds:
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

    # ---------- ألعاب ----------
    def b_scoreboard(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "لوحة_نقاط_لعبة", line)
        players = validate_players(a[0], line)
        show(f"[لوحة نقاط لعبة: {len(players)} لاعب]")
        return handle("لوحة_نقاط_لعبة", players=players, __cb=cb)

    def scoreboard_out(h):
        return copy_list(h["players"])

    def b_scoreboard_value(a, line):
        arity(a, 1, 1, "قيمة_نقاط_لعبة", line)
        return scoreboard_out(as_handle(
            a[0], ("لوحة_نقاط_لعبة",), "قيمة_نقاط_لعبة", line))

    def b_add_points(a, line):
        arity(a, 3, 3, "ضف_نقاط_لعبة", line)
        h = as_handle(a[0], ("لوحة_نقاط_لعبة",), "ضف_نقاط_لعبة", line)
        idx = index_of([p["اسم"] for p in h["players"]], a[1],
                       line, "لاعب")
        h["players"][idx]["نقاط"] = _norm(max(
            0.0, _num(h["players"][idx]["نقاط"]) + _num(a[2])))
        fire(h, scoreboard_out(h), line)
        return scoreboard_out(h)

    def b_scoreboard_winner(a, line):
        arity(a, 1, 1, "فائز_لوحة_نقاط", line)
        h = as_handle(a[0], ("لوحة_نقاط_لعبة",),
                      "فائز_لوحة_نقاط", line)
        return points_winner(h["players"])

    def b_scoreboard_reset(a, line):
        arity(a, 1, 1, "صفر_نقاط_لعبة", line)
        h = as_handle(a[0], ("لوحة_نقاط_لعبة",),
                      "صفر_نقاط_لعبة", line)
        for p in h["players"]:
            p["نقاط"] = 0
        fire(h, scoreboard_out(h), line)
        return scoreboard_out(h)

    def b_scoreboard_update(a, line):
        arity(a, 2, 2, "حدث_نقاط_لعبة", line)
        h = as_handle(a[0], ("لوحة_نقاط_لعبة",),
                      "حدث_نقاط_لعبة", line)
        h["players"] = validate_players(a[1], line)
        fire(h, scoreboard_out(h), line)
        return scoreboard_out(h)

    def b_health(a, line):
        a, cb = split_cb(a)
        arity(a, 3, 3, "شريط_حياة_لعبة", line)
        maximum = _num(a[2])
        if maximum <= 0:
            raise SahlError(
                "شريط_حياة_لعبة الحد الأقصى لازم موجب", line)
        current = _clamp(a[1], 0, maximum)
        show(f"[شريط حياة: {_text(a[0])}]")
        return handle("شريط_حياة_لعبة", title=_text(a[0]),
                      current=current, maximum=_norm(maximum),
                      __cb=cb)

    def health_out(h):
        return {"عنوان": h["title"], "حالي": h["current"],
                "أقصى": h["maximum"],
                "نسبة": health_percent(h["current"], h["maximum"])}

    def health_set(h, value, line):
        new = _clamp(value, 0, h["maximum"])
        if new != h["current"]:
            h["current"] = new
            fire(h, health_out(h), line)
        return health_out(h)

    def b_health_value(a, line):
        arity(a, 1, 1, "قيمة_حياة", line)
        return health_out(as_handle(
            a[0], ("شريط_حياة_لعبة",), "قيمة_حياة", line))

    def b_health_set(a, line):
        arity(a, 2, 2, "عين_حياة", line)
        return health_set(as_handle(
            a[0], ("شريط_حياة_لعبة",), "عين_حياة", line), a[1], line)

    def b_damage(a, line):
        arity(a, 2, 2, "ضرر_لعبة", line)
        h = as_handle(a[0], ("شريط_حياة_لعبة",), "ضرر_لعبة", line)
        if _num(a[1]) < 0:
            raise SahlError("ضرر_لعبة القيمة ماينفعش سالبة", line)
        return health_set(h, _num(h["current"]) - _num(a[1]), line)

    def b_heal(a, line):
        arity(a, 2, 2, "شفاء_لعبة", line)
        h = as_handle(a[0], ("شريط_حياة_لعبة",), "شفاء_لعبة", line)
        if _num(a[1]) < 0:
            raise SahlError("شفاء_لعبة القيمة ماينفعش سالبة", line)
        return health_set(h, _num(h["current"]) + _num(a[1]), line)

    def b_health_percent(a, line):
        arity(a, 1, 1, "نسبة_حياة_شريط", line)
        h = as_handle(a[0], ("شريط_حياة_لعبة",),
                      "نسبة_حياة_شريط", line)
        return health_percent(h["current"], h["maximum"])

    def b_alive(a, line):
        arity(a, 1, 1, "هل_حي_لعبة", line)
        h = as_handle(a[0], ("شريط_حياة_لعبة",), "هل_حي_لعبة", line)
        return _num(h["current"]) > 0

    def b_level_map(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "خريطة_مستوى_لعبة", line)
        levels = validate_levels_e(a[0], line)
        unlocked = int(_clamp(a[2], 1, len(levels))) \
            if len(a) > 2 else 1
        current = int(_clamp(a[1], 0, unlocked - 1)) \
            if len(a) > 1 else 0
        show(f"[خريطة مستويات: {len(levels)} مستوى]")
        return handle("خريطة_مستوى_لعبة", levels=levels,
                      current=current, unlocked=unlocked,
                      completed=[], __cb=cb)

    def level_out(h):
        return {"حالي": h["current"], "مفتوح": h["unlocked"],
                "مكتمل": list(h["completed"]),
                "مستويات": copy_list(h["levels"])}

    def b_level_value(a, line):
        arity(a, 1, 1, "قيمة_مستوى_لعبة", line)
        return level_out(as_handle(
            a[0], ("خريطة_مستوى_لعبة",), "قيمة_مستوى_لعبة", line))

    def b_level_select(a, line):
        arity(a, 2, 2, "اختر_مستوى_لعبة", line)
        h = as_handle(a[0], ("خريطة_مستوى_لعبة",),
                      "اختر_مستوى_لعبة", line)
        idx = index_of([lv["عنوان"] for lv in h["levels"]], a[1],
                       line, "مستوى")
        if idx >= h["unlocked"]:
            raise SahlError(
                f"المستوى «{h['levels'][idx]['عنوان']}» لسه مقفول",
                line)
        if idx != h["current"]:
            h["current"] = idx
            fire(h, level_out(h), line)
        return level_out(h)

    def b_level_complete(a, line):
        arity(a, 1, 2, "اكمل_مستوى_لعبة", line)
        h = as_handle(a[0], ("خريطة_مستوى_لعبة",),
                      "اكمل_مستوى_لعبة", line)
        stars = int(_clamp(a[1], 0, 3)) if len(a) > 1 else 1
        cur = h["current"]
        title = h["levels"][cur]["عنوان"]
        h["levels"][cur]["نجوم"] = max(h["levels"][cur]["نجوم"],
                                       stars)
        if title not in h["completed"]:
            h["completed"].append(title)
        h["unlocked"] = max(h["unlocked"],
                            min(len(h["levels"]), cur + 2))
        if cur + 1 < len(h["levels"]):
            h["current"] = cur + 1
        fire(h, level_out(h), line)
        return level_out(h)

    def b_level_progress(a, line):
        arity(a, 1, 1, "تقدم_مستويات", line)
        h = as_handle(a[0], ("خريطة_مستوى_لعبة",),
                      "تقدم_مستويات", line)
        return _round1(len(h["completed"]) / len(h["levels"]) * 100)

    def b_joystick(a, line):
        a, cb = split_cb(a)
        arity(a, 0, 2, "عصا_تحكم_افتراضية", line)
        title = _text(a[0]) if a else "عصا تحكم"
        zone = float(_clamp(a[1], 0, 0.9)) if len(a) > 1 else 0.15
        show(f"[عصا تحكم افتراضية: {title}]")
        return handle("عصا_تحكم_افتراضية", title=title, x=0, y=0,
                      deadzone=_norm(zone), __cb=cb)

    def joystick_out(h):
        return {"س": h["x"], "ص": h["y"],
                "اتجاه": joystick_direction(h["x"], h["y"],
                                            h["deadzone"]),
                "قوة": _round1(min(1.0, math.hypot(
                    _num(h["x"]), _num(h["y"]))) * 100)}

    def b_joystick_value(a, line):
        arity(a, 1, 1, "قيمة_عصا_تحكم", line)
        return joystick_out(as_handle(
            a[0], ("عصا_تحكم_افتراضية",), "قيمة_عصا_تحكم", line))

    def b_joystick_move(a, line):
        arity(a, 3, 3, "حرك_عصا_تحكم", line)
        h = as_handle(a[0], ("عصا_تحكم_افتراضية",),
                      "حرك_عصا_تحكم", line)
        x, y = _clamp(a[1], -1, 1), _clamp(a[2], -1, 1)
        if x != h["x"] or y != h["y"]:
            h["x"], h["y"] = x, y
            fire(h, joystick_out(h), line)
        return joystick_out(h)

    def b_joystick_reset(a, line):
        arity(a, 1, 1, "صفر_عصا_تحكم", line)
        h = as_handle(a[0], ("عصا_تحكم_افتراضية",),
                      "صفر_عصا_تحكم", line)
        return b_joystick_move([h, 0, 0], line)

    def b_joystick_dir(a, line):
        arity(a, 1, 1, "اتجاه_عصا_حالية", line)
        h = as_handle(a[0], ("عصا_تحكم_افتراضية",),
                      "اتجاه_عصا_حالية", line)
        return joystick_direction(h["x"], h["y"], h["deadzone"])

    # ---------- وسائط ----------
    def b_subtitles(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "شريط_ترجمة_فيديو", line)
        cues = validate_cues(a[0], line)
        duration = _num(a[1])
        if duration <= 0:
            raise SahlError(
                "شريط_ترجمة_فيديو المدة لازم موجبة", line)
        if _num(cues[-1]["وقت"]) > duration:
            raise SahlError(
                "آخر سطر ترجمة بعد مدة الفيديو", line)
        show(f"[شريط ترجمة فيديو: {len(cues)} سطر]")
        return handle("شريط_ترجمة_فيديو", cues=cues,
                      duration=_norm(duration), time=0, __cb=cb)

    def subtitle_index(h):
        idx = -1
        for i, cue in enumerate(h["cues"]):
            if _num(cue["وقت"]) <= _num(h["time"]):
                idx = i
        return idx

    def subtitle_out(h):
        idx = subtitle_index(h)
        return {"وقت": h["time"], "مدة": h["duration"], "رقم": idx,
                "نص": h["cues"][idx]["نص"] if idx >= 0 else ""}

    def subtitle_seek(h, seconds, line):
        new = _clamp(seconds, 0, h["duration"])
        if new != h["time"]:
            h["time"] = new
            fire(h, subtitle_out(h), line)
        return subtitle_out(h)

    def b_subtitle_value(a, line):
        arity(a, 1, 1, "قيمة_ترجمة_فيديو", line)
        return subtitle_out(as_handle(
            a[0], ("شريط_ترجمة_فيديو",), "قيمة_ترجمة_فيديو", line))

    def b_subtitle_seek(a, line):
        arity(a, 2, 2, "انتقل_ترجمة_فيديو", line)
        return subtitle_seek(as_handle(
            a[0], ("شريط_ترجمة_فيديو",), "انتقل_ترجمة_فيديو", line),
            a[1], line)

    def b_subtitle_next(a, line):
        arity(a, 1, 1, "ترجمة_تالية", line)
        h = as_handle(a[0], ("شريط_ترجمة_فيديو",), "ترجمة_تالية", line)
        idx = subtitle_index(h)
        if idx + 1 < len(h["cues"]):
            return subtitle_seek(h, h["cues"][idx + 1]["وقت"], line)
        return subtitle_out(h)

    def b_subtitle_prev(a, line):
        arity(a, 1, 1, "ترجمة_سابقة", line)
        h = as_handle(a[0], ("شريط_ترجمة_فيديو",), "ترجمة_سابقة", line)
        idx = subtitle_index(h)
        if idx > 0:
            return subtitle_seek(h, h["cues"][idx - 1]["وقت"], line)
        return subtitle_seek(h, 0, line)

    def b_trim(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "قص_صوت_تفاعلي", line)
        duration = _num(a[1])
        if duration <= 0:
            raise SahlError("قص_صوت_تفاعلي المدة لازم موجبة", line)
        start = _clamp(a[2], 0, duration) if len(a) > 2 else 0
        end = _clamp(a[3], 0, duration) if len(a) > 3 \
            else _norm(duration)
        if _num(end) <= _num(start):
            raise SahlError(
                "قص_صوت_تفاعلي النهاية لازم بعد البداية", line)
        show(f"[قص صوت تفاعلي: {_text(a[0])}]")
        return handle("قص_صوت_تفاعلي", title=_text(a[0]),
                      duration=_norm(duration), start=start, end=end,
                      __cb=cb)

    def trim_out(h):
        return {"عنوان": h["title"], "مدة": h["duration"],
                "بداية": h["start"], "نهاية": h["end"],
                "مدة_مختارة": _norm(_num(h["end"])
                                    - _num(h["start"]))}

    def b_trim_value(a, line):
        arity(a, 1, 1, "قيمة_قص_صوت", line)
        return trim_out(as_handle(
            a[0], ("قص_صوت_تفاعلي",), "قيمة_قص_صوت", line))

    def b_trim_set(a, line):
        arity(a, 3, 3, "عين_قص_صوت", line)
        h = as_handle(a[0], ("قص_صوت_تفاعلي",), "عين_قص_صوت", line)
        start = _clamp(a[1], 0, h["duration"])
        end = _clamp(a[2], 0, h["duration"])
        if _num(end) <= _num(start):
            raise SahlError(
                "عين_قص_صوت النهاية لازم بعد البداية", line)
        if start != h["start"] or end != h["end"]:
            h["start"], h["end"] = start, end
            fire(h, trim_out(h), line)
        return trim_out(h)

    def b_trim_length(a, line):
        arity(a, 1, 1, "مدة_قص_صوت", line)
        h = as_handle(a[0], ("قص_صوت_تفاعلي",), "مدة_قص_صوت", line)
        return _norm(_num(h["end"]) - _num(h["start"]))

    def b_compare_img(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 3, "مقارنة_صور_قبل_بعد", line)
        before, after = _text(a[0]), _text(a[1])
        if not before or not after:
            raise SahlError(
                "مقارنة_صور_قبل_بعد محتاجة مسارين صور أصول", line)
        percent = _clamp(a[2], 0, 100) if len(a) > 2 else 50
        show("[مقارنة صور قبل وبعد]")
        return handle("مقارنة_صور_قبل_بعد", before=before,
                      after=after, percent=percent, __cb=cb)

    def compare_out(h):
        return {"قبل": h["before"], "بعد": h["after"],
                "نسبة": h["percent"]}

    def b_compare_value(a, line):
        arity(a, 1, 1, "قيمة_مقارنة_صور", line)
        return compare_out(as_handle(
            a[0], ("مقارنة_صور_قبل_بعد",), "قيمة_مقارنة_صور", line))

    def b_compare_set(a, line):
        arity(a, 2, 2, "عين_مقارنة_صور", line)
        h = as_handle(a[0], ("مقارنة_صور_قبل_بعد",),
                      "عين_مقارنة_صور", line)
        new = _clamp(a[1], 0, 100)
        if new != h["percent"]:
            h["percent"] = new
            fire(h, compare_out(h), line)
        return compare_out(h)

    def b_filter(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "منتقي_فلتر_صورة", line)
        filters = validate_filters(a[0], line)
        current = index_of(filters, a[1], line, "فلتر") \
            if len(a) > 1 else 0
        intensity = _clamp(a[2], 0, 100) if len(a) > 2 else 70
        show(f"[منتقي فلتر صورة: {len(filters)} فلتر]")
        return handle("منتقي_فلتر_صورة", filters=filters,
                      current=current, intensity=intensity, __cb=cb)

    def filter_out(h):
        return {"فلتر": h["filters"][h["current"]],
                "رقم": h["current"], "شدة": h["intensity"]}

    def b_filter_value(a, line):
        arity(a, 1, 1, "قيمة_فلتر_صورة", line)
        return filter_out(as_handle(
            a[0], ("منتقي_فلتر_صورة",), "قيمة_فلتر_صورة", line))

    def b_filter_select(a, line):
        arity(a, 2, 2, "اختر_فلتر_صورة", line)
        h = as_handle(a[0], ("منتقي_فلتر_صورة",),
                      "اختر_فلتر_صورة", line)
        idx = index_of(h["filters"], a[1], line, "فلتر")
        if idx != h["current"]:
            h["current"] = idx
            fire(h, filter_out(h), line)
        return filter_out(h)

    def b_filter_intensity(a, line):
        arity(a, 2, 2, "عين_شدة_فلتر", line)
        h = as_handle(a[0], ("منتقي_فلتر_صورة",),
                      "عين_شدة_فلتر", line)
        new = _clamp(a[1], 0, 100)
        if new != h["intensity"]:
            h["intensity"] = new
            fire(h, filter_out(h), line)
        return filter_out(h)

    # ---------- ذكاء ----------
    def b_model(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 4, "بطاقة_نموذج_ذكاء", line)
        context = int(_num(a[2])) if len(a) > 2 else 8192
        if context <= 0:
            raise SahlError(
                "بطاقة_نموذج_ذكاء سياق الرموز لازم موجب", line)
        temp = _clamp(a[3], 0, 2) if len(a) > 3 else 0.7
        show(f"[بطاقة نموذج ذكاء: {_text(a[0])}]")
        return handle("بطاقة_نموذج_ذكاء", name=_text(a[0]),
                      desc=_text(a[1]), context=context,
                      temperature=temp, __cb=cb)

    def model_out(h):
        return {"اسم": h["name"], "وصف": h["desc"],
                "سياق": h["context"], "حرارة": h["temperature"]}

    def b_model_value(a, line):
        arity(a, 1, 1, "قيمة_نموذج_ذكاء", line)
        return model_out(as_handle(
            a[0], ("بطاقة_نموذج_ذكاء",), "قيمة_نموذج_ذكاء", line))

    def b_model_temp(a, line):
        arity(a, 2, 2, "عين_حرارة_نموذج", line)
        h = as_handle(a[0], ("بطاقة_نموذج_ذكاء",),
                      "عين_حرارة_نموذج", line)
        new = _clamp(a[1], 0, 2)
        if new != h["temperature"]:
            h["temperature"] = new
            fire(h, model_out(h), line)
        return model_out(h)

    def b_prompt(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "محرر_طلب_ذكاء", line)
        template = _text(a[0])
        if not template:
            raise SahlError("محرر_طلب_ذكاء القالب فاضي", line)
        values = {}
        if len(a) > 1 and a[1] is not None:
            if not isinstance(a[1], dict):
                raise SahlError(
                    "محرر_طلب_ذكاء المتغيرات قاموس", line)
            values = {_text(k): _text(v) for k, v in a[1].items()}
        show("[محرر طلب ذكاء]")
        return handle("محرر_طلب_ذكاء", template=template,
                      values=values, __cb=cb)

    def prompt_out(h):
        return fill_prompt_template(h["template"], h["values"])

    def b_prompt_value(a, line):
        arity(a, 1, 1, "قيمة_طلب_ذكاء", line)
        return prompt_out(as_handle(
            a[0], ("محرر_طلب_ذكاء",), "قيمة_طلب_ذكاء", line))

    def b_prompt_set(a, line):
        arity(a, 3, 3, "عين_متغير_طلب", line)
        h = as_handle(a[0], ("محرر_طلب_ذكاء",),
                      "عين_متغير_طلب", line)
        name = _text(a[1]).strip()
        if not name:
            raise SahlError("عين_متغير_طلب اسم المتغير فاضي", line)
        if h["values"].get(name) != _text(a[2]):
            h["values"][name] = _text(a[2])
            fire(h, prompt_out(h), line)
        return prompt_out(h)

    def b_prompt_missing(a, line):
        arity(a, 1, 1, "متغيرات_طلب_ناقصة", line)
        h = as_handle(a[0], ("محرر_طلب_ذكاء",),
                      "متغيرات_طلب_ناقصة", line)
        return [v for v in prompt_variables(h["template"])
                if v not in h["values"]]

    def b_prompt_template(a, line):
        arity(a, 1, 1, "قالب_طلب_حالي", line)
        return as_handle(a[0], ("محرر_طلب_ذكاء",),
                         "قالب_طلب_حالي", line)["template"]

    def b_confidence(a, line):
        a, cb = split_cb(a)
        arity(a, 2, 2, "مقياس_ثقة_ذكاء", line)
        percent = _clamp(a[1], 0, 100)
        show(f"[مقياس ثقة ذكاء: {_text(a[0])}]")
        return handle("مقياس_ثقة_ذكاء", title=_text(a[0]),
                      percent=percent, __cb=cb)

    def confidence_out(h):
        return {"عنوان": h["title"], "نسبة": h["percent"],
                "وصف": confidence_level(h["percent"])}

    def b_confidence_value(a, line):
        arity(a, 1, 1, "قيمة_ثقة_ذكاء", line)
        return confidence_out(as_handle(
            a[0], ("مقياس_ثقة_ذكاء",), "قيمة_ثقة_ذكاء", line))

    def b_confidence_set(a, line):
        arity(a, 2, 2, "عين_ثقة_ذكاء", line)
        h = as_handle(a[0], ("مقياس_ثقة_ذكاء",),
                      "عين_ثقة_ذكاء", line)
        new = _clamp(a[1], 0, 100)
        if new != h["percent"]:
            h["percent"] = new
            fire(h, confidence_out(h), line)
        return confidence_out(h)

    def b_confidence_label(a, line):
        arity(a, 1, 1, "وصف_ثقة_ذكاء", line)
        h = as_handle(a[0], ("مقياس_ثقة_ذكاء",),
                      "وصف_ثقة_ذكاء", line)
        return confidence_level(h["percent"])

    def b_tools(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "قائمة_أدوات_ذكاء", line)
        tools = validate_tools(a[0], line)
        show(f"[قائمة أدوات ذكاء: {len(tools)} أداة]")
        return handle("قائمة_أدوات_ذكاء", tools=tools, __cb=cb)

    def tools_out(h):
        return copy_list(h["tools"])

    def b_tools_value(a, line):
        arity(a, 1, 1, "قيمة_أدوات_ذكاء", line)
        return tools_out(as_handle(
            a[0], ("قائمة_أدوات_ذكاء",), "قيمة_أدوات_ذكاء", line))

    def tool_index(h, value, line):
        return index_of([t["اسم"] for t in h["tools"]], value,
                        line, "أداة ذكاء")

    def b_tool_toggle(a, line):
        arity(a, 2, 2, "بدل_أداة_ذكاء", line)
        h = as_handle(a[0], ("قائمة_أدوات_ذكاء",),
                      "بدل_أداة_ذكاء", line)
        idx = tool_index(h, a[1], line)
        h["tools"][idx]["مفعل"] = not h["tools"][idx]["مفعل"]
        fire(h, tools_out(h), line)
        return tools_out(h)

    def b_tool_set(a, line):
        arity(a, 3, 3, "عين_أداة_ذكاء", line)
        h = as_handle(a[0], ("قائمة_أدوات_ذكاء",),
                      "عين_أداة_ذكاء", line)
        idx = tool_index(h, a[1], line)
        new = bool(a[2])
        if h["tools"][idx]["مفعل"] != new:
            h["tools"][idx]["مفعل"] = new
            fire(h, tools_out(h), line)
        return tools_out(h)

    def b_tools_enabled(a, line):
        arity(a, 1, 1, "أدوات_مفعلة", line)
        h = as_handle(a[0], ("قائمة_أدوات_ذكاء",),
                      "أدوات_مفعلة", line)
        return [t["اسم"] for t in h["tools"] if t["مفعل"]]

    # ---------- ويب ----------
    def b_bookmarks(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 1, "شريط_روابط_ويب", line)
        links = validate_links(a[0], 1, 24, "شريط_روابط_ويب", line)
        show(f"[شريط روابط ويب: {len(links)} رابط]")
        return handle("شريط_روابط_ويب", links=links, current=-1,
                      __cb=cb)

    def b_bookmarks_value(a, line):
        arity(a, 1, 1, "قيمة_روابط_ويب", line)
        return copy_list(as_handle(
            a[0], ("شريط_روابط_ويب",), "قيمة_روابط_ويب",
            line)["links"])

    def b_bookmark_open(a, line):
        arity(a, 2, 2, "افتح_رابط_محفوظ", line)
        h = as_handle(a[0], ("شريط_روابط_ويب",),
                      "افتح_رابط_محفوظ", line)
        idx = index_of([x["عنوان"] for x in h["links"]], a[1],
                       line, "رابط محفوظ")
        h["current"] = idx
        url = h["links"][idx]["رابط"]
        fire(h, url, line)
        return url

    def b_bookmark_add(a, line):
        arity(a, 3, 3, "ضف_رابط_محفوظ", line)
        h = as_handle(a[0], ("شريط_روابط_ويب",),
                      "ضف_رابط_محفوظ", line)
        title = _text(a[1]).strip()
        url = normalize_https(a[2])
        if not title:
            raise SahlError("ضف_رابط_محفوظ العنوان فاضي", line)
        if any(x["عنوان"] == title for x in h["links"]):
            raise SahlError(f"رابط محفوظ موجود أصلاً «{title}»", line)
        if not url:
            raise SahlError(
                f"ضف_رابط_محفوظ رابط https بس «{_text(a[2])}»", line)
        if len(h["links"]) >= 24:
            raise SahlError("شريط_روابط_ويب آخره 24 رابطاً", line)
        h["links"].append({"عنوان": title, "رابط": url})
        fire(h, copy_list(h["links"]), line)
        return copy_list(h["links"])

    def b_bookmark_current(a, line):
        arity(a, 1, 1, "رابط_محفوظ_حالي", line)
        h = as_handle(a[0], ("شريط_روابط_ويب",),
                      "رابط_محفوظ_حالي", line)
        if h["current"] < 0:
            return ""
        return h["links"][h["current"]]["رابط"]

    def b_tabs(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 2, "مدير_تبويبات_ويب", line)
        tabs = validate_links(a[0], 1, 12, "مدير_تبويبات_ويب", line)
        current = index_of([t["عنوان"] for t in tabs], a[1],
                           line, "تبويب") if len(a) > 1 else 0
        show(f"[مدير تبويبات ويب: {len(tabs)} تبويب]")
        return handle("مدير_تبويبات_ويب", tabs=tabs,
                      current=current, __cb=cb)

    def tabs_out(h):
        return {"حالي": h["current"],
                "تبويبات": copy_list(h["tabs"])}

    def b_tabs_value(a, line):
        arity(a, 1, 1, "قيمة_تبويبات_ويب", line)
        return tabs_out(as_handle(
            a[0], ("مدير_تبويبات_ويب",), "قيمة_تبويبات_ويب", line))

    def b_tab_select(a, line):
        arity(a, 2, 2, "اختر_تبويب_ويب", line)
        h = as_handle(a[0], ("مدير_تبويبات_ويب",),
                      "اختر_تبويب_ويب", line)
        idx = index_of([t["عنوان"] for t in h["tabs"]], a[1],
                       line, "تبويب")
        if idx != h["current"]:
            h["current"] = idx
            fire(h, tabs_out(h), line)
        return tabs_out(h)

    def b_tab_add(a, line):
        arity(a, 3, 3, "ضف_تبويب_ويب", line)
        h = as_handle(a[0], ("مدير_تبويبات_ويب",),
                      "ضف_تبويب_ويب", line)
        title = _text(a[1]).strip()
        url = normalize_https(a[2])
        if not title:
            raise SahlError("ضف_تبويب_ويب العنوان فاضي", line)
        if any(t["عنوان"] == title for t in h["tabs"]):
            raise SahlError(f"تبويب موجود أصلاً «{title}»", line)
        if not url:
            raise SahlError(
                f"ضف_تبويب_ويب رابط https بس «{_text(a[2])}»", line)
        if len(h["tabs"]) >= 12:
            raise SahlError("مدير_تبويبات_ويب آخره 12 تبويباً", line)
        h["tabs"].append({"عنوان": title, "رابط": url})
        h["current"] = len(h["tabs"]) - 1
        fire(h, tabs_out(h), line)
        return tabs_out(h)

    def b_tab_close(a, line):
        arity(a, 2, 2, "اقفل_تبويب_ويب", line)
        h = as_handle(a[0], ("مدير_تبويبات_ويب",),
                      "اقفل_تبويب_ويب", line)
        if len(h["tabs"]) <= 1:
            raise SahlError(
                "اقفل_تبويب_ويب ماينفعش تقفل آخر تبويب", line)
        idx = index_of([t["عنوان"] for t in h["tabs"]], a[1],
                       line, "تبويب")
        del h["tabs"][idx]
        if h["current"] > idx:
            h["current"] -= 1
        h["current"] = min(h["current"], len(h["tabs"]) - 1)
        fire(h, tabs_out(h), line)
        return tabs_out(h)

    def b_article(a, line):
        a, cb = split_cb(a)
        arity(a, 4, 4, "بطاقة_مقال_ويب", line)
        url = normalize_https(a[2])
        if not url:
            raise SahlError(
                f"بطاقة_مقال_ويب رابط https بس «{_text(a[2])}»", line)
        words = int(_num(a[3]))
        if words <= 0:
            raise SahlError(
                "بطاقة_مقال_ويب عدد الكلمات لازم موجب", line)
        show(f"[بطاقة مقال ويب: {_text(a[0])}]")
        return handle("بطاقة_مقال_ويب", title=_text(a[0]),
                      source=_text(a[1]), url=url, words=words,
                      saved=False, __cb=cb)

    def article_out(h):
        return {"عنوان": h["title"], "مصدر": h["source"],
                "رابط": h["url"], "كلمات": h["words"],
                "دقائق": article_reading_minutes(h["words"]),
                "محفوظ": h["saved"]}

    def b_article_value(a, line):
        arity(a, 1, 1, "قيمة_مقال_ويب", line)
        return article_out(as_handle(
            a[0], ("بطاقة_مقال_ويب",), "قيمة_مقال_ويب", line))

    def b_article_toggle(a, line):
        arity(a, 1, 1, "بدل_حفظ_مقال", line)
        h = as_handle(a[0], ("بطاقة_مقال_ويب",),
                      "بدل_حفظ_مقال", line)
        h["saved"] = not h["saved"]
        fire(h, h["saved"], line)
        return h["saved"]

    def b_article_saved(a, line):
        arity(a, 1, 1, "هل_مقال_محفوظ", line)
        return as_handle(a[0], ("بطاقة_مقال_ويب",),
                         "هل_مقال_محفوظ", line)["saved"]

    _DL_STATES = ("جاري", "متوقف", "مكتمل", "فشل")

    def b_download(a, line):
        a, cb = split_cb(a)
        arity(a, 1, 3, "مؤشر_تحميل_ويب", line)
        percent = _clamp(a[1], 0, 100) if len(a) > 1 else 0
        state = _text(a[2]) if len(a) > 2 else "جاري"
        if state not in _DL_STATES:
            raise SahlError(
                "مؤشر_تحميل_ويب الحالة: جاري/متوقف/مكتمل/فشل", line)
        if _num(percent) >= 100:
            state = "مكتمل"
        show(f"[مؤشر تحميل ويب: {_text(a[0])}]")
        return handle("مؤشر_تحميل_ويب", name=_text(a[0]),
                      percent=percent, state=state, __cb=cb)

    def download_out(h):
        return {"اسم": h["name"], "نسبة": h["percent"],
                "حالة": h["state"]}

    def download_set(h, percent, state, line):
        if percent != h["percent"] or state != h["state"]:
            h["percent"], h["state"] = percent, state
            fire(h, download_out(h), line)
        return download_out(h)

    def b_download_value(a, line):
        arity(a, 1, 1, "قيمة_تحميل_ويب", line)
        return download_out(as_handle(
            a[0], ("مؤشر_تحميل_ويب",), "قيمة_تحميل_ويب", line))

    def b_download_update(a, line):
        arity(a, 2, 2, "حدث_تحميل_ويب", line)
        h = as_handle(a[0], ("مؤشر_تحميل_ويب",),
                      "حدث_تحميل_ويب", line)
        if h["state"] in ("مكتمل", "فشل"):
            raise SahlError(
                f"حدث_تحميل_ويب التحميل {h['state']} أصلاً", line)
        percent = _clamp(a[1], 0, 100)
        state = "مكتمل" if _num(percent) >= 100 else h["state"]
        return download_set(h, percent, state, line)

    def b_download_pause(a, line):
        arity(a, 1, 1, "اوقف_تحميل_ويب", line)
        h = as_handle(a[0], ("مؤشر_تحميل_ويب",),
                      "اوقف_تحميل_ويب", line)
        if h["state"] != "جاري":
            raise SahlError(
                "اوقف_تحميل_ويب بيوقف تحميل جاري بس", line)
        return download_set(h, h["percent"], "متوقف", line)

    def b_download_resume(a, line):
        arity(a, 1, 1, "استأنف_تحميل_ويب", line)
        h = as_handle(a[0], ("مؤشر_تحميل_ويب",),
                      "استأنف_تحميل_ويب", line)
        if h["state"] != "متوقف":
            raise SahlError(
                "استأنف_تحميل_ويب بيستأنف تحميل متوقف بس", line)
        return download_set(h, h["percent"], "جاري", line)

    def b_download_fail(a, line):
        arity(a, 1, 1, "افشل_تحميل_ويب", line)
        h = as_handle(a[0], ("مؤشر_تحميل_ويب",),
                      "افشل_تحميل_ويب", line)
        if h["state"] == "مكتمل":
            raise SahlError(
                "افشل_تحميل_ويب التحميل مكتمل أصلاً", line)
        return download_set(h, h["percent"], "فشل", line)

    def pure(fn, lo, hi, name):
        def wrapped(a, line):
            arity(a, lo, hi, name, line)
            return fn(*a)
        return wrapped

    builtins = {
        "لوحة_نقاط_لعبة": b_scoreboard, "game_scoreboard": b_scoreboard,
        "شريط_حياة_لعبة": b_health, "game_health_bar": b_health,
        "خريطة_مستوى_لعبة": b_level_map, "game_level_map": b_level_map,
        "عصا_تحكم_افتراضية": b_joystick,
        "virtual_joystick": b_joystick,
        "شريط_ترجمة_فيديو": b_subtitles,
        "video_subtitle_track": b_subtitles,
        "قص_صوت_تفاعلي": b_trim, "audio_trimmer": b_trim,
        "مقارنة_صور_قبل_بعد": b_compare_img,
        "before_after_image": b_compare_img,
        "منتقي_فلتر_صورة": b_filter, "image_filter_picker": b_filter,
        "بطاقة_نموذج_ذكاء": b_model, "ai_model_card": b_model,
        "محرر_طلب_ذكاء": b_prompt, "ai_prompt_editor": b_prompt,
        "مقياس_ثقة_ذكاء": b_confidence,
        "ai_confidence_meter": b_confidence,
        "قائمة_أدوات_ذكاء": b_tools, "ai_tool_list": b_tools,
        "شريط_روابط_ويب": b_bookmarks,
        "web_bookmark_rail": b_bookmarks,
        "مدير_تبويبات_ويب": b_tabs, "web_tab_manager": b_tabs,
        "بطاقة_مقال_ويب": b_article, "web_article_card": b_article,
        "مؤشر_تحميل_ويب": b_download,
        "web_download_indicator": b_download,
        "قيمة_نقاط_لعبة": b_scoreboard_value,
        "ضف_نقاط_لعبة": b_add_points,
        "فائز_لوحة_نقاط": b_scoreboard_winner,
        "صفر_نقاط_لعبة": b_scoreboard_reset,
        "حدث_نقاط_لعبة": b_scoreboard_update,
        "قيمة_حياة": b_health_value, "عين_حياة": b_health_set,
        "ضرر_لعبة": b_damage, "شفاء_لعبة": b_heal,
        "نسبة_حياة_شريط": b_health_percent, "هل_حي_لعبة": b_alive,
        "قيمة_مستوى_لعبة": b_level_value,
        "اختر_مستوى_لعبة": b_level_select,
        "اكمل_مستوى_لعبة": b_level_complete,
        "تقدم_مستويات": b_level_progress,
        "قيمة_عصا_تحكم": b_joystick_value,
        "حرك_عصا_تحكم": b_joystick_move,
        "صفر_عصا_تحكم": b_joystick_reset,
        "اتجاه_عصا_حالية": b_joystick_dir,
        "قيمة_ترجمة_فيديو": b_subtitle_value,
        "انتقل_ترجمة_فيديو": b_subtitle_seek,
        "ترجمة_تالية": b_subtitle_next,
        "ترجمة_سابقة": b_subtitle_prev,
        "قيمة_قص_صوت": b_trim_value, "عين_قص_صوت": b_trim_set,
        "مدة_قص_صوت": b_trim_length,
        "قيمة_مقارنة_صور": b_compare_value,
        "عين_مقارنة_صور": b_compare_set,
        "قيمة_فلتر_صورة": b_filter_value,
        "اختر_فلتر_صورة": b_filter_select,
        "عين_شدة_فلتر": b_filter_intensity,
        "قيمة_نموذج_ذكاء": b_model_value,
        "عين_حرارة_نموذج": b_model_temp,
        "قيمة_طلب_ذكاء": b_prompt_value,
        "عين_متغير_طلب": b_prompt_set,
        "متغيرات_طلب_ناقصة": b_prompt_missing,
        "قالب_طلب_حالي": b_prompt_template,
        "قيمة_ثقة_ذكاء": b_confidence_value,
        "عين_ثقة_ذكاء": b_confidence_set,
        "وصف_ثقة_ذكاء": b_confidence_label,
        "قيمة_أدوات_ذكاء": b_tools_value,
        "بدل_أداة_ذكاء": b_tool_toggle, "عين_أداة_ذكاء": b_tool_set,
        "أدوات_مفعلة": b_tools_enabled,
        "قيمة_روابط_ويب": b_bookmarks_value,
        "افتح_رابط_محفوظ": b_bookmark_open,
        "ضف_رابط_محفوظ": b_bookmark_add,
        "رابط_محفوظ_حالي": b_bookmark_current,
        "قيمة_تبويبات_ويب": b_tabs_value,
        "اختر_تبويب_ويب": b_tab_select, "ضف_تبويب_ويب": b_tab_add,
        "اقفل_تبويب_ويب": b_tab_close,
        "قيمة_مقال_ويب": b_article_value,
        "بدل_حفظ_مقال": b_article_toggle,
        "هل_مقال_محفوظ": b_article_saved,
        "قيمة_تحميل_ويب": b_download_value,
        "حدث_تحميل_ويب": b_download_update,
        "اوقف_تحميل_ويب": b_download_pause,
        "استأنف_تحميل_ويب": b_download_resume,
        "افشل_تحميل_ويب": b_download_fail,
        "نسبة_حياة": pure(health_percent, 2, 2, "نسبة_حياة"),
        "فائز_نقاط": pure(points_winner, 1, 1, "فائز_نقاط"),
        "اتجاه_عصا": pure(joystick_direction, 2, 3, "اتجاه_عصا"),
        "تنسيق_وقت_وسائط": pure(format_media_time, 1, 1,
                                 "تنسيق_وقت_وسائط"),
        "ملء_قالب_طلب": pure(fill_prompt_template, 2, 2,
                              "ملء_قالب_طلب"),
        "متغيرات_قالب_طلب": pure(prompt_variables, 1, 1,
                                  "متغيرات_قالب_طلب"),
        "مستوى_ثقة": pure(confidence_level, 1, 1, "مستوى_ثقة"),
        "وقت_قراءة_مقال": pure(article_reading_minutes, 1, 1,
                                "وقت_قراءة_مقال"),
        "مكونات_ألعاب_وسائط_ذكاء_ويب": pure(
            lambda: list(WAVE_E_COMPONENTS), 0, 0,
            "مكونات_ألعاب_وسائط_ذكاء_ويب"),
    }
    for ar, en, _java, _lo, _hi in _SPECS:
        if ar in builtins and en not in builtins:
            builtins[en] = builtins[ar]
    return builtins
