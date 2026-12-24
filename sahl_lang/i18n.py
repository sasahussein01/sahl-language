"""تدويل سهل (i18n): ترجمات من sahl.json لموارد أندرويد حقيقية.

الشكل في sahl.json:

    "locales": {
      "ar": {"عنوان": "خرائط سهل", "مرحباً": "أهلاً {اسم}"},
      "en": {"عنوان": "Sahl Maps", "مرحباً": "Hello {اسم}"}
    },
    "default_locale": "ar"

أو "locales": {"default": "ar", "ar": {...}, "en": {...}}.
المفاتيح أي نص (عربي أو إنجليزي)؛ اسم المورد في strings.xml بيبقى
``sahl_<md5(key)[:12]>`` لأن أسماء موارد أندرويد لازم ASCII، والـ
runtime (SahlI18n) بيحسب نفس البصمة وبيقرأ من الموارد فعلاً
(values/ للافتراضية وvalues-ar/ وvalues-en/ للباقي)، مع جدول
مدمج مولّد كاحتياطي لو المورد مش موجود. ``ترجمة("مفتاح")`` في
الكود و``ترجمة("مفتاح", {"اسم": "مصطفى"})`` لاستبدال {اسم}.

موجة 1.1: قيمة مفتاح ممكن تكون قاموس صيغ جمع
{"zero": ..., "one": ..., "two": ..., "few": ..., "many": ...,
"other": "{عدد} ..."} (other إجبارية) أو قسم "plurals" منفصل
بنفس شكل locales؛ بتتولد موارد <plurals> حقيقية و``جمع("مفتاح"،
عدد)`` بيختار بصيغة CLDR للعربي/الإنجليزي.
"""
import hashlib
import json
import re
from xml.sax.saxutils import escape as _xml_escape

from .errors import SahlError
from .wave11_lang import normalize_plural_forms, plural_category

_LOCALE_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z]{2,4})?$")
_DEFAULT_KEYS = ("default", "افتراضي", "الافتراضية")


def resource_name(key):
    """اسم مورد strings.xml لمفتاح ترجمة (ثابت في المترجم والruntime)."""
    digest = hashlib.md5(str(key).encode("utf-8")).hexdigest()[:12]
    return "sahl_" + digest


def parse_locales_config(raw):
    """قسم locales في sahl.json -> {default, locales} مطبّع أو None."""
    if not isinstance(raw, dict):
        return None
    locales_raw = None
    for key in ("locales", "ترجمات", "لغات"):
        if key in raw:
            locales_raw = raw[key]
            break
    plurals_raw = None
    for key in ("plurals", "جمع", "صيغ_جمع"):
        if key in raw:
            plurals_raw = raw[key]
            break
    if locales_raw is None and plurals_raw is None:
        return None
    if locales_raw is None:
        locales_raw = {}
    if not isinstance(locales_raw, dict) or (not locales_raw
                                             and not plurals_raw):
        raise SahlError(
            "sahl.json: «locales» لازم يكون قاموس لغة -> قاموس ترجمات، "
            "مثال: {\"ar\": {\"عنوان\": \"تطبيقي\"}, \"en\": {\"عنوان\": \"My App\"}}")
    if plurals_raw is not None and not isinstance(plurals_raw, dict):
        raise SahlError(
            "sahl.json: «plurals» لازم يكون قاموس لغة -> مفتاح -> صيغ جمع")
    default = None
    for key in ("default_locale", "اللغة_الافتراضية", "لغة_افتراضية"):
        if key in raw:
            default = raw[key]
            break
    locales = {}
    for code, table in locales_raw.items():
        if code in _DEFAULT_KEYS:
            if default is None:
                default = table
            continue
        if not isinstance(code, str) or not _LOCALE_RE.match(code):
            raise SahlError(
                f"sahl.json: كود لغة غلط «{code}» — مثال: ar أو en أو ar-EG")
        code = code.lower() if "-" not in code else (
            code.split("-")[0].lower() + "-" + code.split("-")[1].upper())
        if not isinstance(table, dict):
            raise SahlError(
                f"sahl.json: ترجمات «{code}» لازم تكون قاموس مفتاح -> نص")
        clean = {}
        for k, v in table.items():
            if not isinstance(k, str) or not k:
                raise SahlError(
                    f"sahl.json: مفتاح ترجمة فاضي في «{code}»")
            if isinstance(v, dict):
                clean[k] = normalize_plural_forms(
                    v, f"sahl.json: جمع «{k}» في «{code}»")
            elif isinstance(v, str):
                clean[k] = v
            else:
                raise SahlError(
                    f"sahl.json: ترجمة «{k}» في «{code}» لازم تكون نص "
                    f"أو قاموس صيغ جمع، مش {type(v).__name__}")
        locales[code] = clean
    for code, table in (plurals_raw or {}).items():
        if code in _DEFAULT_KEYS:
            continue
        if not isinstance(code, str) or not _LOCALE_RE.match(code):
            raise SahlError(
                f"sahl.json: كود لغة غلط في plurals «{code}» — مثال: ar أو en")
        code = code.lower() if "-" not in code else (
            code.split("-")[0].lower() + "-" + code.split("-")[1].upper())
        if not isinstance(table, dict):
            raise SahlError(
                f"sahl.json: جمع «{code}» لازم يكون قاموس مفتاح -> صيغ")
        target = locales.setdefault(code, {})
        for k, v in table.items():
            if k in target:
                raise SahlError(
                    f"sahl.json: مفتاح الجمع «{k}» في «{code}» معرف "
                    "في locales وplurals معاً — خليه في مكان واحد")
            target[k] = normalize_plural_forms(
                v, f"sahl.json: جمع «{k}» في «{code}»")
    if not locales:
        raise SahlError("sahl.json: «locales» مفيهوش أي لغة")
    if default is None:
        default = "ar" if "ar" in locales else sorted(locales)[0]
    if not isinstance(default, str) or default not in locales:
        raise SahlError(
            f"sahl.json: اللغة الافتراضية «{default}» مش موجودة في "
            f"locales ({'، '.join(sorted(locales))})")
    return {"default": default, "locales": locales}


def _values_dir(code, default):
    if code == default:
        return "values"
    if "-" in code:
        lang, region = code.split("-", 1)
        return f"values-{lang}-r{region}"
    return f"values-{code}"


def _android_string(value):
    """تهريب قيمة نص لموارد أندرويد (strings.xml)."""
    v = str(value)
    # % لازم تتضاعف وإلا aapt2 يعتبرها تنسيق printf ويفشل/يغير النص
    v = v.replace("%", "%%")
    v = _xml_escape(v, {'"': '\\"'})
    v = v.replace("'", "\\'")
    v = v.replace("\n", "\\n").replace("\t", "\\t")
    if v[:1] in ("@", "?"):
        v = "\\" + v
    if v != v.strip():
        v = '"' + v + '"'
    return v


def strings_xml(table):
    """محتوى strings.xml لجدول ترجمات واحد."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<resources>"]
    for key in sorted(table):
        value = table[key]
        if isinstance(value, dict):
            lines.append(
                f'    <plurals name="{resource_name(key)}">')
            for cat in ("zero", "one", "two", "few", "many", "other"):
                if cat in value:
                    lines.append(
                        f'        <item quantity="{cat}">'
                        f'{_android_string(value[cat])}</item>')
            lines.append("    </plurals>")
        else:
            lines.append(
                f'    <string name="{resource_name(key)}">'
                f'{_android_string(value)}</string>')
    lines.append("</resources>")
    return "\n".join(lines) + "\n"


def locale_resource_files(config):
    """{مسار نسبي جوه res/: محتوى} لملفات strings.xml كلها.

    الافتراضية في values/ (احتياطي أندرويد لأي لغة مش معلنة)
    وكمان values-<default>/ لو فيه لغات تانية، عشان تبديل اللغة
    صراحة للافتراضية يقرأ جدولها هي مش احتياطي النظام.
    """
    if not config:
        return {}
    default = config["default"]
    out = {}
    for code, table in sorted(config["locales"].items()):
        out[f"{_values_dir(code, default)}/strings.xml"] = strings_xml(table)
        if code == default and len(config["locales"]) > 1:
            lang_dir = ("values-" + code.split("-")[0]
                        if "-" not in code else
                        f"values-{code.split('-')[0]}-r{code.split('-')[1]}")
            out[f"{lang_dir}/strings.xml"] = strings_xml(table)
    return out


def generate_i18n_java(config):
    """SahlI18nConfig.java مولّد: اللغة الافتراضية + جداول احتياطية.

    القراءة الأساسية من موارد أندرويد (strings.xml) في SahlI18n؛
    الجدول المدمج احتياطي لمفتاح مش في الموارد (بناء ملف واحد أو
    ترجمة ناقصة في لغة) وبيخلي دلالات المفسر والـAPK واحدة.
    """
    if not config:
        default, locales = "ar", {}
    else:
        default, locales = config["default"], config["locales"]
    rows, plural_rows = [], []
    for code in sorted(locales):
        for key in sorted(locales[code]):
            value = locales[code][key]
            if isinstance(value, dict):
                for cat in ("zero", "one", "two", "few", "many", "other"):
                    if cat in value:
                        plural_rows.append("        {%s, %s, %s, %s}," % (
                            json.dumps(code, ensure_ascii=False),
                            json.dumps(key, ensure_ascii=False),
                            json.dumps(cat),
                            json.dumps(value[cat], ensure_ascii=False)))
            else:
                rows.append("        {%s, %s, %s}," % (
                    json.dumps(code, ensure_ascii=False),
                    json.dumps(key, ensure_ascii=False),
                    json.dumps(value, ensure_ascii=False)))
    body = "\n".join(rows)
    plural_body = "\n".join(plural_rows)
    return f"""package com.sahl.runtime;

/** إعدادات ترجمة مولّدة من sahl.json (locales) — متعدلش يدوياً.
 *  النصوص الأساسية في موارد strings.xml وSahlI18n بيقراها
 *  من موارد أندرويد؛ الجدول ده احتياطي بس. */
public final class SahlI18nConfig {{
    private SahlI18nConfig() {{}}
    public static final String DEFAULT_LOCALE = {json.dumps(default)};
    /** صفوف {{لغة، مفتاح، نص}} من sahl.json. */
    public static final String[][] TABLE = {{
{body}
    }};
    /** صفوف {{لغة، مفتاح، صيغة جمع، نص}} — احتياطي موارد <plurals>. */
    public static final String[][] PLURAL_TABLE = {{
{plural_body}
    }};
}}
"""


def translate(config, current, key, args=None):
    """دلالات ترجمة() في المفسر: الحالية -> الافتراضية -> المفتاح نفسه."""
    text = None
    if config:
        locales = config.get("locales") or {}
        # سلسلة احتياط (موجة 26): ar-EG -> ar -> الافتراضية وسلسلتها
        chain = []
        for cand in (current, config.get("default")):
            if not cand:
                continue
            for part in (cand, str(cand).split("-")[0]):
                if part not in chain:
                    chain.append(part)
        for code in chain:
            table = locales.get(code) or {}
            if key in table:
                value = table[key]
                text = value.get("other") if isinstance(value, dict) else value
                break
    if text is None:
        text = str(key)
    if isinstance(args, dict):
        for name, value in args.items():
            text = text.replace("{" + str(name) + "}", str(value))
    return text
