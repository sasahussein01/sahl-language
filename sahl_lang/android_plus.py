"""مكونات أندرويد متقدمة (wave4): ويدجت شاشة رئيسية، روابط عميقة،
هدف مشاركة، وصلاحيات الخدمة الأمامية/العمل المجدول/البصمة.

الإعداد في sahl.json (مفاتيح عربي أو إنجليزي):

    "ويدجت": {"عنوان": "مهامي", "نص": "افتح التطبيق", "عرض": 2,
              "ارتفاع": 1, "تحديث_دقائق": 30, "صفحة": "الرئيسية"}
    "رابط_عميق": {"مخطط": "myapp", "مضيف": "open", "مسار": "/item"}
    "هدف_مشاركة": {"أنواع": ["text/plain", "image/*"], "متعدد": true}

وكمان البناء بيمسح الكود: نداء حرفي رابط_عميق("myapp", "open")
بيولد intent-filter في المانيفست، وعند_مشاركة(...) بيضيف هدف
مشاركة text/plain لو مش معلن في sahl.json.
"""
import json
import re
from xml.sax.saxutils import escape as _xml_escape

from .ast_utils import stmt_exprs, walk_exprs, walk_stmts
from .errors import SahlError
from .wave11_android import (WAVE11_BUILTIN_PERMISSIONS,
                             collect_wave11, wave11_components_xml)
from .wave12_android import (WAVE12_BUILTIN_PERMISSIONS,
                             collect_wave12, wave12_components_xml)
from .wave18_android import (WAVE18_BUILTIN_PERMISSIONS,
                             collect_wave18, wave18_components_xml)

WIDGET_KEYS = ("ويدجت", "ويدجتات", "widget", "widgets")
DEEP_KEYS = ("رابط_عميق", "روابط_عميقة", "deep_link", "deep_links", "deeplink")
SHARE_KEYS = ("هدف_مشاركة", "مشاركة_واردة", "share_target", "share")

_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.\-]*$")
_HOST_RE = re.compile(r"^[a-z0-9][a-z0-9.\-]*$")
_MIME_RE = re.compile(r"^[\w.+\-]+/[\w.*+\-]+$")
_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


def _first(raw, keys):
    for key in keys:
        if isinstance(raw, dict) and key in raw:
            return raw[key]
    return None


def _get(spec, *keys, default=None):
    for key in keys:
        if isinstance(spec, dict) and key in spec and spec[key] is not None:
            return spec[key]
    return default


def _as_list(value):
    if value is None or value is False:
        return []
    if value is True:
        return [{}]
    if isinstance(value, list):
        return value
    return [value]


# ---------------- تطبيع الإعدادات ----------------

def normalize_widgets(raw, app_name="تطبيق سهل"):
    out = []
    for i, spec in enumerate(_as_list(_first(raw or {}, WIDGET_KEYS))):
        if spec is True:
            spec = {}
        if not isinstance(spec, dict):
            raise SahlError(
                "sahl.json: «ويدجت» لازم يكون قاموس أو قائمة قواميس "
                "{عنوان، نص، عرض، ارتفاع، صفحة}")
        width = _get(spec, "عرض", "width", "أعمدة", "columns", default=2)
        height = _get(spec, "ارتفاع", "height", "صفوف", "rows", default=1)
        for label, value in (("عرض", width), ("ارتفاع", height)):
            if not isinstance(value, (int, float)) or isinstance(value, bool) \
                    or int(value) != value or not 1 <= int(value) <= 5:
                raise SahlError(
                    f"sahl.json: ويدجت «{label}» لازم رقم صحيح من 1 لـ 5 "
                    f"(خلايا شاشة رئيسية)، جاله {value!r}")
        update = _get(spec, "تحديث_دقائق", "update_minutes",
                      "تحديث", default=30)
        if not isinstance(update, (int, float)) or isinstance(update, bool) \
                or update < 0 or (0 < update < 30):
            raise SahlError(
                "sahl.json: ويدجت «تحديث_دقائق» يا 0 (من غير تحديث دوري) "
                "يا 30 أو أكتر — ده حد أندرويد نفسه لـ updatePeriodMillis، "
                f"جاله {update!r}")
        bg = _get(spec, "خلفية", "background", default="#EAF4EE")
        fg = _get(spec, "لون_نص", "text_color", "لون", default="#17352A")
        for label, color in (("خلفية", bg), ("لون_نص", fg)):
            if not isinstance(color, str) or not _HEX_RE.match(color):
                raise SahlError(
                    f"sahl.json: ويدجت «{label}» لازم لون #RRGGBB، "
                    f"جاله {color!r}")
        out.append({
            "index": i,
            "title": str(_get(spec, "عنوان", "title", "اسم", "name",
                              default=app_name)),
            "text": str(_get(spec, "نص", "text", default="اضغط للفتح")),
            "description": str(_get(spec, "وصف", "description", default="")),
            "width": int(width), "height": int(height),
            "update_minutes": int(update),
            "page": _get(spec, "صفحة", "page"),
            "link": _get(spec, "رابط", "link", "deep_link"),
            "background": bg, "text_color": fg,
        })
    return out


def _normalize_deep_one(spec):
    if isinstance(spec, str):
        m = re.match(r"^([a-z][a-z0-9+.\-]*)://([^/\s]+)(/\S*)?$", spec)
        if not m:
            raise SahlError(
                "sahl.json: «رابط_عميق» كنص لازم يكون مخطط://مضيف/مسار "
                f"زي myapp://open/item، جاله {spec!r}")
        spec = {"scheme": m.group(1), "host": m.group(2),
                "path": m.group(3) or ""}
    if not isinstance(spec, dict):
        raise SahlError(
            "sahl.json: «رابط_عميق» لازم قاموس {مخطط، مضيف، مسار} "
            "أو نص myapp://open/item أو قائمة منهم")
    scheme = str(_get(spec, "مخطط", "scheme", default="") or "").lower()
    host = str(_get(spec, "مضيف", "host", default="") or "").lower()
    path = str(_get(spec, "مسار", "path", "path_prefix", default="") or "")
    if not _SCHEME_RE.match(scheme):
        raise SahlError(
            "sahl.json: رابط عميق «مخطط» لازم يبدأ بحرف إنجليزي صغير "
            f"وحروف/أرقام/+.- بس، جاله {scheme!r}")
    if scheme in ("http", "https") and not host:
        raise SahlError(
            "sahl.json: رابط عميق http/https محتاج «مضيف» "
            "(App Link من غير مضيف بيخطف كل الروابط)")
    if host and not _HOST_RE.match(host):
        raise SahlError(
            f"sahl.json: رابط عميق «مضيف» مش سليم: {host!r}")
    if path and not path.startswith("/"):
        raise SahlError(
            f"sahl.json: رابط عميق «مسار» لازم يبدأ بـ /، جاله {path!r}")
    return {"scheme": scheme, "host": host, "path": path,
            "auto_verify": bool(_get(spec, "تحقق_تلقائي", "auto_verify",
                                     "autoVerify", default=False))}


def normalize_deep_links(raw):
    return [_normalize_deep_one(s)
            for s in _as_list(_first(raw or {}, DEEP_KEYS))]


def normalize_share_target(raw):
    spec = _first(raw or {}, SHARE_KEYS)
    if spec is None or spec is False:
        return None
    if spec is True:
        spec = {}
    if isinstance(spec, list):
        spec = {"types": spec}
    if not isinstance(spec, dict):
        raise SahlError(
            "sahl.json: «هدف_مشاركة» لازم true أو قاموس "
            "{أنواع: [\"text/plain\"], متعدد: true}")
    types = _get(spec, "أنواع", "types", "mime", "mime_types",
                 default=["text/plain"])
    if isinstance(types, str):
        types = [types]
    if not isinstance(types, list) or not types:
        raise SahlError("sahl.json: هدف مشاركة «أنواع» قائمة أنواع MIME")
    for mime in types:
        if not isinstance(mime, str) or not _MIME_RE.match(mime):
            raise SahlError(
                f"sahl.json: نوع مشاركة مش MIME سليم: {mime!r} "
                "(مثال text/plain أو image/*)")
    return {"types": list(types),
            "multiple": bool(_get(spec, "متعدد", "multiple", default=False))}


# ---------------- مسح الكود ----------------

# دوال أندرويد المتقدمة -> صلاحيات المانيفست اللي محتاجاها فعلاً
BUILTIN_PERMISSIONS = {
    "خدمة_خلفية": ["android.permission.FOREGROUND_SERVICE",
                   "android.permission.FOREGROUND_SERVICE_DATA_SYNC",
                   "android.permission.POST_NOTIFICATIONS"],
    "foreground_service": ["android.permission.FOREGROUND_SERVICE",
                           "android.permission.FOREGROUND_SERVICE_DATA_SYNC",
                           "android.permission.POST_NOTIFICATIONS"],
    "عمل_مجدول": ["android.permission.RECEIVE_BOOT_COMPLETED",
                  "android.permission.POST_NOTIFICATIONS"],
    "schedule_work": ["android.permission.RECEIVE_BOOT_COMPLETED",
                      "android.permission.POST_NOTIFICATIONS"],
    "عمل_دوري": ["android.permission.RECEIVE_BOOT_COMPLETED",
                 "android.permission.POST_NOTIFICATIONS"],
    "periodic_work": ["android.permission.RECEIVE_BOOT_COMPLETED",
                      "android.permission.POST_NOTIFICATIONS"],
    "اشعار_غني": ["android.permission.POST_NOTIFICATIONS"],
    "rich_notify": ["android.permission.POST_NOTIFICATIONS"],
    "بصمة_حيوية": ["android.permission.USE_BIOMETRIC"],
    "biometric": ["android.permission.USE_BIOMETRIC"],
    "بصمة_متاحة": ["android.permission.USE_BIOMETRIC"],
    "حالة_البصمة": ["android.permission.USE_BIOMETRIC"],
}

# موجة 1.1: صلاحيات VPN/عمل محفوظ/فوترة/نداء ثنائي من الاستخدام
BUILTIN_PERMISSIONS.update(WAVE11_BUILTIN_PERMISSIONS)
BUILTIN_PERMISSIONS.update(WAVE12_BUILTIN_PERMISSIONS)
BUILTIN_PERMISSIONS.update(WAVE18_BUILTIN_PERMISSIONS)


def _literal_str(node):
    return node[1] if node and node[0] == "str" else None


def scan_program(stmts):
    """يمسح AST: روابط عميقة حرفية، عند_مشاركة، ودوال محتاجة صلاحيات."""
    deep_links, used, wants_share = [], set(), False
    for stmt in walk_stmts(stmts or []):
        for expr in stmt_exprs(stmt):
            for node in walk_exprs(expr):
                if node[0] != "call" or node[1][0] != "var":
                    continue
                name, args = node[1][1], node[2]
                if name in BUILTIN_PERMISSIONS:
                    used.add(name)
                if name in ("عند_مشاركة", "on_share"):
                    wants_share = True
                if name == "بصمة" and (
                        not args or args[-1][0] == "lambda"):
                    # بصمة(عنوان، دالة) / بصمة() = بصمة حيوية،
                    # بصمة(نص) = هاش تشفير (دلالة قديمة محفوظة)
                    used.add("بصمة_حيوية")
                if name in ("رابط_عميق", "deep_link") and args:
                    first = _literal_str(args[0])
                    if first is None:
                        continue
                    if "://" in first:
                        deep_links.append(_normalize_deep_one(first))
                    else:
                        host = _literal_str(args[1]) if len(args) > 1 else ""
                        path = _literal_str(args[2]) if len(args) > 2 else ""
                        deep_links.append(_normalize_deep_one(
                            {"scheme": first, "host": host or "",
                             "path": path or ""}))
    return {"deep_links": deep_links, "used": used,
            "wants_share": wants_share}


def collect_components(raw_config, stmts, app_name="تطبيق سهل"):
    """يجمع إعداد sahl.json + مسح الكود في مكونات جاهزة للمانيفست."""
    widgets = normalize_widgets(raw_config, app_name)
    deep_links = normalize_deep_links(raw_config)
    share = normalize_share_target(raw_config)
    scan = scan_program(stmts)
    seen = {(d["scheme"], d["host"], d["path"]) for d in deep_links}
    for link in scan["deep_links"]:
        key = (link["scheme"], link["host"], link["path"])
        if key not in seen:
            seen.add(key)
            deep_links.append(link)
    if share is None and scan["wants_share"]:
        share = {"types": ["text/plain"], "multiple": False}
    permissions = []
    for name in sorted(scan["used"]):
        for perm in BUILTIN_PERMISSIONS.get(name, []):
            if perm not in permissions:
                permissions.append(perm)
    # موجة 1.1: مكونات مشروطة بالاستخدام/الإعداد (VPN/عمل محفوظ)
    wave11 = collect_wave11(raw_config, stmts)
    for perm in wave11["permissions"]:
        if perm not in permissions:
            permissions.append(perm)
    wave12 = collect_wave12(raw_config, stmts)
    for perm in wave12["permissions"]:
        if perm not in permissions:
            permissions.append(perm)
    wave18 = collect_wave18(raw_config, stmts)
    for perm in wave18["permissions"]:
        if perm not in permissions:
            permissions.append(perm)
    return {"widgets": widgets, "deep_links": deep_links, "share": share,
            "permissions": permissions, "used": sorted(scan["used"]),
            "wave11": wave11, "wave12": wave12, "wave18": wave18}


# ---------------- توليد المانيفست والموارد ----------------

def _esc(value):
    return _xml_escape(str(value), {'"': "&quot;"})


def runtime_components_xml():
    """خدمة أمامية + خدمة عمل مجدول (JobScheduler) — دايماً معلنة
    عشان خدمة_خلفية/عمل_مجدول يشتغلوا من غير إعداد إضافي."""
    return (
        '        <service android:name="com.sahl.runtime.SahlAndroid$ForegroundService"\n'
        '            android:exported="false"\n'
        '            android:foregroundServiceType="dataSync" />\n'
        '        <service android:name="com.sahl.runtime.SahlAndroid$JobSvc"\n'
        '            android:exported="true"\n'
        '            android:permission="android.permission.BIND_JOB_SERVICE" />\n'
        '        <receiver android:name="com.sahl.runtime.SahlAndroid$ActionReceiver"\n'
        '            android:exported="false" />')


def widget_receiver_xml(widget):
    suffix = "" if widget["index"] == 0 else str(widget["index"] + 1)
    return (
        f'        <receiver android:name=".SahlWidgetProvider{suffix}"\n'
        f'            android:label="{_esc(widget["title"])}"\n'
        '            android:exported="true">\n'
        '            <intent-filter>\n'
        '                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />\n'
        '            </intent-filter>\n'
        '            <meta-data android:name="android.appwidget.provider"\n'
        f'                android:resource="@xml/sahl_widget_info{suffix}" />\n'
        '        </receiver>')


def activity_filters_xml(components):
    """intent-filters جوه MainActivity: روابط عميقة + هدف مشاركة."""
    out = []
    for link in components.get("deep_links") or []:
        auto = ' android:autoVerify="true"' if link["auto_verify"] else ""
        data = f'android:scheme="{_esc(link["scheme"])}"'
        if link["host"]:
            data += f' android:host="{_esc(link["host"])}"'
        if link["path"]:
            data += f' android:pathPrefix="{_esc(link["path"])}"'
        out.append(
            f'            <intent-filter{auto}>\n'
            '                <action android:name="android.intent.action.VIEW" />\n'
            '                <category android:name="android.intent.category.DEFAULT" />\n'
            '                <category android:name="android.intent.category.BROWSABLE" />\n'
            f'                <data {data} />\n'
            '            </intent-filter>')
    share = components.get("share")
    if share:
        actions = ["android.intent.action.SEND"]
        if share["multiple"]:
            actions.append("android.intent.action.SEND_MULTIPLE")
        for action in actions:
            data = "\n".join(
                f'                <data android:mimeType="{_esc(mime)}" />'
                for mime in share["types"])
            out.append(
                '            <intent-filter>\n'
                f'                <action android:name="{action}" />\n'
                '                <category android:name="android.intent.category.DEFAULT" />\n'
                f'{data}\n'
                '            </intent-filter>')
    return "\n".join(out)


def app_children_xml(components, package=""):
    """مستقبلات الويدجت + مكونات wave11 المشروطة (VPN/عمل محفوظ)."""
    parts = [widget_receiver_xml(w)
             for w in components.get("widgets") or []]
    wave11_xml = wave11_components_xml(components.get("wave11"))
    if wave11_xml:
        parts.append(wave11_xml)
    wave12_xml = wave12_components_xml(components.get("wave12"), package)
    if wave12_xml:
        parts.append(wave12_xml)
    wave18_xml = wave18_components_xml(components.get("wave18"), package)
    if wave18_xml:
        parts.append(wave18_xml)
    return "\n".join(parts)


def widget_layout_xml(widget):
    return f"""<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/sahl_widget_root"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:gravity="center_vertical"
    android:padding="14dp"
    android:background="@drawable/sahl_widget_bg">
    <TextView
        android:id="@+id/sahl_widget_title"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:text="{_esc(widget['title'])}"
        android:textColor="{_esc(widget['text_color'])}"
        android:textSize="16sp"
        android:textStyle="bold"
        android:maxLines="1"
        android:ellipsize="end" />
    <TextView
        android:id="@+id/sahl_widget_text"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="4dp"
        android:text="{_esc(widget['text'])}"
        android:textColor="{_esc(widget['text_color'])}"
        android:textSize="13sp"
        android:maxLines="3"
        android:ellipsize="end" />
</LinearLayout>
"""


def widget_info_xml(widget):
    suffix = "" if widget["index"] == 0 else str(widget["index"] + 1)
    min_w = 70 * widget["width"] - 30
    min_h = 70 * widget["height"] - 30
    update_ms = widget["update_minutes"] * 60 * 1000
    return f"""<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:minWidth="{min_w}dp"
    android:minHeight="{min_h}dp"
    android:targetCellWidth="{widget['width']}"
    android:targetCellHeight="{widget['height']}"
    android:updatePeriodMillis="{update_ms}"
    android:initialLayout="@layout/sahl_widget{suffix}"
    android:previewImage="@drawable/ic_launcher"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen" />
"""


def widget_bg_xml(widget):
    return f"""<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android"
    android:shape="rectangle">
    <corners android:radius="18dp" />
    <solid android:color="{_esc(widget['background'])}" />
</shape>
"""


def widget_provider_java(package, widget):
    suffix = "" if widget["index"] == 0 else str(widget["index"] + 1)
    page = json.dumps(widget["page"], ensure_ascii=False) \
        if widget["page"] else "null"
    link = json.dumps(widget["link"], ensure_ascii=False) \
        if widget["link"] else "null"
    return f"""package {package};

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.widget.RemoteViews;

/** Generated by Sahl from sahl.json «ويدجت» — do not edit by hand.
 *  حدث_ويدجت(عنوان، نص) من التطبيق بيحدث النص المحفوظ هنا. */
public class SahlWidgetProvider{suffix} extends AppWidgetProvider {{
    private static final String TITLE = {json.dumps(widget['title'], ensure_ascii=False)};
    private static final String TEXT = {json.dumps(widget['text'], ensure_ascii=False)};
    private static final String PAGE = {page};
    private static final String LINK = {link};

    @Override
    public void onUpdate(Context context, AppWidgetManager manager,
                         int[] appWidgetIds) {{
        SharedPreferences prefs = context.getSharedPreferences(
                "sahl_widget", Context.MODE_PRIVATE);
        String title = prefs.getString("title", TITLE);
        String text = prefs.getString("text", TEXT);
        int layout = context.getResources().getIdentifier(
                "sahl_widget{suffix}", "layout", context.getPackageName());
        int titleId = context.getResources().getIdentifier(
                "sahl_widget_title", "id", context.getPackageName());
        int textId = context.getResources().getIdentifier(
                "sahl_widget_text", "id", context.getPackageName());
        int rootId = context.getResources().getIdentifier(
                "sahl_widget_root", "id", context.getPackageName());
        for (int id : appWidgetIds) {{
            RemoteViews views = new RemoteViews(
                    context.getPackageName(), layout);
            if (titleId != 0) views.setTextViewText(titleId, title);
            if (textId != 0) views.setTextViewText(textId, text);
            Intent open = new Intent(context, MainActivity.class);
            open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK
                    | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            if (PAGE != null) open.putExtra("sahl_widget_page", PAGE);
            if (LINK != null) {{
                open.setAction(Intent.ACTION_VIEW);
                open.setData(Uri.parse(LINK));
            }}
            PendingIntent pending = PendingIntent.getActivity(
                    context, id, open,
                    PendingIntent.FLAG_UPDATE_CURRENT
                            | PendingIntent.FLAG_IMMUTABLE);
            if (rootId != 0) views.setOnClickPendingIntent(rootId, pending);
            manager.updateAppWidget(id, views);
        }}
    }}
}}
"""


def generated_files(components, package):
    """(java_files, res_files): مسار نسبي -> محتوى، للويدجتات بس."""
    java_files, res_files = {}, {}
    pkg_path = package.replace(".", "/")
    for widget in components.get("widgets") or []:
        suffix = "" if widget["index"] == 0 else str(widget["index"] + 1)
        java_files[f"{pkg_path}/SahlWidgetProvider{suffix}.java"] = \
            widget_provider_java(package, widget)
        res_files[f"layout/sahl_widget{suffix}.xml"] = \
            widget_layout_xml(widget)
        res_files[f"xml/sahl_widget_info{suffix}.xml"] = \
            widget_info_xml(widget)
        res_files.setdefault("drawable/sahl_widget_bg.xml",
                             widget_bg_xml(widget))
    return java_files, res_files
