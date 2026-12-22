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

الوحدة دي إعلان/تحقق/قفل بس: مفيش تنزيل شبكة هنا أبداً (حصة النت
غالية)، والكاش الأوفلاين بيقرأ اللي موجود محلياً وبيبلغ عنه.
ربط التبعيات ببناء الـAPK نفسه (codegen/project) خطوة لاحقة؛
`gradle_lines()` بيجهز سطور Gradle للي هيربطها.
"""
import hashlib
import json
import os
import re
from dataclasses import dataclass, field

from . import __version__
from .errors import SahlError

LOCKFILE = "sahl.lock.json"
LOCKFILE_VERSION = 1
SCOPES = ("implementation", "api", "compileOnly", "runtimeOnly",
          "testImplementation", "debugImplementation", "releaseImplementation")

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
        "notes": "تشغيل فيديو/صوت (ExoPlayer). كل وحدة media3-* لوحدها؛ "
                 "متضيفش الكل.",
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
        "notes": "كاميرا حديثة؛ محتاجة صلاحية كاميرا وموافقة المستخدم. "
                 "الوحدات: camera-core/camera2/lifecycle/view منفصلة.",
    },
    "room": {
        "coordinate": "androidx.room:room-runtime",
        "prefixes": ("androidx.room:",),
        "license": "Apache-2.0", "approx_mb": 0.6,
        "notes": "قاعدة بيانات SQLite؛ room-compiler بيشتغل وقت البناء "
                 "بس (annotation processing) ومش بيتحزم في الـAPK.",
    },
    "workmanager": {
        "coordinate": "androidx.work:work-runtime",
        "prefixes": ("androidx.work:",),
        "license": "Apache-2.0", "approx_mb": 0.6,
        "notes": "مهام خلفية مجدولة؛ أندرويد بيقيدها بموافقة/بطارية.",
    },
    "credentials": {
        "coordinate": "androidx.credentials:credentials",
        "prefixes": ("androidx.credentials:",),
        "license": "Apache-2.0", "approx_mb": 0.3,
        "notes": "Credential Manager (passkeys/تسجيل دخول)؛ غالباً محتاج "
                 "credentials-play-services-auth وخدمات جوجل على الجهاز.",
    },
    "geckoview": {
        "coordinate": "org.mozilla.geckoview:geckoview",
        "prefixes": ("org.mozilla.geckoview:",),
        "license": "MPL-2.0", "approx_mb": 90.0,
        "notes": "محرك فايرفوكس كامل جوه التطبيق: حجم ضخم لكل ABI "
                 "(عشرات الميجا) وترخيص MPL-2.0. متضيفوش إلا لو "
                 "WebView مش مكفي فعلاً، وفكر في نسخة ABI واحدة.",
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
}

_COORD_RE = re.compile(r"^([A-Za-z0-9_.\-]+):([A-Za-z0-9_.\-]+):([^\s:]+)$")
_GROUP_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-+]*$")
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
        if repo.startswith("http://"):
            report.errors.append(
                f"مستودع بـ http مش آمن: {repo} — https بس.")
        elif not repo.startswith("https://"):
            report.errors.append(f"رابط مستودع غريب: {repo}")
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


def build_lock(report, project_dir):
    """يبني قاموس القفل من تقرير تبعيات. حتمي: مرتب ومن غير طابع زمني،
    عشان نفس المدخلات تطلع نفس الملف بايت ببايت."""
    entries = []
    for dep in sorted(report.dependencies, key=lambda d: d.identity()):
        entry = {"name": dep.name, "kind": dep.kind, "scope": dep.scope,
                 "license": dep.license, "pinned": dep.pinned}
        if dep.kind == "maven":
            entry.update({"coordinate": dep.coordinate, "group": dep.group,
                          "artifact": dep.artifact, "version": dep.version,
                          "catalog": dep.catalog,
                          "approx_mb": dep.approx_mb})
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
    return {"lockfile_version": LOCKFILE_VERSION,
            "generated_by": f"sahl {__version__}",
            "repositories": list(report.repositories),
            "approx_total_mb": report.approx_mb,
            "dependencies": entries}


def write_lock(project_dir, report=None):
    """يكتب sahl.lock.json ويرجع (مسار, قاموس القفل). بيرفض لو فيه أخطاء."""
    if report is None:
        report = load_project_deps(project_dir)
    if report.errors:
        raise SahlError("مش هقفل تبعيات فيها أخطاء:\n- "
                        + "\n- ".join(report.errors))
    lock = build_lock(report, project_dir)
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


def gradle_lines(report):
    """سطور Gradle جاهزة لربط البناء لاحقاً (مش بتتنفذ هنا)."""
    lines = []
    for dep in report.dependencies:
        if dep.kind == "maven":
            lines.append(f'{dep.scope}("{dep.coordinate}")')
        elif dep.kind == "local":
            lines.append(f'{dep.scope}(files("{dep.path}"))')
        else:
            lines.append(f"// git: {dep.url} @ {dep.rev or dep.ref or 'HEAD'}"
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
