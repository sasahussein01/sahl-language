"""نظام تبعيات سهل: إعلان في sahl.json + قفل sahl.lock.json + كاش أوفلاين.

الأشكال المدعومة في sahl.json (كلها اختيارية، والمشروع من غير
«dependencies» شغال زي ما هو بالظبط — توافق خلفي كامل):

    "dependencies": [
      "com.google.android.material:material:1.12.0",      // Maven مثبّت
      {"name": "lottie", "version": "6.5.2"},             // اسم من الكتالوج
      {"group": "androidx.room", "artifact": "room-runtime",
       "version": "2.6.1", "scope": "implementation"},
      {"path": "libs/mylib.aar"},                         // محلي (ملف/مجلد)
      {"name": "shared", "path": "../shared-lib"},
      {"git": "https://github.com/example/lib.git",
       "ref": "v1.2.0"}                                   // git (إعلان بس)
    ],
    "repositories": ["https://dl.google.com/dl/android/maven2"]

القواعد: إصدار Maven لازم يكون مثبّت (ممنوع latest و+ ونطاقات)،
git من غير ref/rev تحذير (مش مثبّت)، http ممنوع، والتراخيص والأحجام
المعروفة في CATALOG بتطلع تحذيرات قبل ما تكبّر الـAPK على الفاضي.

الربط الحقيقي (1.0): `resolve_dependencies()` بيحل Maven من
google()/mavenCentral() (+ مستودعات sahl.json)، بيقرأ الـPOM وبيجيب
التبعيات المتعدية (compile/runtime، مع exclusions وdependencyManagement
وBOM import وparent POM)، وبينزل AAR/JAR للكاش وبيتحقق من sha256
ضد القفل. التنزيل مش بيحصل لوحده أبداً (حصة النت غالية): لازم
`fetch=True` صراحة (`sahlc deps --fetch` أو `build --fetch-deps`)،
والبناء العادي بيستخدم الكاش بس وبيفشل برسالة واضحة لو ناقص.
`project.build_apk` بيستخرج classes.jar وres وassets وjni من الـAAR
وبيدمج المانيفست وبيحط الكل في الـdex/APK.
حدود: POM بس (مش Gradle .module variants)، فمكتبات KMP/GeckoView
اللي variants بتاعتها في .module ممكن تحتاج إحداثيات الـvariant
الصريحة (مثال geckoview-arm64-v8a). مفيش shrinking/obfuscation.
"""
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from . import __version__
from .errors import SahlError
from .xml_safe import parse_xml_file

LOCKFILE = "sahl.lock.json"
LOCKFILE_VERSION = 1
SCOPES = ("implementation", "api", "compileOnly", "runtimeOnly",
          "testImplementation", "debugImplementation", "releaseImplementation")
# مستودعات افتراضية زي Gradle: google() ثم mavenCentral().
# مستودعات sahl.json بتتفحص قبلهم (تقدر تضيف maven.mozilla.org مثلاً).
GOOGLE_MAVEN = "https://dl.google.com/dl/android/maven2"
MAVEN_CENTRAL = "https://repo1.maven.org/maven2"
DEFAULT_REPOSITORIES = [GOOGLE_MAVEN, MAVEN_CENTRAL]
REPOSITORY_ALIASES = {
    "google()": GOOGLE_MAVEN, "google": GOOGLE_MAVEN,
    "mavenCentral()": MAVEN_CENTRAL, "mavenCentral": MAVEN_CENTRAL,
    "maven-central": MAVEN_CENTRAL,
}


class _HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    """موجة BD: إعادة توجيه https -> http كانت بتعدي بصمت في
    urllib، فمستودع/سجل مخترق يقدر ينزل الحزمة مكشوفة. أي
    تحويل لغير https مرفوض."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not str(newurl).lower().startswith("https://"):
            raise SahlError(
                f"إعادة توجيه لغير HTTPS مرفوضة: {newurl}")
        return super().redirect_request(
            req, fp, code, msg, headers, newurl)


def https_opener():
    return urllib.request.build_opener(_HttpsOnlyRedirect())


def valid_repository_url(repo):
    """رابط مستودع Maven آمن (موجة BD): https بمضيف حقيقي، من
    غير بيانات دخول في الرابط ولا query/fragment ولا مسافات/
    علامات تنصيص/تحكم — قبل كده أي نص بيبدأ بـhttps:// كان
    بيعدي ويتلزق في روابط التنزيل وGradle زي ما هو."""
    if not isinstance(repo, str) or not repo.startswith("https://"):
        return False
    if any(ord(c) <= 32 or c in "\"'\\<>" for c in repo):
        return False
    import urllib.parse
    try:
        parts = urllib.parse.urlsplit(repo)
        _port = parts.port  # بيرمي لو المنفذ مش رقم
    except ValueError:
        return False
    return bool(parts.hostname) and not parts.username \
        and not parts.password and not parts.query \
        and not parts.fragment
# scopes اللي تدخل APK فعلاً (مفيش build types منفصلة لسه: debug/release
# الاتنين بيدخلوا، وtestImplementation بره الـAPK خالص)
COMPILE_SCOPES = ("implementation", "api", "compileOnly",
                  "debugImplementation", "releaseImplementation")
RUNTIME_SCOPES = ("implementation", "api", "runtimeOnly",
                  "debugImplementation", "releaseImplementation")

# كتالوج مكتبات أندرويد الشائعة: ترخيص + حجم تقريبي (تقدير لحجم الـAAR
# وتبعياته المباشرة، مش قياس رسمي — بيختلف بالإصدار والـABI) + ملاحظات.
# approx_mb فوق 10 = تحذير حجم، فوق 50 = تحذير قوي.
CATALOG = {
    "material": {
        "coordinate": "com.google.android.material:material",
        "prefixes": ("com.google.android.material:",),
        "license": "Apache-2.0", "approx_mb": 2.5,
        "notes": "مكونات Material 3 الرسمية؛ سهل بيولد واجهته بنفسه، "
                 "ضيفها بس لو محتاج مكون مش موجود في اللغة.",
    },
    "lottie": {
        "coordinate": "com.airbnb.android:lottie",
        "prefixes": ("com.airbnb.android:lottie",),
        "license": "Apache-2.0", "approx_mb": 0.4,
        "notes": "حركات Lottie JSON (assets/lottie).",
    },
    "media3": {
        "coordinate": "androidx.media3:media3-exoplayer",
        "prefixes": ("androidx.media3:",),
        "license": "Apache-2.0", "approx_mb": 1.5,
        "notes": "مشغل_احترافي (Media3/ExoPlayer) محتاج وحدتين: "
                 "media3-exoplayer + media3-ui بنفس الإصدار "
                 "(المجرّب 1.11.2). كل وحدة media3-* لوحدها؛ متضيفش الكل.",
    },
    "exoplayer": {  # اسم قديم لنفس عيلة media3
        "coordinate": "androidx.media3:media3-exoplayer",
        "prefixes": ("androidx.media3:", "com.google.android.exoplayer:"),
        "license": "Apache-2.0", "approx_mb": 1.5,
        "notes": "ExoPlayer انتقل لـ media3؛ الإحداثيات القديمة "
                 "com.google.android.exoplayer متوقفة، استخدم media3.",
    },
    "camerax": {
        "coordinate": "androidx.camera:camera-camera2",
        "prefixes": ("androidx.camera:",),
        "license": "Apache-2.0", "approx_mb": 2.0,
        "notes": "كاميرا_احترافية (CameraX) محتاجة 6 وحدات بنفس "
                 "الإصدار (المجرّب 1.7.0): camera-core + camera-camera2 "
                 "+ camera-lifecycle + camera-view + "
                 "androidx.lifecycle:lifecycle-runtime:2.6.2 + "
                 "androidx.tracing:tracing-ktx:1.3.0 (محاذاة "
                 "tracing)، "
                 "وصلاحية كاميرا "
                 "وموافقة المستخدم.",
    },
    "room": {
        "coordinate": "androidx.room:room-runtime",
        "prefixes": ("androidx.room:",),
        "license": "Apache-2.0", "approx_mb": 0.6,
        "notes": "قاعدة_روم: room-runtime بس (المجرّب 2.8.5). مفيش "
                 "annotation processing في سهل، فمفيش DAO مولّد من "
                 "room-compiler — كيان مفتاح/قيمة مولّد وSQL صريح "
                 "فوق RoomDatabase الحقيقي.",
    },
    "workmanager": {
        "coordinate": "androidx.work:work-runtime",
        "prefixes": ("androidx.work:",),
        "license": "Apache-2.0", "approx_mb": 0.6,
        "notes": "عمل_وورك: work-runtime بس (المجرّب 2.12.0). "
                 "العمل إشعار مولّد؛ كود سهل مش بيشتغل في الخلفية. "
                 "أندرويد بيقيدها بموافقة/بطارية، والدوري ≥15 دقيقة.",
    },
    "credentials": {
        "coordinate": "androidx.credentials:credentials",
        "prefixes": ("androidx.credentials:",),
        "license": "Apache-2.0", "approx_mb": 0.3,
        "notes": "Credential Manager (passkeys/تسجيل دخول)؛ غالباً محتاج "
                 "credentials-play-services-auth وخدمات جوجل على الجهاز.",
    },
    "webkit": {
        "coordinate": "androidx.webkit:webkit",
        "prefixes": ("androidx.webkit:",),
        "license": "Apache-2.0", "approx_mb": 0.2,
        "notes": "AndroidX WebKit: بيفتح ProxyController لبروكسي "
                 "WebView (اعداد_بروكسي) وملفات تعريف WebView. "
                 "من غيره بروكسي WebView بيتحفظ بس ومش بيتطبق، "
                 "والدالة بترجع غلط بصراحة. البروكسي مش VPN.",
    },
    "geckoview": {
        "coordinate": "org.mozilla.geckoview:geckoview",
        "prefixes": ("org.mozilla.geckoview:",),
        "license": "MPL-2.0", "approx_mb": 94.0,
        "notes": "محرك فايرفوكس كامل جوه التطبيق وترخيص MPL-2.0. "
                 "اتقاس HEAD على maven.mozilla.org: الكامل 251MB و"
                 "geckoview-arm64-v8a لوحده 94MB. محتاج مستودع "
                 "https://maven.mozilla.org/maven2 وإحداثيات variant "
                 "صريحة وabiFilters. متضيفوش إلا لو WebView مش مكفي.",
    },
}
# أسماء بديلة شائعة (وغلطة إملائية واردة) -> مفتاح الكتالوج
ALIASES = {
    "material3": "material", "material-components": "material",
    "exoplayer3": "media3", "media-3": "media3",
    "camera-x": "camerax", "camera": "camerax",
    "work-manager": "workmanager", "work": "workmanager",
    "credential-manager": "credentials", "credentialmanager": "credentials",
    "geckkoview": "geckoview", "gecko": "geckoview",
    "androidx-webkit": "webkit", "web-kit": "webkit",
}

# إعدادات مكتبات جاهزة (presets): مجموعة الإحداثيات المثبّتة
# المجرّبة كاملة لكل جسر، بدل ما المبرمج ينسخ 6 سطور CameraX
# بإيده ويغلط في وحدة. الإصدارات هي نفس براهين البناء الموثقة:
# Lottie 6.5.2 (examples/lottie-proof)، وCameraX/Media3/Room هي
# نفس ثوابت androidx_bridges (examples/androidx-proof) — اختبار
# wave13 بيقارنهم عشان مايحصلش انحراف. التطبيق بيعدل sahl.json
# بس؛ التنزيل لسه صريح بـdeps --fetch (حصة النت قرار المستخدم).
PRESETS = {
    "lottie": {
        "title": "Lottie — حركات JSON رسمية",
        "dependencies": ["com.airbnb.android:lottie:6.5.2"],
        "repositories": ["google()", "mavenCentral()"],
        "approx_mb": 0.4,
        "usage": 'متحرك "success"   # بيحمل assets/lottie/success.json',
        "notes": "من غير التبعية «متحرك» بيشتغل بالمشغل المبسط "
                 "المدمج. الحجم التقريبي للمكتبة نفسها؛ تبعياتها "
                 "المتعدية (AppCompat/Kotlin) بتكبر الـAPK أكتر — "
                 "قيس بعد البناء.",
    },
    "media3": {
        "title": "Media3 — مشغل فيديو/صوت احترافي (ExoPlayer)",
        "dependencies": [
            "androidx.media3:media3-exoplayer:1.11.2",
            "androidx.media3:media3-ui:1.11.2",
        ],
        "repositories": ["google()", "mavenCentral()"],
        "approx_mb": 1.5,
        "usage": 'متغير م = مشغل_احترافي("https://example.com/video.mp4")\n'
                 "شغل_مشغل(م)   # واوقف_مشغل/قدم_مشغل/موضع_مشغل/اقفل_مشغل",
        "notes": "وحدتين بس (exoplayer + ui) — متضيفش كل media3-*. "
                 "البديل الخفيف من غير زيادة: «فيديو».",
    },
    "camerax": {
        "title": "CameraX — كاميرا احترافية (معاينة + التقاط)",
        "dependencies": [
            "androidx.camera:camera-core:1.7.0",
            "androidx.camera:camera-camera2:1.7.0",
            "androidx.camera:camera-lifecycle:1.7.0",
            "androidx.camera:camera-view:1.7.0",
            "androidx.lifecycle:lifecycle-runtime:2.6.2",
            "androidx.tracing:tracing-ktx:1.3.0",
        ],
        "repositories": ["google()", "mavenCentral()"],
        "approx_mb": 2.0,
        "usage": 'متغير ك = كاميرا_احترافية("خلفية")\n'
                 "التقط_صورة(ك، دالة(مسار) { اطبع مسار })",
        "notes": "الست وحدات لازم مع بعض (lifecycle + محاذاة "
                 "tracing-ktx 1.3.0 لمنع تكرار كلاسات TraceKt). "
                 "صلاحية الكاميرا بتتعلن تلقائياً وموافقة المستخدم "
                 "لازمة وقت التشغيل. البديل الخفيف: «افتح_كاميرا».",
    },
    "room": {
        "title": "Room — قاعدة بيانات AndroidX",
        "dependencies": ["androidx.room:room-runtime:2.8.5"],
        "repositories": ["google()", "mavenCentral()"],
        "approx_mb": 0.6,
        "usage": 'متغير ق = قاعدة_روم("تطبيقي")\n'
                 'روم_احفظ(ق، "اسم", "مصطفى")\n'
                 'اطبع روم_اقرا(ق، "اسم")',
        "notes": "room-runtime بس: مفيش annotation processing في "
                 "سهل، فمفيش DAO مولّد من room-compiler — كيان "
                 "مفتاح/قيمة مولّد وSQL صريح فوق RoomDatabase "
                 "الحقيقي. البديل الخفيف: «احفظ_في_قاعدة» (SQLite).",
    },
    "workmanager": {
        "title": "WorkManager — عمل خلفي مضمون",
        "dependencies": ["androidx.work:work-runtime:2.12.0"],
        "repositories": ["google()", "mavenCentral()"],
        "approx_mb": 0.6,
        "usage": 'عمل_وورك("تذكير", 60, "عنوان", "نص")\n'
                 'عمل_وورك_دوري("مزامنة", 15, "عنوان", "نص")',
        "notes": "work-runtime بس (المجرّب 2.12.0 في "
                 "examples/androidx-proof). التنفيذ إشعار مولّد؛ "
                 "كود سهل مش بيشتغل في الخلفية. الدوري 15 دقيقة "
                 "على الأقل وأندرويد بيقيده بالبطارية. البديل "
                 "الخفيف: عمل_مجدول (JobScheduler مدمج).",
    },
    "gecko": {
        "title": "GeckoView — محرك فايرفوكس كامل (ضخم)",
        "dependencies": [
            "org.mozilla.geckoview:geckoview-arm64-v8a:"
            "162.0.20261218144139"],
        "repositories": ["https://maven.mozilla.org/maven2",
                         "google()", "mavenCentral()"],
        "approx_mb": 94.0,
        "config": {"abiFilters": ["arm64-v8a"],
                   "permissions": ["انترنت"]},
        "usage": 'متغير م = متصفح_جيكو("https://example.com")',
        "notes": "تحذير حجم: حوالي 94MB لarm64 لوحده (اتقاس HEAD "
                 "على maven.mozilla.org) وترخيص MPL-2.0. الإعداد "
                 "بيضيف abiFilters arm64-v8a وصلاحية انترنت "
                 "تلقائياً. برهان بناء examples/gecko-proof، مش "
                 "جهاز. البديل الخفيف: متصفح (WebView مدمج).",
    },
}

_COORD_RE = re.compile(r"^([A-Za-z0-9_.\-]+):([A-Za-z0-9_.\-]+):([^\s:]+)$")
_GROUP_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-+]*$")
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


def valid_coordinate(group, artifact, version, classifier=None):
    """إحداثيات Maven آمنة كمسار كاش ورابط (موجة D).

    قبل كده «..:..:1.0» كانت بتعدي، وإحداثيات متعدية جاية من
    POM طرف تالت (group/artifact/version/classifier فيها ../)
    كانت بتكتب التنزيل بره مجلد الكاش. كل جزء لازم يكون مقطع
    مسار واحد سليم: group مقاطع مفصولة بنقط، والباقي من غير
    فواصل مسارات ولا مقاطع «.»/«..»."""
    if not group or not artifact or not version:
        return False
    if not all(_SEGMENT_RE.match(seg) for seg in str(group).split(".")):
        return False
    for part in (artifact, version, classifier):
        if part is None:
            continue
        part = str(part)
        if not part or part in (".", "..") or \
                not re.match(r"^[A-Za-z0-9_][A-Za-z0-9_.\-+]*$", part):
            return False
    return True
_DYNAMIC_HINTS = ("latest", "+", "[", "]", "(", ")", "*")
_REV_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_COPYLEFT = ("GPL", "AGPL", "LGPL", "MPL", "EPL", "EUPL")
_PERMISSIVE = ("APACHE", "MIT", "BSD", "ISC", "ZLIB", "UNLICENSE", "CC0")


@dataclass
class Dependency:
    name: str
    kind: str                      # maven | local | git
    version: str = None
    group: str = None
    artifact: str = None
    path: str = None               # local: كما كتبها المستخدم
    url: str = None                # git
    ref: str = None                # git: tag/branch
    rev: str = None                # git: commit كامل (مثبّت)
    scope: str = "implementation"
    license: str = None            # المعلن في sahl.json أو من الكتالوج
    catalog: str = None            # مفتاح CATALOG لو معروف
    approx_mb: float = None
    sha256: str = None             # المعلن اختيارياً في sahl.json
    raw: object = None

    @property
    def coordinate(self):
        if self.kind == "maven":
            return f"{self.group}:{self.artifact}:{self.version}"
        return None

    @property
    def pinned(self):
        if self.kind == "maven":
            return bool(self.version) and not _is_dynamic(self.version)
        if self.kind == "git":
            return bool(self.rev and _REV_RE.match(self.rev))
        return True  # محلي: التثبيت بالـsha256 في القفل

    def identity(self):
        """مفتاح ثابت للمقارنة بين sahl.json والقفل."""
        if self.kind == "maven":
            return f"maven:{self.group}:{self.artifact}"
        if self.kind == "local":
            return f"local:{self.path}"
        return f"git:{self.url}"


@dataclass
class DepsReport:
    dependencies: list = field(default_factory=list)
    repositories: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    @property
    def approx_mb(self):
        return round(sum(d.approx_mb or 0 for d in self.dependencies), 1)


def catalog_lookup(name_or_coordinate):
    """اسم (material/lottie/...) أو إحداثيات Maven -> (مفتاح, مدخل) أو None."""
    if not name_or_coordinate:
        return None
    key = str(name_or_coordinate).strip().lower()
    key = ALIASES.get(key, key)
    if key in CATALOG:
        return key, CATALOG[key]
    coord = str(name_or_coordinate).strip()
    for cat_key, entry in CATALOG.items():
        if any(coord.startswith(p) for p in entry["prefixes"]):
            return cat_key, entry
    return None


def preset_lookup(name):
    """اسم إعداد جاهز (lottie/media3/camerax/room/workmanager/gecko + أسماء بديلة)
    -> (مفتاح, إعداد) أو None."""
    if not name:
        return None
    key = str(name).strip().lower()
    if key in PRESETS:
        return key, PRESETS[key]
    key = ALIASES.get(key, key)
    if key in PRESETS:
        return key, PRESETS[key]
    return None


def _declared_ga(item):
    """(group:artifact, version) لعنصر dependencies معلن بأي شكل،
    أو (None, None) لو مش Maven معروف (محلي/git يفضل زي ما هو)."""
    if isinstance(item, str):
        m = _COORD_RE.match(item.strip())
        return (f"{m.group(1)}:{m.group(2)}", m.group(3)) if m else (None, None)
    if isinstance(item, dict):
        if item.get("group") and item.get("artifact"):
            return (f"{item['group']}:{item['artifact']}",
                    item.get("version"))
        if item.get("name") and ":" not in str(item["name"]):
            found = catalog_lookup(item["name"])
            if found:
                return found[1]["coordinate"], item.get("version")
    return None, None


def apply_preset(config, name):
    """يضيف إعداد مكتبة جاهز لقاموس sahl.json (من غير لمس ملفات).

    بيرجع (config جديد، [إحداثيات اتضافت]، [إحداثيات موجودة أصلاً]).
    الموجود بنفس الإصدار بيعدي، وبإصدار مختلف بيقف بـSahlError
    عربي — مفيش تغيير صامت لإصدار اختاره المبرمج. الشكل القاموسي
    المختصر لـdependencies بيتحول لقائمة (نفس الدلالات).
    """
    found = preset_lookup(name)
    if not found:
        raise SahlError(
            f"مفيش إعداد جاهز اسمه «{name}» — المتاح: "
            + "، ".join(sorted(PRESETS))
            + " (شوفهم بـpython3 sahlc.py deps --presets)")
    key, preset = found
    config = dict(config or {})
    raw = config.get("dependencies", [])
    if isinstance(raw, dict):
        raw = [f"{k}:{v}" if ":" in k else {"name": k, "version": v}
               for k, v in raw.items()]
    elif not isinstance(raw, list):
        raise SahlError("«dependencies» في sahl.json لازم تكون قائمة.")
    deps = list(raw)
    existing = {}
    for item in deps:
        ga, ver = _declared_ga(item)
        if ga:
            existing[ga] = ver
    added, already = [], []
    for coord in preset["dependencies"]:
        ga, ver = coord.rsplit(":", 1)[0], coord.rsplit(":", 1)[1]
        if ga in existing:
            if str(existing[ga]) != ver:
                raise SahlError(
                    f"تعارض: «{ga}» معلنة أصلاً بإصدار "
                    f"{existing[ga]} وإعداد {key} المجرّب بيستخدم "
                    f"{ver} — عدّل الإصدار بإيدك في sahl.json لو "
                    "قاصد، أو شيلها وطبق الإعداد من جديد.")
            already.append(coord)
        else:
            deps.append(coord)
            existing[ga] = ver
            added.append(coord)
    config["dependencies"] = deps
    repos = config.get("repositories", [])
    if not isinstance(repos, list):
        raise SahlError("«repositories» في sahl.json لازم تكون قائمة.")
    repos = list(repos)
    for repo in preset["repositories"]:
        url = REPOSITORY_ALIASES.get(repo, repo)
        if repo not in repos and url not in repos:
            repos.append(repo)
    config["repositories"] = repos
    # إعدادات إضافية من الـpreset (abiFilters/صلاحيات): دمج اتحادي،
    # وتعارض abiFilters صريح بيقف بدل تغيير صامت.
    for cfg_key, cfg_val in (preset.get("config") or {}).items():
        existing_val = config.get(cfg_key)
        if existing_val is None:
            config[cfg_key] = list(cfg_val)
        elif isinstance(existing_val, list):
            if cfg_key == "abiFilters" and existing_val != list(cfg_val):
                raise SahlError(
                    f"تعارض: abiFilters معلنة أصلاً {existing_val} "
                    f"وإعداد {key} محتاج {list(cfg_val)} — عدّلها "
                    "بإيدك في sahl.json لو قاصد.")
            for item in cfg_val:
                if item not in existing_val:
                    existing_val.append(item)
        else:
            raise SahlError(
                f"«{cfg_key}» في sahl.json لازم تكون قائمة عشان "
                f"إعداد {key} يدمج فيها.")
    report = parse_dependencies(config)
    if report.errors:
        raise SahlError("بعد تطبيق الإعداد فيه مشاكل: "
                        + "؛ ".join(report.errors))
    return config, added, already


def apply_preset_to_project(project_dir, name):
    """يطبق إعداد جاهز على sahl.json المشروع ويكتبه (من غير تنزيل).

    بيرجع قاموس: preset/added/already/approx_mb/usage/notes.
    التنزيل خطوة صريحة لوحدها: deps <project> --fetch.
    """
    path = os.path.join(project_dir, "sahl.json")
    if not os.path.isfile(path):
        raise SahlError(f"مفيش sahl.json في {project_dir}")
    try:
        with open(path, encoding="utf-8") as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        raise SahlError(f"sahl.json مش JSON سليم: {e}")
    key, preset = preset_lookup(name) or (None, None)
    config, added, already = apply_preset(config, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return {"preset": key, "added": added, "already": already,
            "approx_mb": preset["approx_mb"], "usage": preset["usage"],
            "notes": preset["notes"], "title": preset["title"]}


def _is_dynamic(version):
    v = str(version).lower()
    return any(h in v for h in _DYNAMIC_HINTS)


def classify_license(license_name):
    """-> 'permissive' | 'copyleft' | 'unknown'."""
    if not license_name:
        return "unknown"
    up = str(license_name).upper()
    if any(c in up for c in _COPYLEFT):
        return "copyleft"
    if any(p in up for p in _PERMISSIVE):
        return "permissive"
    return "unknown"


def _check_license_and_size(dep, report):
    entry = CATALOG.get(dep.catalog) if dep.catalog else None
    declared = dep.license
    if entry and declared and declared.upper() != entry["license"].upper():
        report.warnings.append(
            f"«{dep.name}»: الترخيص المعلن «{declared}» مختلف عن المعروف "
            f"في الكتالوج «{entry['license']}» — اتأكد من المصدر.")
    if entry and not declared:
        dep.license = entry["license"]
    kind = classify_license(dep.license)
    if kind == "copyleft":
        report.warnings.append(
            f"«{dep.name}»: ترخيص {dep.license} (copyleft) — راجع "
            "التزاماته قبل النشر التجاري/المغلق.")
    elif kind == "unknown" and dep.kind != "local":
        report.warnings.append(
            f"«{dep.name}»: الترخيص مش معروف — ضيف \"license\" في "
            "sahl.json بعد ما تتأكد منه من المصدر.")
    if entry:
        dep.approx_mb = entry["approx_mb"]
        if entry["approx_mb"] >= 50:
            report.warnings.append(
                f"«{dep.name}»: حجم ضخم تقريباً {entry['approx_mb']:.0f}MB "
                f"— {entry['notes']}")
        elif entry["approx_mb"] >= 10:
            report.warnings.append(
                f"«{dep.name}»: حجم كبير تقريباً {entry['approx_mb']:.0f}MB "
                "هيزود الـAPK والتنزيل على المستخدم.")
    elif dep.kind == "maven":
        report.warnings.append(
            f"«{dep.name}»: مش في كتالوج سهل المعروف — الحجم والترخيص "
            "مش متتحقق منهم هنا، راجعهم بنفسك.")


def _parse_maven(text, report, raw, scope="implementation", license_=None,
                 sha256=None, name=None):
    m = _COORD_RE.match(str(text).strip())
    if not m:
        report.errors.append(
            f"إحداثيات Maven غلط «{text}» — الصيغة: group:artifact:version "
            "مثال com.google.android.material:material:1.12.0")
        return None
    group, artifact, version = m.groups()
    if not valid_coordinate(group, artifact, version):
        report.errors.append(
            f"إحداثيات Maven مش آمنة «{text}» — كل جزء لازم يكون "
            "اسم سليم من غير مقاطع مسار (.. أو /)")
        return None
    dep = Dependency(name=name or artifact, kind="maven", group=group,
                     artifact=artifact, version=version, scope=scope,
                     license=license_, sha256=sha256, raw=raw)
    found = catalog_lookup(f"{group}:{artifact}")
    if found:
        dep.catalog = found[0]
    if _is_dynamic(version):
        report.errors.append(
            f"«{dep.name}»: الإصدار «{version}» مش مثبّت — سهل بيطلب "
            "إصدار محدد بالظبط (ممنوع latest و+ والنطاقات) عشان البناء "
            "يبقى قابل للتكرار.")
    elif not _VERSION_RE.match(version):
        report.errors.append(f"«{dep.name}»: إصدار غريب «{version}»")
    elif "snapshot" in version.lower():
        report.warnings.append(
            f"«{dep.name}»: إصدار SNAPSHOT «{version}» بيتغير تحت نفس "
            "الاسم — مش مناسب لإصدار نهائي.")
    if group == "com.google.android.exoplayer":
        report.warnings.append(
            f"«{dep.name}»: إحداثيات ExoPlayer القديمة متوقفة — "
            "استخدم androidx.media3:media3-exoplayer.")
    _check_license_and_size(dep, report)
    return dep


def _parse_one(item, report, project_dir):
    if isinstance(item, str):
        return _parse_maven(item, report, item)
    if not isinstance(item, dict):
        report.errors.append(
            f"تبعية غلط {item!r} — لازم نص إحداثيات أو قاموس "
            "{name/maven/path/git, ...}.")
        return None
    scope = item.get("scope", "implementation")
    if scope not in SCOPES:
        report.errors.append(
            f"scope غلط «{scope}» — المتاح: {', '.join(SCOPES)}")
        scope = "implementation"
    license_ = item.get("license")
    if license_ is not None and not isinstance(license_, str):
        # موجة BD: ترخيص برقم كان بيوقع AttributeError عند مقارنة
        # الكتالوج بدل خطأ عربي في التقرير
        report.errors.append("«license» لازم يكون نص (مثال: Apache-2.0).")
        license_ = None
    if item.get("name") is not None \
            and not isinstance(item.get("name"), str):
        report.errors.append("«name» في التبعية لازم يكون نص.")
        return None
    sha256 = item.get("sha256")
    if sha256 is not None and not re.match(r"^[0-9a-fA-F]{64}$", str(sha256)):
        report.errors.append("sha256 المعلن لازم يكون 64 حرف hex.")
        sha256 = None

    if item.get("maven") or item.get("coordinate"):
        return _parse_maven(item.get("maven") or item.get("coordinate"),
                            report, item, scope, license_, sha256,
                            item.get("name"))
    if item.get("group") or item.get("artifact"):
        if not (item.get("group") and item.get("artifact")
                and item.get("version")):
            report.errors.append(
                "تبعية Maven بالقاموس محتاجة group وartifact وversion كلهم.")
            return None
        return _parse_maven(
            f"{item['group']}:{item['artifact']}:{item['version']}",
            report, item, scope, license_, sha256, item.get("name"))
    if item.get("path") or item.get("local"):
        path = str(item.get("path") or item.get("local"))
        dep = Dependency(name=item.get("name") or os.path.basename(
            path.rstrip("/")) or path, kind="local", path=path, scope=scope,
            license=license_, sha256=sha256, raw=item,
            version=item.get("version"))
        if os.path.isabs(path):
            report.warnings.append(
                f"«{dep.name}»: مسار مطلق «{path}» مش هيشتغل على جهاز "
                "تاني — خليه نسبي لجذر المشروع.")
        if project_dir:
            full = os.path.normpath(os.path.join(project_dir, path))
            if not os.path.exists(full):
                report.errors.append(
                    f"«{dep.name}»: الملف/المجلد المحلي مش موجود: {path}")
            elif os.path.isfile(full) and not path.lower().endswith(
                    (".aar", ".jar", ".sahl")):
                report.warnings.append(
                    f"«{dep.name}»: «{path}» مش .aar/.jar/.sahl — "
                    "اتأكد إن ده المقصود.")
        _check_license_and_size(dep, report)
        return dep
    if item.get("git") or (item.get("url") and item.get("kind") == "git"):
        url = str(item.get("git") or item.get("url"))
        dep = Dependency(name=item.get("name") or
                         os.path.basename(url.rstrip("/")).removesuffix(".git"),
                         kind="git", url=url, ref=item.get("ref")
                         or item.get("tag") or item.get("branch"),
                         rev=item.get("rev") or item.get("commit"),
                         scope=scope, license=license_, sha256=sha256,
                         raw=item, version=item.get("version"))
        if url.startswith("http://"):
            report.errors.append(
                f"«{dep.name}»: رابط git بـ http مش آمن — استخدم https.")
        elif not (url.startswith("https://") or url.startswith("git@")):
            report.errors.append(
                f"«{dep.name}»: رابط git غريب «{url}» — https أو git@ بس.")
        if dep.rev and not _REV_RE.match(str(dep.rev)):
            report.warnings.append(
                f"«{dep.name}»: rev «{dep.rev}» مش commit كامل (40 hex) "
                "— التثبيت الكامل محتاج الـcommit الكامل.")
        elif not dep.rev and not dep.ref:
            report.warnings.append(
                f"«{dep.name}»: git من غير ref/rev — هيجيب أحدث حاجة كل "
                "مرة، مش مثبّت. ضيف \"ref\": \"v1.0.0\" أو rev كامل.")
        elif dep.ref and not re.match(r"^v?\d", str(dep.ref)):
            report.warnings.append(
                f"«{dep.name}»: ref «{dep.ref}» شكله فرع (بيتحرك) مش "
                "وسم إصدار — فضّل وسم أو rev مثبّت.")
        _check_license_and_size(dep, report)
        return dep
    if item.get("name"):
        found = catalog_lookup(item["name"])
        if not found:
            report.errors.append(
                f"اسم تبعية مش معروف «{item['name']}» — المعروف: "
                f"{', '.join(sorted(CATALOG))}، أو اكتب إحداثيات Maven كاملة.")
            return None
        if not item.get("version"):
            report.errors.append(
                f"«{item['name']}»: لازم \"version\" مثبّت جنب الاسم.")
            return None
        coord = f"{found[1]['coordinate']}:{item['version']}"
        return _parse_maven(coord, report, item, scope, license_, sha256,
                            item["name"])
    report.errors.append(
        f"تبعية مش مفهومة {item!r} — لازم واحد من: نص إحداثيات، "
        "name+version، maven، group/artifact/version، path، git.")
    return None


def parse_dependencies(config, project_dir=None):
    """يقرأ dependencies/repositories من قاموس sahl.json (أو قائمة مباشرة).

    بيرجع DepsReport فيه errors/warnings — مبيفترضش شبكة ومبينزلش حاجة.
    config فاضي/من غير dependencies = تقرير فاضي سليم (توافق خلفي).
    """
    report = DepsReport()
    if config is None:
        return report
    if isinstance(config, (list, tuple)):
        raw_deps, raw_repos = list(config), []
    elif isinstance(config, dict):
        raw_deps = config.get("dependencies", [])
        raw_repos = config.get("repositories", [])
    else:
        report.errors.append("sahl.json لازم يكون قاموس JSON.")
        return report
    # شكل قاموسي مختصر: {"material": "1.12.0", "g:a": "1.0"}
    if isinstance(raw_deps, dict):
        items = []
        for key, ver in raw_deps.items():
            if ":" in key:
                items.append(f"{key}:{ver}")
            else:
                items.append({"name": key, "version": ver})
        raw_deps = items
    if not isinstance(raw_deps, list):
        report.errors.append("«dependencies» لازم تكون قائمة (أو قاموس مختصر).")
        raw_deps = []
    if not isinstance(raw_repos, list) or not all(
            isinstance(r, str) for r in raw_repos):
        report.errors.append("«repositories» لازم تكون قائمة روابط نصية.")
        raw_repos = []
    for repo in raw_repos:
        repo = REPOSITORY_ALIASES.get(repo.strip(), repo.strip())
        if repo.startswith("http://"):
            report.errors.append(
                f"مستودع بـ http مش آمن: {repo} — https بس.")
        elif not valid_repository_url(repo):
            report.errors.append(
                f"رابط مستودع غريب أو مش آمن: {repo} — لازم "
                f"https://مضيف/مسار من غير بيانات دخول أو "
                f"query/fragment")
        else:
            report.repositories.append(repo)

    seen = {}
    for item in raw_deps:
        dep = _parse_one(item, report, project_dir)
        if dep is None:
            continue
        prev = seen.get(dep.identity())
        if prev is not None:
            if prev.version != dep.version or prev.rev != dep.rev:
                report.errors.append(
                    f"تعارض إصدارات لـ«{dep.name}»: {prev.version or prev.rev} "
                    f"و{dep.version or dep.rev} — اختار واحد.")
            else:
                report.warnings.append(f"«{dep.name}» مكررة — هتتحسب مرة واحدة.")
            continue
        seen[dep.identity()] = dep
        report.dependencies.append(dep)
    return report


def load_project_deps(project_dir):
    """يقرأ sahl.json من مجلد المشروع ويرجع DepsReport (من غير ما يلمس
    project.load_config — التبعيات طبقة مستقلة فوقه)."""
    path = os.path.join(project_dir, "sahl.json")
    if not os.path.isfile(path):
        raise SahlError(f"مفيش sahl.json في {project_dir}")
    try:
        config = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SahlError(f"sahl.json مش JSON سليم: {e}")
    return parse_dependencies(config, project_dir=project_dir)


# ---------------- بصمات وقفل ----------------

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_path(path):
    """بصمة ملف، أو مجلد (مسارات نسبية مرتبة + محتوى، من غير .git/build)."""
    if os.path.isfile(path):
        return sha256_file(path)
    h = hashlib.sha256()
    for dirpath, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs
                         if d not in (".git", "__pycache__", "build"))
        for fn in sorted(files):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, path).replace(os.sep, "/")
            h.update(rel.encode("utf-8") + b"\0")
            h.update(bytes.fromhex(sha256_file(full)))
    return h.hexdigest()


def _path_size(path):
    if os.path.isfile(path):
        return os.path.getsize(path)
    total = 0
    for dirpath, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "build")]
        total += sum(os.path.getsize(os.path.join(dirpath, fn)) for fn in files)
    return total


def build_lock(report, project_dir, resolved=None):
    """يبني قاموس القفل من تقرير تبعيات. حتمي: مرتب ومن غير طابع زمني،
    عشان نفس المدخلات تطلع نفس الملف بايت ببايت.
    لو resolved (نتيجة resolve_dependencies) موجودة، بصمات sha256
    والأحجام والمستودع للملفات المنزلة فعلاً بتتسجل في القفل،
    ومعاها قائمة "resolved" بالتبعيات المتعدية كلها."""
    entries = []
    for dep in sorted(report.dependencies, key=lambda d: d.identity()):
        entry = {"name": dep.name, "kind": dep.kind, "scope": dep.scope,
                 "license": dep.license, "pinned": dep.pinned}
        if dep.kind == "maven":
            entry.update({"coordinate": dep.coordinate, "group": dep.group,
                          "artifact": dep.artifact, "version": dep.version,
                          "catalog": dep.catalog,
                          "approx_mb": dep.approx_mb})
            art = _resolved_by_coordinate(resolved).get(dep.coordinate)
            if art is None:
                # من غير resolved: لو الملف في الكاش أصلاً سجل بصمته
                for c in cache_status(report, project_dir):
                    if c["coordinate"] == dep.coordinate and c["cached"]:
                        entry["sha256"] = c["sha256"]
                        entry["size_bytes"] = c["size_bytes"]
                        break
            else:
                entry.update({"packaging": art.packaging,
                              "repository": art.repository, "url": art.url,
                              "sha256": art.sha256,
                              "size_bytes": art.size_bytes})
            if dep.sha256:
                entry["declared_sha256"] = dep.sha256.lower()
                if entry.get("sha256") and \
                        dep.sha256.lower() != entry["sha256"]:
                    entry["declared_sha256_mismatch"] = dep.sha256.lower()
        elif dep.kind == "local":
            full = os.path.normpath(os.path.join(project_dir, dep.path))
            entry.update({"path": dep.path, "version": dep.version})
            if os.path.exists(full):
                entry["sha256"] = sha256_path(full)
                entry["size_bytes"] = _path_size(full)
            if dep.sha256 and entry.get("sha256") \
                    and dep.sha256.lower() != entry["sha256"]:
                entry["declared_sha256_mismatch"] = dep.sha256.lower()
        else:  # git: إعلان مثبّت بالـrev/ref، من غير أي تنزيل
            entry.update({"url": dep.url, "ref": dep.ref, "rev": dep.rev,
                          "version": dep.version})
        entries.append(entry)
    lock = {"lockfile_version": LOCKFILE_VERSION,
            "generated_by": f"sahl {__version__}",
            "repositories": list(report.repositories),
            "approx_total_mb": report.approx_mb,
            "dependencies": entries}
    arts = _resolved_artifacts(resolved)
    if arts:
        lock["resolved"] = [a.to_lock_entry() for a in
                            sorted(arts, key=lambda a: a.coordinate)]
        lock["resolved_total_bytes"] = sum(a.size_bytes or 0 for a in arts)
    return lock


def write_lock(project_dir, report=None, resolved=None):
    """يكتب sahl.lock.json ويرجع (مسار, قاموس القفل). بيرفض لو فيه أخطاء."""
    if report is None:
        report = load_project_deps(project_dir)
    if report.errors:
        raise SahlError("مش هقفل تبعيات فيها أخطاء:\n- "
                        + "\n- ".join(report.errors))
    lock = build_lock(report, project_dir, resolved=resolved)
    out = os.path.join(project_dir, LOCKFILE)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(lock, f, ensure_ascii=False, indent=2, sort_keys=False)
        f.write("\n")
    return out, lock


def read_lock(project_dir):
    path = os.path.join(project_dir, LOCKFILE)
    if not os.path.isfile(path):
        return None
    try:
        lock = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SahlError(f"{LOCKFILE} مش JSON سليم: {e}")
    if not isinstance(lock, dict) or not isinstance(
            lock.get("dependencies"), list):
        raise SahlError(f"{LOCKFILE} شكله غلط — اعمله من جديد بـ sahlc lock")
    return lock


def verify_lock(project_dir, report=None):
    """يقارن sahl.json بالقفل؛ يرجع (مشاكل, تحذيرات)."""
    if report is None:
        report = load_project_deps(project_dir)
    problems, warnings = list(report.errors), list(report.warnings)
    lock = read_lock(project_dir)
    if lock is None:
        if report.dependencies:
            warnings.append(
                f"فيه {len(report.dependencies)} تبعية من غير {LOCKFILE} "
                "— اعمله بـ: python3 sahlc.py lock <project>")
        return problems, warnings
    locked = {}
    for entry in lock["dependencies"]:
        if entry.get("kind") == "maven":
            locked[f"maven:{entry.get('group')}:{entry.get('artifact')}"] = entry
        elif entry.get("kind") == "local":
            locked[f"local:{entry.get('path')}"] = entry
        else:
            locked[f"git:{entry.get('url')}"] = entry
    for dep in report.dependencies:
        entry = locked.pop(dep.identity(), None)
        if entry is None:
            problems.append(
                f"«{dep.name}» في sahl.json ومش في القفل — شغل sahlc lock.")
            continue
        if dep.kind == "maven" and entry.get("version") != dep.version:
            problems.append(
                f"«{dep.name}»: الإصدار اتغير {entry.get('version')} -> "
                f"{dep.version} والقفل قديم — شغل sahlc lock.")
        if dep.kind == "maven":
            if entry.get("declared_sha256_mismatch"):
                problems.append(
                    f"«{dep.name}»: sha256 المعلن في sahl.json مش مطابق "
                    "للملف المنزل.")
            if entry.get("sha256"):
                for c in cache_status(report, project_dir):
                    if c["coordinate"] == dep.coordinate and c["cached"] \
                            and c["sha256"] != entry["sha256"]:
                        problems.append(
                            f"«{dep.name}»: بصمة ملف الكاش مختلفة عن "
                            "القفل (اتبدل أو اتعدل) — امسحه ونزله من "
                            "جديد بـ sahlc deps --fetch.")
            if dep.sha256 and entry.get("sha256") \
                    and dep.sha256.lower() != entry["sha256"]:
                problems.append(
                    f"«{dep.name}»: sha256 المعلن مش مطابق للقفل.")
        if dep.kind == "git" and (entry.get("rev") != dep.rev
                                  or entry.get("ref") != dep.ref):
            problems.append(f"«{dep.name}»: ref/rev اتغير والقفل قديم.")
        if dep.kind == "local":
            full = os.path.normpath(os.path.join(project_dir, dep.path))
            if os.path.exists(full) and entry.get("sha256"):
                now = sha256_path(full)
                if now != entry["sha256"]:
                    problems.append(
                        f"«{dep.name}»: بصمة الملف المحلي اتغيرت عن القفل "
                        "(اتعدل أو اتبدل) — راجعه وبعدين sahlc lock.")
            if entry.get("declared_sha256_mismatch"):
                problems.append(
                    f"«{dep.name}»: sha256 المعلن في sahl.json مش مطابق "
                    "للمحتوى الفعلي.")
    for identity in locked:
        problems.append(
            f"القفل فيه «{locked[identity].get('name')}» مش موجودة في "
            "sahl.json — شغل sahlc lock.")
    return problems, warnings


# ---------------- كاش أوفلاين ----------------

def offline_cache_dir(project_dir=None):
    """مجلد الكاش: $SAHL_CACHE_DIR، أو <project>/.sahl/cache/deps،
    أو ~/.cache/sahl/deps. بيتحسب بس، مش بيتنشأ هنا."""
    env = os.environ.get("SAHL_CACHE_DIR")
    if env:
        return os.path.join(env, "deps")
    if project_dir:
        return os.path.join(os.path.abspath(project_dir),
                            ".sahl", "cache", "deps")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "sahl", "deps")


def ensure_cache_dir(project_dir=None):
    path = offline_cache_dir(project_dir)
    os.makedirs(path, exist_ok=True)
    readme = os.path.join(path, "README.md")
    if not os.path.exists(readme):
        with open(readme, "w", encoding="utf-8") as f:
            f.write("# كاش تبعيات سهل (أوفلاين)\n\n"
                    "الترتيب: `<group>/<artifact>/<version>/"
                    "<artifact>-<version>.aar|.jar`\n"
                    "سهل بيقرأ الكاش وبيبلغ عن الناقص، ومبينزلش حاجة "
                    "من الشبكة لوحده.\n")
    return path


def cache_status(report, project_dir=None):
    """لكل تبعية Maven: موجودة في الكاش الأوفلاين ولا ناقصة (+بصمتها)."""
    cache = offline_cache_dir(project_dir)
    out = []
    for dep in report.dependencies:
        if dep.kind != "maven":
            continue
        folder = os.path.join(cache, dep.group, dep.artifact, dep.version)
        found = None
        for ext in (".aar", ".jar"):
            cand = os.path.join(folder, f"{dep.artifact}-{dep.version}{ext}")
            if os.path.isfile(cand):
                found = cand
                break
        out.append({"name": dep.name, "coordinate": dep.coordinate,
                    "cached": bool(found),
                    "path": found,
                    "sha256": sha256_file(found) if found else None,
                    "size_bytes": os.path.getsize(found) if found else None})
    return out


# ---------------- حل وتنزيل Maven (ربط حقيقي) ----------------

class _NotFound(Exception):
    pass


@dataclass
class ResolvedArtifact:
    group: str
    artifact: str
    version: str
    packaging: str = "jar"          # aar | jar
    path: str = None                # ملف الكاش/المحلي الفعلي
    sha256: str = None
    size_bytes: int = None
    repository: str = None
    url: str = None
    direct: bool = False
    scope: str = "implementation"
    compile: bool = True            # على compile classpath
    runtime: bool = True            # يدخل dex/res في الـAPK
    classifier: str = None
    local: bool = False
    via: str = None                 # الإحداثيات اللي جابته (متعدي)

    @property
    def coordinate(self):
        base = f"{self.group}:{self.artifact}:{self.version}"
        return base + (f":{self.classifier}" if self.classifier else "")

    def to_lock_entry(self):
        return {"coordinate": self.coordinate, "group": self.group,
                "artifact": self.artifact, "version": self.version,
                "classifier": self.classifier, "packaging": self.packaging,
                "direct": self.direct, "scope": self.scope,
                "compile": self.compile, "runtime": self.runtime,
                "repository": self.repository, "url": self.url,
                "sha256": self.sha256, "size_bytes": self.size_bytes,
                "via": self.via}


@dataclass
class ResolvedReport:
    artifacts: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    missing: list = field(default_factory=list)

    @property
    def total_bytes(self):
        return sum(a.size_bytes or 0 for a in self.artifacts)


def _resolved_artifacts(resolved):
    if resolved is None:
        return []
    return list(getattr(resolved, "artifacts", resolved) or [])


def _resolved_by_coordinate(resolved):
    return {a.coordinate: a for a in _resolved_artifacts(resolved)}


def maven_url(repository, group, artifact, version, ext, classifier=None):
    if not re.match(r"^[A-Za-z0-9]+$", str(ext)):
        raise SahlError(f"امتداد ملف Maven غلط: «{ext}»")
    if not valid_coordinate(group, artifact, version, classifier):
        raise SahlError(
            f"إحداثيات Maven مش آمنة: {group}:{artifact}:{version}"
            + (f":{classifier}" if classifier else ""))
    name = f"{artifact}-{version}"
    if classifier:
        name += f"-{classifier}"
    return (f"{repository.rstrip('/')}/{group.replace('.', '/')}/"
            f"{artifact}/{version}/{name}.{ext}")


def repositories_for(report):
    """مستودعات sahl.json الأول، بعدين google()/mavenCentral()."""
    out = []
    for repo in list(report.repositories) + DEFAULT_REPOSITORIES:
        if repo not in out:
            out.append(repo)
    return out


def _cache_folder(cache, group, artifact, version):
    return os.path.join(cache, group, artifact, version)


def _cache_file(cache, group, artifact, version, ext, classifier=None):
    if not valid_coordinate(group, artifact, version, classifier):
        raise SahlError(
            f"إحداثيات Maven مش آمنة: {group}:{artifact}:{version}"
            + (f":{classifier}" if classifier else ""))
    name = f"{artifact}-{version}"
    if classifier:
        name += f"-{classifier}"
    path = os.path.join(_cache_folder(cache, group, artifact, version),
                        f"{name}.{ext}")
    # دفاع أخير: المسار النهائي جوه الكاش مهما حصل
    cache_abs = os.path.abspath(cache)
    if not os.path.abspath(path).startswith(cache_abs + os.sep):
        raise SahlError(
            f"مسار كاش بيهرب بره مجلده: {group}:{artifact}:{version}")
    return path


def _find_cached(cache, group, artifact, version, classifier=None):
    for ext in ("aar", "jar"):
        path = _cache_file(cache, group, artifact, version, ext, classifier)
        if os.path.isfile(path):
            return path, ext
    return None, None


def _max_dep_bytes():
    try:
        return int(float(os.environ.get("SAHL_MAX_DEP_MB", "200"))
                   * 1024 * 1024)
    except ValueError:
        return 200 * 1024 * 1024


def _download(url, dest, fetcher=None):
    """ينزل url لـ dest (ذري: ملف مؤقت ثم rename). _NotFound لو 404."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    limit = _max_dep_bytes()
    try:
        if fetcher is not None:
            try:
                data = fetcher(url)
            except (KeyError, FileNotFoundError) as e:
                raise _NotFound(url) from e
            if data is None:
                raise _NotFound(url)
            if len(data) > limit:
                raise SahlError(
                    f"الملف أكبر من حد SAHL_MAX_DEP_MB: {url} "
                    f"({len(data) // (1024 * 1024)}MB)")
            with open(tmp, "wb") as f:
                f.write(data)
        else:
            req = urllib.request.Request(
                url, headers={"User-Agent": f"Sahl/{__version__} (deps)"})
            try:
                with https_opener().open(req, timeout=60) as resp, \
                        open(tmp, "wb") as f:
                    total = 0
                    for chunk in iter(lambda: resp.read(65536), b""):
                        total += len(chunk)
                        if total > limit:
                            raise SahlError(
                                f"التنزيل عدى حد SAHL_MAX_DEP_MB: {url}")
                        f.write(chunk)
            except urllib.error.HTTPError as e:
                if e.code in (404, 410):
                    raise _NotFound(url) from e
                raise SahlError(f"فشل تنزيل {url}: HTTP {e.code}") from e
            except urllib.error.URLError as e:
                raise SahlError(f"فشل تنزيل {url}: {e.reason}") from e
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return dest


def _fetch_first(repos, group, artifact, version, ext, dest,
                 fetcher=None, classifier=None):
    """يجرب المستودعات بالترتيب؛ يرجع (repo, url) أو يرمي _NotFound."""
    for repo in repos:
        url = maven_url(repo, group, artifact, version, ext, classifier)
        try:
            _download(url, dest, fetcher)
            return repo, url
        except _NotFound:
            continue
    raise _NotFound(f"{group}:{artifact}:{version}.{ext}")


# ---- قراءة POM ----
def _pom_text(elem, tag):
    child = elem.find(f"{{*}}{tag}")
    return child.text.strip() if child is not None and child.text else None


def _subst(value, props):
    if not value:
        return value
    for _ in range(5):
        new = re.sub(r"\$\{([^}]+)\}",
                     lambda m: props.get(m.group(1), m.group(0)), value)
        if new == value:
            break
        value = new
    return value


class _PomResolver:
    """بيجيب POMs (كاش أو شبكة لو fetch) وبيبني نموذج: properties +
    dependencyManagement + dependencies، مع parent وBOM import."""

    def __init__(self, cache, repos, fetch, fetcher, warnings):
        self.cache, self.repos = cache, repos
        self.fetch, self.fetcher = fetch, fetcher
        self.warnings = warnings
        self._models = {}

    def pom_path(self, group, artifact, version):
        path = _cache_file(self.cache, group, artifact, version, "pom")
        if os.path.isfile(path):
            return path, None, None
        if not self.fetch:
            return None, None, None
        try:
            repo, url = _fetch_first(self.repos, group, artifact, version,
                                     "pom", path, self.fetcher)
            return path, repo, url
        except _NotFound:
            return None, None, None

    def model(self, group, artifact, version, depth=0):
        key = (group, artifact, version)
        if key in self._models:
            return self._models[key]
        model = {"packaging": None, "properties": {},
                 "managed": {}, "dependencies": [], "repo": None}
        self._models[key] = model
        if depth > 6:
            return model
        path, repo, _url = self.pom_path(group, artifact, version)
        if not path:
            return model
        model["repo"] = repo
        try:
            root = parse_xml_file(path)
        except (ET.ParseError, ValueError, OSError) as e:
            self.warnings.append(
                f"POM تالف {group}:{artifact}:{version}: {e}")
            return model
        props = {"project.groupId": group, "pom.groupId": group,
                 "project.artifactId": artifact,
                 "project.version": version, "pom.version": version}
        parent = root.find("{*}parent")
        parent_managed = {}
        if parent is not None:
            pg = _pom_text(parent, "groupId")
            pa = _pom_text(parent, "artifactId")
            pv = _subst(_pom_text(parent, "version"), props)
            if pg and pa and pv and "${" not in pv:
                pm = self.model(pg, pa, pv, depth + 1)
                props.update(pm["properties"])
                parent_managed = dict(pm["managed"])
        props_elem = root.find("{*}properties")
        if props_elem is not None:
            for child in props_elem:
                tag = child.tag.rsplit("}", 1)[-1]
                if child.text:
                    props[tag] = child.text.strip()
        # خصائص بتشير لخصائص تانية
        for k in list(props):
            props[k] = _subst(props[k], props)
        model["properties"] = props
        model["packaging"] = _pom_text(root, "packaging") or "jar"

        def read_deps(container):
            out = []
            if container is None:
                return out
            for dep in container.findall("{*}dependency"):
                exclusions = set()
                excl = dep.find("{*}exclusions")
                if excl is not None:
                    for ex in excl.findall("{*}exclusion"):
                        exclusions.add((_pom_text(ex, "groupId"),
                                        _pom_text(ex, "artifactId")))
                out.append({
                    "group": _subst(_pom_text(dep, "groupId"), props),
                    "artifact": _subst(_pom_text(dep, "artifactId"), props),
                    "version": _subst(_pom_text(dep, "version"), props),
                    "scope": _pom_text(dep, "scope") or "compile",
                    "type": _pom_text(dep, "type") or "jar",
                    "classifier": _subst(_pom_text(dep, "classifier"), props),
                    "optional": (_pom_text(dep, "optional") or "")
                    .lower() == "true",
                    "exclusions": exclusions,
                })
            return out

        managed = dict(parent_managed)
        dm = root.find("{*}dependencyManagement")
        if dm is not None:
            for dep in read_deps(dm.find("{*}dependencies")):
                if dep["scope"] == "import" and dep["type"] == "pom" \
                        and dep["version"] and "${" not in dep["version"]:
                    bom = self.model(dep["group"], dep["artifact"],
                                     dep["version"], depth + 1)
                    for k, v in bom["managed"].items():
                        managed.setdefault(k, v)
                elif dep["version"]:
                    managed[(dep["group"], dep["artifact"])] = dep["version"]
        model["managed"] = managed
        model["dependencies"] = read_deps(root.find("{*}dependencies"))
        return model


def _lock_sha_map(project_dir):
    try:
        lock = read_lock(project_dir)
    except SahlError:
        return {}
    out = {}
    if not lock:
        return out
    for entry in lock.get("dependencies", []) + lock.get("resolved", []):
        if entry.get("coordinate") and entry.get("sha256"):
            out[entry["coordinate"]] = entry["sha256"]
    return out


def _version_key(version):
    """مفتاح مقارنة إصدارات تقريبي (زي Gradle: الأعلى بيكسب المتعدي)."""
    base, _, qual = str(version).partition("-")
    nums = []
    for part in base.split("."):
        m = re.match(r"(\d+)", part)
        nums.append(int(m.group(1)) if m else 0)
    while len(nums) < 4:
        nums.append(0)
    q = qual.lower()
    rank = 4
    for i, tag in enumerate(("alpha", "beta", "milestone", "rc",
                             "snapshot")):
        if q.startswith(tag):
            rank = i if tag != "snapshot" else 3
            break
    return (tuple(nums), rank, q)


def resolve_dependencies(project_dir, report=None, fetch=False,
                         fetcher=None, missing_ok=False):
    """يحل التبعيات المعلنة (+ المتعدية) لملفات AAR/JAR فعلية في الكاش.

    fetch=False (افتراضي): كاش أوفلاين بس، مفيش شبكة أبداً، والناقص
    خطأ واضح بأمر التنزيل. fetch=True: ينزل من المستودعات للكاش.
    fetcher(url)->bytes حقن للاختبارات (بديل الشبكة).
    بيرجع ResolvedReport؛ sha256 بيتحقق ضد المعلن وضد القفل.
    """
    if report is None:
        report = load_project_deps(project_dir)
    if report.errors:
        raise SahlError("تبعيات فيها أخطاء:\n- " + "\n- ".join(report.errors))
    result = ResolvedReport(warnings=list(report.warnings))
    if not report.dependencies:
        return result
    cache = ensure_cache_dir(project_dir) if fetch \
        else offline_cache_dir(project_dir)
    repos = repositories_for(report)
    poms = _PomResolver(cache, repos, fetch, fetcher, result.warnings)
    lock_sha = _lock_sha_map(project_dir)

    # طابور BFS: المباشر الأول (بيكسب التعارض)، بعدين المتعدي
    queue = []
    for dep in report.dependencies:
        if dep.kind == "git":
            result.missing.append(
                f"«{dep.name}»: تبعية git مش بتتربط تلقائياً — "
                "هاتها يدوياً وحط الـAAR/JAR كتبعية محلية (path).")
            continue
        if dep.scope == "testImplementation":
            result.warnings.append(
                f"«{dep.name}»: testImplementation بره الـAPK، اتخطت.")
            continue
        if dep.kind == "local":
            full = os.path.normpath(os.path.join(project_dir, dep.path))
            files = []
            if os.path.isfile(full) and full.lower().endswith((".aar", ".jar")):
                files = [full]
            elif os.path.isdir(full):
                files = sorted(os.path.join(full, fn)
                               for fn in os.listdir(full)
                               if fn.lower().endswith((".aar", ".jar")))
            if not files:
                result.missing.append(
                    f"«{dep.name}»: محلي «{dep.path}» مش .aar/.jar "
                    "(ولا مجلد فيه واحد) — مش هيتربط.")
                continue
            for path in files:
                art = ResolvedArtifact(
                    group="local", artifact=os.path.splitext(
                        os.path.basename(path))[0],
                    version=dep.version or "local",
                    packaging="aar" if path.lower().endswith(".aar")
                    else "jar",
                    path=path, sha256=sha256_file(path),
                    size_bytes=os.path.getsize(path), direct=True,
                    scope=dep.scope, compile=dep.scope in COMPILE_SCOPES,
                    runtime=dep.scope in RUNTIME_SCOPES, local=True)
                if dep.sha256 and dep.sha256.lower() != art.sha256:
                    raise SahlError(
                        f"«{dep.name}»: sha256 المعلن مش مطابق للملف "
                        "المحلي — وقفنا الربط.")
                result.artifacts.append(art)
            continue
        queue.append({
            "group": dep.group, "artifact": dep.artifact,
            "version": dep.version, "scope": dep.scope, "direct": dep,
            "compile": dep.scope in COMPILE_SCOPES,
            "runtime": dep.scope in RUNTIME_SCOPES,
            "exclusions": frozenset(), "via": None, "classifier": None,
        })

    chosen = {}       # (group, artifact, classifier) -> ResolvedArtifact
    processed = {}    # coordinate -> (compile, runtime) اللي اتعالجت
    warned_conflicts = set()
    while queue:
        item = queue.pop(0)
        if not valid_coordinate(item["group"], item["artifact"],
                                item["version"], item["classifier"]):
            # إحداثيات متعدية من POM طرف تالت مش آمنة كمسار/رابط
            result.missing.append(
                f"إحداثيات تبعية مش آمنة «{item['group']}:"
                f"{item['artifact']}:{item['version']}» جت من "
                f"{item['via']} — اترفضت ومش هتتنزل")
            continue
        key = (item["group"], item["artifact"], item["classifier"])
        if key in chosen:
            prev = chosen[key]
            if prev.version != item["version"]:
                # المباشر المثبّت من المستخدم بيكسب دايماً؛ بين المتعديات
                # الأعلى بيكسب (زي Gradle) عشان مكتبة متطلبش API أحدث
                # من اللي اتربط فعلاً.
                if not prev.direct and not item["direct"] and \
                        _version_key(item["version"]) > \
                        _version_key(prev.version):
                    warn_key = (key, prev.version, item["version"])
                    if warn_key not in warned_conflicts:
                        warned_conflicts.add(warn_key)
                        result.warnings.append(
                            f"تعارض متعدي {item['group']}:"
                            f"{item['artifact']}: رقينا {prev.version} -> "
                            f"{item['version']} (الأعلى بيكسب، جت من "
                            f"{item['via']}).")
                    if prev in result.artifacts:
                        result.artifacts.remove(prev)
                    del chosen[key]
                    # كمّل لتحت: حل الإصدار الأعلى من جديد
                else:
                    warn_key = (key, prev.version, item["version"])
                    if warn_key not in warned_conflicts:
                        warned_conflicts.add(warn_key)
                        result.warnings.append(
                            f"تعارض متعدي {item['group']}:"
                            f"{item['artifact']}: اخترنا {prev.version} "
                            f"(المباشر/الأعلى) وسبنا {item['version']} "
                            f"اللي جت من {item['via']}.")
                    continue
            if key in chosen:
                # نفس الإصدار: وسع الصلاحيات لو جت تاني بـscope أوسع،
                # وعيد معالجة متعدياتها بالصلاحيات الجديدة
                expanded = (prev.compile or item["compile"],
                            prev.runtime or item["runtime"])
                if expanded != (prev.compile, prev.runtime):
                    prev.compile, prev.runtime = expanded
                    if processed.get(prev.coordinate) != expanded:
                        queue.append({**item, "version": prev.version,
                                      "compile": expanded[0],
                                      "runtime": expanded[1],
                                      "direct": None})
                continue
            # ترقية إصدار متعدي: كمّل حل الإصدار الأعلى من جديد تحت

        group, artifact, version = item["group"], item["artifact"], \
            item["version"]
        coord = f"{group}:{artifact}:{version}"
        model = poms.model(group, artifact, version)
        packaging = model["packaging"]
        if packaging == "bundle":
            packaging = "jar"
        path, ext = _find_cached(cache, group, artifact, version,
                                 item["classifier"])
        repo = url = None
        if path is None:
            if not fetch:
                result.missing.append(
                    f"{coord} مش في الكاش الأوفلاين ({cache})")
                # سجلها مختارة عشان منكررش الرسالة، من غير ملف
                chosen[key] = ResolvedArtifact(
                    group=group, artifact=artifact, version=version,
                    packaging=packaging or "jar", direct=bool(item["direct"]),
                    scope=item["scope"], compile=item["compile"],
                    runtime=item["runtime"], classifier=item["classifier"],
                    via=item["via"])
                continue
            exts = [packaging] if packaging in ("aar", "jar") \
                else ["aar", "jar"]
            last = None
            for ext_try in exts:
                dest = _cache_file(cache, group, artifact, version,
                                   ext_try, item["classifier"])
                # المستودع اللي خدم الـPOM الأول، بعدين الباقي
                ordered = ([model["repo"]] if model["repo"] else []) + \
                    [r for r in repos if r != model["repo"]]
                try:
                    repo, url = _fetch_first(ordered, group, artifact,
                                             version, ext_try, dest,
                                             fetcher, item["classifier"])
                    path, ext = dest, ext_try
                    break
                except _NotFound as e:
                    last = e
            if path is None:
                result.missing.append(
                    f"{coord} مش موجود في المستودعات "
                    f"({', '.join(repos)}) — اتأكد من الإحداثيات "
                    f"والإصدار. ({last})")
                chosen[key] = ResolvedArtifact(
                    group=group, artifact=artifact, version=version,
                    packaging=packaging or "jar", direct=bool(item["direct"]),
                    scope=item["scope"], compile=item["compile"],
                    runtime=item["runtime"], classifier=item["classifier"],
                    via=item["via"])
                continue
        else:
            # ملف كاش موجود: استرجع مصدره من sidecar لو موجود
            sidecar = path + ".json"
            if os.path.isfile(sidecar):
                try:
                    meta = json.load(open(sidecar, encoding="utf-8"))
                    repo, url = meta.get("repository"), meta.get("url")
                except (json.JSONDecodeError, OSError):
                    pass
        art = ResolvedArtifact(
            group=group, artifact=artifact, version=version,
            packaging=ext, path=path, sha256=sha256_file(path),
            size_bytes=os.path.getsize(path), repository=repo, url=url,
            direct=bool(item["direct"]), scope=item["scope"],
            compile=item["compile"], runtime=item["runtime"],
            classifier=item["classifier"], via=item["via"])
        # تحقق البصمات: المعلن في sahl.json والقفل
        direct_dep = item["direct"]
        if direct_dep is not None and direct_dep.sha256 \
                and direct_dep.sha256.lower() != art.sha256:
            raise SahlError(
                f"«{direct_dep.name}»: sha256 المعلن في sahl.json مش "
                f"مطابق للملف المنزل {coord} — وقفنا (مصدر متبدل؟).")
        locked = lock_sha.get(art.coordinate)
        if locked and locked != art.sha256:
            if fetch:
                result.warnings.append(
                    f"{coord}: بصمة الملف مختلفة عن القفل — القفل "
                    "هيتحدث بالبصمة الجديدة (راجعها).")
            else:
                raise SahlError(
                    f"{coord}: بصمة ملف الكاش مختلفة عن sahl.lock.json "
                    "— الملف اتبدل. امسحه من الكاش ونزله بـ "
                    "sahlc deps --fetch لو التغيير مقصود.")
        if art.size_bytes and art.size_bytes >= 50 * 1024 * 1024:
            result.warnings.append(
                f"{coord}: ملف ضخم {art.size_bytes / 1048576:.0f}MB — "
                "هيكبر الـAPK والتنزيل على المستخدم جداً.")
        if fetch and url:
            with open(path + ".json", "w", encoding="utf-8") as f:
                json.dump({"repository": repo, "url": url,
                           "sha256": art.sha256}, f, indent=2)
                f.write("\n")
        chosen[key] = art
        result.artifacts.append(art)
        processed[art.coordinate] = (art.compile, art.runtime)

        # التبعيات المتعدية من الـPOM
        if not model["dependencies"] and not os.path.isfile(
                _cache_file(cache, group, artifact, version, "pom")):
            result.warnings.append(
                f"{coord}: مفيش POM متاح — التبعيات المتعدية مش "
                "معروفة ومش هتتربط (نزل بـ --fetch عشان ييجي الـPOM).")
        for sub in model["dependencies"]:
            if sub["optional"] or sub["scope"] in (
                    "test", "provided", "system", "import"):
                continue
            if (sub["group"], sub["artifact"]) in item["exclusions"]:
                continue
            sub_version = sub["version"] or model["managed"].get(
                (sub["group"], sub["artifact"]))
            if not sub_version or "${" in str(sub_version):
                result.warnings.append(
                    f"{coord}: تبعية متعدية {sub['group']}:"
                    f"{sub['artifact']} من غير إصدار معروف — اتخطت.")
                continue
            if _is_dynamic(sub_version):
                single = re.match(r"^\[([^\],]+)\]$", sub_version)
                if single:
                    sub_version = single.group(1)
                else:
                    result.warnings.append(
                        f"{coord}: إصدار متعدي نطاقي {sub['group']}:"
                        f"{sub['artifact']}:{sub_version} — سهل مبيحلش "
                        "نطاقات، ثبته صراحة في sahl.json لو محتاجه.")
                    continue
            queue.append({
                "group": sub["group"], "artifact": sub["artifact"],
                "version": sub_version, "scope": sub["scope"],
                "direct": None,
                "compile": item["compile"] and sub["scope"] == "compile",
                "runtime": item["runtime"]
                and sub["scope"] in ("compile", "runtime"),
                "exclusions": item["exclusions"] | frozenset(
                    sub["exclusions"]),
                "via": coord, "classifier": sub["classifier"],
            })

    if result.missing and not missing_ok:
        raise SahlError(
            "تبعيات ناقصة ومش هتنزل لوحدها (حصة النت):\n- "
            + "\n- ".join(result.missing)
            + f"\nنزلها صراحة: python3 sahlc.py deps {project_dir} "
              "--fetch   (أو build --fetch-deps)")
    return result


def gradle_lines(report):
    """سطور Gradle جاهزة لربط البناء لاحقاً (مش بتتنفذ هنا)."""
    def esc(text):
        # موجة BD: مسار/رابط فيه علامة تنصيص أو سطر جديد كان
        # بيحقن كود Gradle إضافي في السطور المولدة
        return str(text).replace("\\", "\\\\").replace('"', '\\"') \
            .replace("\n", "\\n").replace("\r", "\\r").replace("$", "\\$")
    lines = []
    for dep in report.dependencies:
        if dep.kind == "maven":
            lines.append(f'{dep.scope}("{esc(dep.coordinate)}")')
        elif dep.kind == "local":
            lines.append(f'{dep.scope}(files("{esc(dep.path)}"))')
        else:
            comment = " ".join(
                str(dep.url).splitlines()) + " @ " + " ".join(
                str(dep.rev or dep.ref or "HEAD").splitlines())
            lines.append(f"// git: {comment}"
                         " (يحتاج جلب يدوي/CI قبل البناء)")
    return lines


def doctor_report(project_dir):
    """تكامل doctor: (مشاكل, تحذيرات, إحصائيات) عن التبعيات بس."""
    stats = {"dependencies": 0, "deps_approx_mb": 0.0, "deps_cached": 0,
             "deps_missing_cache": 0, "lockfile": False}
    if not os.path.isfile(os.path.join(project_dir, "sahl.json")):
        return [], [], stats
    try:
        report = load_project_deps(project_dir)
        problems, warnings = verify_lock(project_dir, report)
    except SahlError as e:
        return [str(e)], [], stats
    stats["dependencies"] = len(report.dependencies)
    stats["deps_approx_mb"] = report.approx_mb
    stats["lockfile"] = os.path.isfile(os.path.join(project_dir, LOCKFILE))
    cached = cache_status(report, project_dir)
    stats["deps_cached"] = sum(1 for c in cached if c["cached"])
    stats["deps_missing_cache"] = sum(1 for c in cached if not c["cached"])
    if stats["deps_missing_cache"]:
        warnings.append(
            f"{stats['deps_missing_cache']} تبعية Maven مش في الكاش "
            f"الأوفلاين ({offline_cache_dir(project_dir)}) — البناء "
            "الأوفلاين هيحتاجها موجودة هناك أو شبكة وقت البناء.")
    return problems, warnings, stats
