"""نظام مشاريع سهل: sahl.json، تحميل ملفات متعددة، معاينة، بناء APK، تصدير.

استيراد ملف:  استورد "screens/home.sahl"  (نسبي للملف المستورِد، مرة واحدة،
مع كشف الدورات). استيراد مكتبة:  استورد رياضيات
"""
import json
import os
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field

from . import __version__
from .ast_utils import (app_name_of, component_functions, icon_names,
                        walk_stmts)
from .android_plus import (activity_filters_xml, app_children_xml,
                           collect_components, generated_files,
                           normalize_deep_links, normalize_share_target,
                           normalize_widgets, runtime_components_xml)
from .codegen import PERMISSION_MAP, transpile, validate_permission
from .xml_safe import parse_xml_file
from .deps import load_project_deps, resolve_dependencies
from .native_security import (compile_native, generate_native_java,
                              generate_security_java,
                              parse_native_config, parse_security_config)
from .errors import SahlError
from .lexer import tokenize
from .parser import Parser
from .semantic import analyze, is_file_import
from .stdlib_registry import is_stdlib_module

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PACKAGE = "com.mostafa.sahlapp"
_PACKAGE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


@dataclass
class ProjectConfig:
    name: str = "تطبيق سهل"
    package: str = DEFAULT_PACKAGE
    entry: str = "src/main.sahl"
    version: str = "1.0.0"
    permissions: list = field(default_factory=list)
    theme: object = "sage"          # اسم سمة أو قاموس ألوان {accent, background, surface, text}
    hot_reload: dict = field(default_factory=lambda: {
        "enabled": True, "watch": ["src"], "debounce_ms": 300})
    integrations: list = field(default_factory=list)  # مثال: ["http", "weather"]
    icon: object = None   # "assets/icons/app-icon.png" أو {letter, gradient:[أ,ب]}
    assets: str = "assets"  # مجلد الأصول: images/icons/fonts/lottie
    strict_mode: bool = False  # وضع_صارم: تحذيرات الأنواع تبقى أخطاء
    native: dict = None     # قسم native (JNI/C) مطبّع أو None
    security: dict = field(default_factory=lambda: {"pins": {}})
    locales: dict = None    # {default, locales:{ar:{...},en:{...}}} أو None
    adaptive: dict = field(default_factory=lambda: {
        "tv": False, "tablet": True, "foldable": True,
        "resizeable": True})  # موجة 26: شاشات/تلفاز للمانيفست
    raw: dict = field(default_factory=dict)

    def to_dict(self):
        return {"name": self.name, "package": self.package, "entry": self.entry,
                "version": self.version, "permissions": list(self.permissions),
                "theme": self.theme, "hot_reload": dict(self.hot_reload),
                "integrations": list(self.integrations),
                "icon": self.icon, "assets": self.assets,
                "وضع_صارم": self.strict_mode,
                "native": self.native, "security": self.security,
                "locales": self.locales, "adaptive": self.adaptive}


def load_config(project_dir):
    """يقرأ ويتحقق من sahl.json في مجلد المشروع."""
    path = os.path.join(project_dir, "sahl.json")
    if not os.path.isfile(path):
        raise SahlError(f"مفيش sahl.json في {project_dir} — اعمل مشروع بـ: sahlc.py new <name>")
    try:
        raw = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SahlError(f"sahl.json مش JSON سليم: {e}")
    if not isinstance(raw, dict):
        raise SahlError("sahl.json لازم يكون قاموس JSON")
    cfg = ProjectConfig(raw=raw)
    for key in ("name", "package", "entry", "version"):
        if key in raw:
            if not isinstance(raw[key], str) or not raw[key].strip():
                raise SahlError(f"sahl.json: «{key}» لازم يكون نص مش فاضي")
            setattr(cfg, key, raw[key])
    if not _PACKAGE_RE.match(cfg.package):
        raise SahlError(f"sahl.json: package غلط «{cfg.package}» — مثال: com.mostafa.myapp")
    if "permissions" in raw:
        if not isinstance(raw["permissions"], list) or \
                not all(isinstance(p, str) for p in raw["permissions"]):
            raise SahlError("sahl.json: «permissions» لازم تكون قائمة نصوص")
        cfg.permissions = list(raw["permissions"])
    if "theme" in raw:
        if not isinstance(raw["theme"], (str, dict)):
            raise SahlError("sahl.json: «theme» اسم سمة (sage/night/sand/ocean) أو قاموس ألوان")
        cfg.theme = raw["theme"]
    if "hot_reload" in raw:
        hr = raw["hot_reload"]
        if isinstance(hr, bool):
            cfg.hot_reload = {"enabled": hr, "watch": ["src"], "debounce_ms": 300}
        elif isinstance(hr, dict):
            cfg.hot_reload.update(hr)
        else:
            raise SahlError("sahl.json: «hot_reload» لازم يكون true/false أو قاموس")
    if "integrations" in raw:
        if not isinstance(raw["integrations"], list) or \
                not all(isinstance(i, str) for i in raw["integrations"]):
            raise SahlError("sahl.json: «integrations» لازم تكون قائمة نصوص")
        cfg.integrations = list(raw["integrations"])
    if "icon" in raw:
        if not isinstance(raw["icon"], (str, dict)):
            raise SahlError("sahl.json: «icon» مسار صورة أو قاموس {letter, gradient}")
        cfg.icon = raw["icon"]
    if "assets" in raw:
        if not isinstance(raw["assets"], str):
            raise SahlError("sahl.json: «assets» لازم يكون اسم مجلد")
        cfg.assets = raw["assets"]
    for key in ("وضع_صارم", "strict", "strict_mode"):
        if key in raw:
            value = raw[key]
            if isinstance(value, bool):
                cfg.strict_mode = value
            elif isinstance(value, str) and value.strip() in (
                    "مفعل", "صح", "true", "on", "yes"):
                cfg.strict_mode = True
            elif isinstance(value, str) and value.strip() in (
                    "مقفل", "غلط", "false", "off", "no"):
                cfg.strict_mode = False
            else:
                raise SahlError(
                    "sahl.json: «وضع_صارم» لازم يكون true/false")
    # مكونات أندرويد متقدمة: تحقق مبكر من ويدجت/رابط_عميق/هدف_مشاركة
    normalize_widgets(raw, cfg.name)
    normalize_deep_links(raw)
    normalize_share_target(raw)
    cfg.native = parse_native_config(raw, project_dir)
    cfg.security = parse_security_config(raw)
    from .i18n import parse_locales_config
    cfg.locales = parse_locales_config(raw)
    from .wave26_adaptive import parse_adaptive_config
    cfg.adaptive = parse_adaptive_config(raw)
    return cfg


# صلاحيات كل تكامل معروف (integrations/BUILTINS.md لو موجود بيكمل عليها)
INTEGRATION_PERMISSIONS = {
    "http": ["android.permission.INTERNET"],
    "api": ["android.permission.INTERNET"],
    "شبكة": ["android.permission.INTERNET"],
    "اجلب_رابط": ["android.permission.INTERNET"],
    "weather": ["android.permission.INTERNET"],
    "طقس": ["android.permission.INTERNET"],
    "location": ["android.permission.ACCESS_FINE_LOCATION",
                 "android.permission.ACCESS_COARSE_LOCATION"],
    "موقع": ["android.permission.ACCESS_FINE_LOCATION",
             "android.permission.ACCESS_COARSE_LOCATION"],
    "camera": ["android.permission.CAMERA"],
    "كاميرا": ["android.permission.CAMERA"],
    "bluetooth": ["android.permission.BLUETOOTH_CONNECT"],
    "بلوتوث": ["android.permission.BLUETOOTH_CONNECT"],
    "notifications": ["android.permission.POST_NOTIFICATIONS"],
    "اشعارات": ["android.permission.POST_NOTIFICATIONS"],
    "sensors": [], "حساسات": [],
    "database": [], "قاعدة_بيانات": [],
}


def integration_permissions(integrations):
    out = []
    manifest = os.path.join(REPO_ROOT, "integrations", "manifest.json")
    extra = {}
    if os.path.isfile(manifest):
        try:
            extra = json.load(open(manifest, encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            extra = {}
    for name in integrations or []:
        perms = list(INTEGRATION_PERMISSIONS.get(name, []))
        info = extra.get(name) if isinstance(extra, dict) else None
        if isinstance(info, dict):
            perms += info.get("permissions", [])
        for perm in perms:
            if perm not in out:
                out.append(perm)
    return out


@dataclass
class Target:
    entry: str
    project_dir: str = None
    config: ProjectConfig = None

    @property
    def is_project(self):
        return self.project_dir is not None


def resolve_target(path):
    """مجلد مشروع (فيه sahl.json) أو ملف .sahl واحد -> Target."""
    path = os.path.abspath(path)
    if os.path.isdir(path):
        cfg = load_config(path)
        entry = os.path.join(path, cfg.entry)
        if not os.path.isfile(entry):
            raise SahlError(f"ملف الدخول مش موجود: {cfg.entry} (من sahl.json)")
        return Target(entry=entry, project_dir=path, config=cfg)
    if os.path.isfile(path):
        return Target(entry=path)
    raise SahlError(f"مش لاقي ملف أو مشروع: {path}")


@dataclass
class MergedProgram:
    stmts: list
    files: list                 # كل الملفات المحملة (الرئيسي أولا)
    entry: str
    imported_stmts: list = field(default_factory=list)  # AST لكل ملف مستورد
    sources: dict = field(default_factory=dict)         # path -> source
    strict: bool = False  # أي ملف فيه توجيه #صارم
    stmt_files: dict = field(default_factory=dict)      # id(stmt) -> path (للمصحح/التغطية)

    @property
    def app_name(self):
        return app_name_of(self.stmts)


def _import_entry_in_dir(directory):
    """ملف دخول مكتبة في مجلد: من sahl-package.json أو أسماء معروفة."""
    manifest = os.path.join(directory, "sahl-package.json")
    if os.path.isfile(manifest):
        try:
            entry = json.load(open(manifest, encoding="utf-8")).get("entry")
        except (json.JSONDecodeError, OSError, AttributeError):
            entry = None
        if entry and isinstance(entry, str):
            # دخول الحزمة لازم يفضل جوه مجلدها (موجة D): manifest
            # طرف تالت مايوجهش الاستيراد لملف بره الحزمة بـ../
            base = os.path.realpath(directory)
            candidate = os.path.realpath(os.path.join(base, entry))
            if candidate.startswith(base + os.sep) and \
                    os.path.isfile(candidate):
                return candidate
    for candidate_name in ("main.sahl", "lib.sahl",
                           os.path.basename(directory) + ".sahl",
                           os.path.join("src", "main.sahl")):
        candidate = os.path.join(directory, candidate_name)
        if os.path.isfile(candidate):
            return candidate
    return None


def _resolve_import(base_dir, import_path):
    """يحل استورد "ملف.sahl" لملف فعلي أو None.

    الترتيب: نسبي للملف المستورِد، وبعدين «libs/...» من أي مجلد أب
    (حزم محلية في جذر المشروع حتى لو المستورِد في src/)، ومجلد مكتبة
    بيتحل لملف دخوله (استورد "libs/حسابيات" من غير اسم ملف).
    """
    candidates = [os.path.normpath(os.path.join(base_dir, import_path))]
    if import_path.replace("\\", "/").startswith("libs/"):
        parent = os.path.dirname(os.path.abspath(base_dir))
        for _ in range(8):
            candidates.append(os.path.normpath(
                os.path.join(parent, import_path)))
            upper = os.path.dirname(parent)
            if upper == parent:
                break
            parent = upper
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
        if os.path.isdir(candidate):
            entry = _import_entry_in_dir(candidate)
            if entry:
                return entry
        if not candidate.endswith(".sahl") and \
                os.path.isfile(candidate + ".sahl"):
            return candidate + ".sahl"
    return None


class _Loader:
    def __init__(self, project_mode=False):
        self.project_mode = project_mode
        self.visited = {}       # abspath -> stmts
        self.stack = []
        self.files = []
        self.imported_stmts = []
        self.sources = {}
        self.strict = False
        self.stmt_files = {}

    def load_file(self, path, is_entry=False):
        path = os.path.abspath(path)
        if path in self.stack:
            chain = " -> ".join(os.path.basename(p) for p in self.stack + [path])
            raise SahlError(f"دورة استيراد (import cycle): {chain}")
        if path in self.visited:
            return []           # كل ملف مرة واحدة
        if not os.path.isfile(path):
            raise SahlError(f"ملف مستورد مش موجود: {path}")
        source = open(path, encoding="utf-8").read()
        return self._load(source, os.path.dirname(path), path, is_entry)

    def load_source(self, source, base_dir, name="<source>"):
        return self._load(source, base_dir or os.getcwd(), name, True)

    def _load(self, source, base_dir, name, is_entry):
        self.stack.append(name)
        try:
            stmts = Parser(tokenize(source)).parse()
        except SahlError as e:
            raise SahlError(e.msg, e.line, filename=os.path.basename(name),
                            column=e.column)
        if getattr(stmts, "strict", False):
            self.strict = True
        self.sources[name] = source
        for _stmt in walk_stmts(stmts):
            self.stmt_files[id(_stmt)] = name
        if name not in self.files:
            self.files.append(name)
        merged = []
        for stmt in stmts:
            if stmt[0] == "import" and not is_stdlib_module(stmt[1]):
                if not is_file_import(stmt[1]):
                    merged.append(stmt)  # الفحص الدلالي هيبلغ عن الاستيراد المجهول
                    continue
                target = _resolve_import(base_dir, stmt[1])
                if target is None:
                    raise SahlError(
                        f"مش لاقي الملف المستورد «{stmt[1]}» (نسبي لـ {os.path.basename(name)})",
                        stmt[2], filename=os.path.basename(name))
                sub = self.load_file(target)
                if sub:
                    self.imported_stmts.append(sub)
                merged.extend(sub)
            else:
                merged.append(stmt)
        self.stack.pop()
        if not is_entry:
            self.visited[name] = merged
        return merged


def load_program(entry_path, project_mode=False):
    loader = _Loader(project_mode=project_mode)
    stmts = loader.load_file(entry_path, is_entry=True)
    return MergedProgram(stmts=stmts, files=loader.files,
                         entry=os.path.abspath(entry_path),
                         imported_stmts=loader.imported_stmts,
                         sources=loader.sources, strict=loader.strict,
                         stmt_files=loader.stmt_files)


def load_source_program(source, base_dir=None, name="<source>", project_mode=False):
    loader = _Loader(project_mode=project_mode)
    stmts = loader.load_source(source, base_dir, name)
    return MergedProgram(stmts=stmts, files=loader.files, entry=name,
                         imported_stmts=loader.imported_stmts,
                         sources=loader.sources, strict=loader.strict,
                         stmt_files=loader.stmt_files)


def check_target(path):
    """فحص دلالي لملف/مشروع؛ يرجع (Target, MergedProgram, [errors])."""
    target = resolve_target(path)
    program = load_program(target.entry, project_mode=target.is_project)
    strict = program.strict or bool(
        target.config is not None and target.config.strict_mode)
    errors = analyze(program.stmts, project_mode=target.is_project,
                     imported_stmts=program.imported_stmts, strict=strict)
    return target, program, errors


REQUIRED_TREE = [
    "sahl.json", "README.md", "AGENTS.md", "src/main.sahl",
    "src/screens", "src/components", "src/services", "src/models",
    "src/themes", "assets/images", "assets/icons", "assets/fonts",
    "assets/lottie", "tests", "docs", "config", "build",
]


def doctor(path):
    """فحص شجرة مشروع سهل كاملة؛ يرجع (مشاكل, تحذيرات, إحصائيات).

    المشروع الاحترافي لازم يكون شجرة ملفات/مجلدات كاملة، مش ملف واحد.
    أي وكيل يقدر يشغل: python3 sahlc.py doctor <project>
    """
    problems, warnings = [], []
    if not os.path.isdir(path):
        return ([f"«{path}» مش مجلد مشروع — اعمل مشروع كامل بـ: "
                 f"python3 sahlc.py new <name> --template app"], [], {})
    root = os.path.abspath(path)
    for rel in REQUIRED_TREE:
        if not os.path.exists(os.path.join(root, rel)):
            problems.append(f"ناقص من الشجرة: {rel}")
    sahl_files = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("build", ".git", "__pycache__")]
        for fn in files:
            if fn.endswith(".sahl"):
                sahl_files.append(os.path.join(dirpath, fn))
    if len(sahl_files) < 5:
        problems.append(
            f"المشروع فيه {len(sahl_files)} ملف سهل بس — المشروع الاحترافي "
            "لازم يتقسم شاشات/مكونات/خدمات/نماذج (5 ملفات على الأقل). "
            "استخدم sahlc.py new أو قسم الكود واستورد الملفات.")
    stats = {"sahl_files": len(sahl_files)}
    try:
        target, program, errors = check_target(root)
        stats["loaded_files"] = len(program.files)
        stats["pages"] = sum(1 for st in walk_stmts(program.stmts)
                              if st[0] == "page")
        for e in errors:
            problems.append(str(e))
    except SahlError as e:
        problems.append(str(e))
    # لا Java/Kotlin مكتوب يدوياً في مصدر المشروع (المولد في build/ بس)
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("build", ".git", "__pycache__")]
        for fn in files:
            if fn.endswith((".java", ".kt")):
                rel = os.path.relpath(os.path.join(dirpath, fn), root)
                problems.append(
                    f"ملف {rel} مكتوب يدوياً — ممنوع: المشروع كله سهل، "
                    "والمترجم بيولد Java في build/ لوحده.")
    return problems, warnings, stats


def fix_tree(path):
    """ينشئ الناقص من شجرة المشروع القياسية من غير ما يلمس الموجود.

    يرجع قائمة المسارات النسبية اللي اتعملت. ملفات البداية آمنة
    وصريحة (sahl.json/README/AGENTS/src/main.sahl لو ناقصين) —
    مفيش كتابة فوق أي ملف موجود أبداً (موجة 17).
    """
    if not os.path.isdir(path):
        raise SahlError(f"«{path}» مش مجلد مشروع — اعمله الأول بـ "
                        "python3 sahlc.py new <name> --template app")
    root = os.path.abspath(path)
    name = os.path.basename(root) or "sahl-app"
    starters = {
        "sahl.json": json.dumps(
            {"name": name, "package": "com.example." + slugify(name).replace("-", ""),
             "entry": "src/main.sahl", "version": "1.0.0",
             "theme": "calm-light", "permissions": []},
            ensure_ascii=False, indent=2) + "\n",
        "README.md": f"# {name}\n\nمشروع سهل — شغّله: "
                     "`python3 sahlc.py run .` وابنيه: "
                     "`python3 sahlc.py all . -o app.apk`\n",
        "AGENTS.md": "# دليل الوكلاء\n\nالمشروع كله سهل بس، شجرة كاملة "
                     "مش ملف واحد. قبل التسليم: "
                     "`python3 sahlc.py agent pipeline . -o app.apk --json`\n",
        # اسم مجلد فيه تنصيص/سطر جديد مايكسرش الكود المولد
        "src/main.sahl": f"تطبيق {json.dumps(name, ensure_ascii=False)} {{\n"
                         '    صفحة "الرئيسية" {\n'
                         '        بطاقة {\n'
                         f"            عنوان {json.dumps(name, ensure_ascii=False)}\n"
                         '            وصف "ابدأ من هنا"\n'
                         "        }\n    }\n}\n",
    }
    created = []
    for rel in REQUIRED_TREE:
        full = os.path.join(root, rel)
        if os.path.exists(full):
            continue
        if "." in os.path.basename(rel):        # ملف
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(starters.get(rel, ""))
        else:                                   # مجلد
            os.makedirs(full, exist_ok=True)
            keep = os.path.join(full, "README.md")
            if not os.path.exists(keep):
                with open(keep, "w", encoding="utf-8") as f:
                    f.write(f"# {rel}\n")
        created.append(rel)
    return created


def slugify(name, fallback="sahl-app"):
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return slug or fallback


def normalize_permissions(permissions):
    out = []
    for perm in permissions or []:
        # تحقق شكلي (موجة D): نص صلاحية من sahl.json/كود مايعديش
        # للمانيفست لو مش اسم أندرويد سليم — حقن XML ممنوع
        mapped = validate_permission(PERMISSION_MAP.get(perm, perm))
        if mapped not in out:
            out.append(mapped)
    # موقع دقيق بيعلن التقريبي معاه (اختيار الدقة في أندرويد 12+)
    if "android.permission.ACCESS_FINE_LOCATION" in out and \
            "android.permission.ACCESS_COARSE_LOCATION" not in out:
        out.append("android.permission.ACCESS_COARSE_LOCATION")
    return out


def preview_metadata(path):
    """بيانات معاينة حية: شاشات/مكونات/أيقونات/سمة/صلاحيات (لأدوات المعاينة)."""
    target, program, errors = check_target(path)
    base = target.project_dir or os.path.dirname(target.entry)
    screens, components = [], []
    for f in program.files:
        rel = os.path.relpath(f, base)
        stmts = Parser(tokenize(program.sources[f])).parse()
        pages = [s[1][1] for s in walk_stmts(stmts)
                 if s[0] == "page" and s[1][0] == "str"]
        if "/screens/" in f.replace(os.sep, "/") or f == target.entry or pages:
            screens.append({"file": rel, "pages": pages})
        for fn in component_functions(stmts):
            components.append({"name": fn, "file": rel})
    cfg = target.config
    return {
        "sahl_version": __version__,
        "app_name": program.app_name or (cfg.name if cfg else None),
        "package": cfg.package if cfg else DEFAULT_PACKAGE,
        "version": cfg.version if cfg else "1.0.0",
        "entry": os.path.relpath(target.entry, base),
        "theme": cfg.theme if cfg else "sage",
        "permissions": normalize_permissions(cfg.permissions if cfg else []),
        "hot_reload": cfg.hot_reload if cfg else {"enabled": False},
        "integrations": list(cfg.integrations) if cfg else [],
        "locales": (sorted(cfg.locales["locales"])
                    if cfg and cfg.locales else []),
        "default_locale": (cfg.locales["default"]
                           if cfg and cfg.locales else None),
        "screens": screens,
        "components": components,
        "icons": icon_names(program.stmts),
        "files": [os.path.relpath(f, base) for f in program.files],
        "counts": {
            "files": len(program.files),
            "screens": len(screens),
            "components": len(components),
            "icons": len(icon_names(program.stmts)),
            "lines": sum(s.count("\n") + 1 for s in program.sources.values()),
        },
        "errors": [str(e) for e in errors],
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def write_preview(path, out=None):
    target = resolve_target(path)
    meta = preview_metadata(path)
    if out is None:
        base = target.project_dir or os.getcwd()
        out = os.path.join(base, "build", "preview.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return out, meta


# ---------------- بناء APK وتصدير ----------------
ICON_XML = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#2F6B45"
        android:pathData="M0,0h108v108h-108z"/>
    <path android:fillColor="#D5ECDC"
        android:pathData="M54,54m-30,0a30,30 0,1 1,60 0a30,30 0,1 1,-60 0"/>
    <path android:strokeColor="#2F6B45" android:strokeWidth="7"
        android:strokeLineCap="round" android:strokeLineJoin="round"
        android:pathData="M40,55 L50,65 L70,42"/>
</vector>
"""

WORKFLOW_YML = """name: Build Sahl APK
on: [push, workflow_dispatch]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '17' }
      - name: Install Android SDK packages
        run: |
          yes | $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager --licenses > /dev/null || true
          $ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager "platforms;android-34" "build-tools;34.0.0"
      - name: Build APK with Sahl compiler
        run: python3 sahlc.py build {target} -o app.apk
      - uses: actions/upload-artifact@v4
        with: { name: sahl-app-apk, path: app.apk }
"""


def find_toolchain():
    jdk = os.environ.get("SAHL_JDK") or os.path.join(REPO_ROOT, ".toolchain", "jdk")
    sdk = os.environ.get("SAHL_SDK") or os.environ.get("ANDROID_SDK_ROOT") or \
        os.path.join(REPO_ROOT, ".toolchain", "android-sdk")
    javac = os.path.join(jdk, "bin", "javac")
    if not os.path.exists(javac):
        javac = shutil.which("javac") or javac
    keytool = os.path.join(jdk, "bin", "keytool")
    if not os.path.exists(keytool):
        keytool = shutil.which("keytool") or keytool
    return javac, keytool, sdk


def find_r8_jar():
    """r8.jar حديث: $SAHL_R8_JAR أو .toolchain/r8*.jar؛ None لو مفيش.

    d8 بتاع build-tools 34 (R8 8.2) بيقع NPE على classfiles مكتبات
    حديثة (GeckoView 162 وAndroidX core 1.19 وmedia3 1.11 — اتثبت
    بالتجربة)، فلو فيه r8.jar أحدث في .toolchain بنفضله لـd8/R8."""
    cand = os.environ.get("SAHL_R8_JAR")
    if cand and os.path.isfile(cand):
        return cand
    toolchain = os.path.join(REPO_ROOT, ".toolchain")
    if os.path.isdir(toolchain):
        jars = sorted(fn for fn in os.listdir(toolchain)
                      if fn.startswith("r8") and fn.endswith(".jar"))
        if jars:
            return os.path.join(toolchain, jars[-1])
    return None


def d8_command(build_tools, javac=None):
    """أمر d8: r8.jar الحديث لو موجود، وإلا d8 بتاع build-tools."""
    r8_jar = find_r8_jar()
    if r8_jar:
        if not javac:
            javac, _kt, _sdk = find_toolchain()
        java = os.path.join(os.path.dirname(javac), "java")
        return [java, "-cp", r8_jar, "com.android.tools.r8.D8"]
    return [os.path.join(build_tools, "d8")]


def _run_tool(cmd):
    print("+", " ".join(cmd))
    env = dict(os.environ)
    jdk = os.path.join(REPO_ROOT, ".toolchain", "jdk")
    if os.path.isdir(jdk):
        env["JAVA_HOME"] = jdk
        env["PATH"] = os.path.join(jdk, "bin") + os.pathsep + env.get("PATH", "")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        print(r.stdout[-3000:])
        print(r.stderr[-3000:], file=__import__("sys").stderr)
        raise SystemExit(f"فشل الأمر: {cmd[0]}")
    return r


# تحصين المانيفست (موجة 6): مفيش نسخ احتياطي لبيانات التطبيق
# (allowBackup=false + قواعد استخراج بيانات صريحة بتستبعد كل
# حاجة من النسخ السحابي والنقل بين الأجهزة)، ومفيش http مكشوف
# (usesCleartextTraffic=false + إعداد أمان شبكة صريح، الاستثناء
# الوحيد localhost للتطوير المحلي). الملفات دي بتتولد في res/xml
# في كل بناء (build وrelease) بـ write_hardening_res.
DATA_EXTRACTION_RULES_XML = """<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="root" path="." />
        <exclude domain="file" path="." />
        <exclude domain="database" path="." />
        <exclude domain="sharedpref" path="." />
        <exclude domain="external" path="." />
    </cloud-backup>
    <device-transfer>
        <exclude domain="root" path="." />
        <exclude domain="file" path="." />
        <exclude domain="database" path="." />
        <exclude domain="sharedpref" path="." />
        <exclude domain="external" path="." />
    </device-transfer>
</data-extraction-rules>
"""

NETWORK_SECURITY_CONFIG_XML = """<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">localhost</domain>
        <domain includeSubdomains="false">127.0.0.1</domain>
    </domain-config>
</network-security-config>
"""


def write_hardening_res(res_root):
    """ملفات res/xml للتحصين اللي المانيفست بيشاور عليها."""
    xml_dir = os.path.join(res_root, "xml")
    os.makedirs(xml_dir, exist_ok=True)
    with open(os.path.join(xml_dir, "sahl_data_extraction_rules.xml"),
              "w", encoding="utf-8") as f:
        f.write(DATA_EXTRACTION_RULES_XML)
    with open(os.path.join(xml_dir, "sahl_network_security_config.xml"),
              "w", encoding="utf-8") as f:
        f.write(NETWORK_SECURITY_CONFIG_XML)


def write_i18n_res(res_root, cfg):
    """strings.xml من locales في sahl.json (values/values-ar/values-en)."""
    if cfg is None or not getattr(cfg, "locales", None):
        return []
    from .i18n import locale_resource_files
    written = []
    for rel, content in locale_resource_files(cfg.locales).items():
        dest = os.path.join(res_root, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(rel)
    return written


def install_i18n_java(src_dir, cfg):
    """SahlI18nConfig.java مولّد فوق النسخة الافتراضية في runtime."""
    if cfg is None or not getattr(cfg, "locales", None):
        return False
    from .i18n import generate_i18n_java
    dest = os.path.join(src_dir, "com", "sahl", "runtime",
                        "SahlI18nConfig.java")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        f.write(generate_i18n_java(cfg.locales))
    return True


def manifest_xml(package, app_name, permissions, activity=".MainActivity",
                 icon="@drawable/ic_launcher", extra_top_level="",
                 extra_app_children="", activity_filters="",
                 adaptive=None):
    # موجة 26: شاشات كبيرة/resizeable/leanback من sahl.json adaptive
    from .wave26_adaptive import adaptive_manifest_xml
    _adapt_top, _adapt_attrs, _adapt_filters = \
        adaptive_manifest_xml(adaptive)
    extra_top_level = "\n".join(
        x for x in (_adapt_top, extra_top_level) if x)
    activity_filters = activity_filters + _adapt_filters
    from xml.sax.saxutils import escape as _esc_raw

    def _esc(value):
        # موجة BD: حروف تحكم غير صالحة في XML 1.0 (NUL وغيرها من
        # اسم تطبيق/صلاحية) كانت بتطلع مانيفست مش well-formed
        # يقع عند aapt برسالة غامضة — بتتشال قبل الهروب
        clean = "".join(
            c for c in str(value)
            if c in "\t\n\r" or ord(c) >= 0x20 and ord(c) not in
            (0xFFFE, 0xFFFF))
        return _esc_raw(clean, {'"': "&quot;"})
    # هروب كل قيم الخصائص (موجة D، دفاع بعمق فوق تحقق
    # normalize_permissions): صلاحية جاية من مانيفست مكتبة AAR
    # ممكن تحمل علامة تنصيص مفكوكة من &quot; فتكسر/تحقن XML
    perms = "\n".join(
        f'    <uses-permission android:name="{_esc(p)}" />'
        for p in permissions)
    filters = ("\n" + activity_filters) if activity_filters else ""
    label = _esc(app_name)
    package = _esc(package)
    icon = _esc(icon)
    activity = _esc(activity)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{package}">
{perms}
{extra_top_level}
    <application
        android:label="{label}"
        android:icon="{icon}"
        android:supportsRtl="true"
        android:allowBackup="false"
        android:fullBackupContent="false"
        android:dataExtractionRules="@xml/sahl_data_extraction_rules"
        android:usesCleartextTraffic="false"
        android:networkSecurityConfig="@xml/sahl_network_security_config"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name="{activity}" android:exported="true"
            android:launchMode="singleTop"
            android:configChanges="orientation|screenSize|keyboardHidden|smallestScreenSize|screenLayout|density|fontScale|locale|layoutDirection|uiMode"{_adapt_attrs}>
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>{filters}
        </activity>
        <receiver android:name="com.sahl.runtime.SahlMedia$NotifyReceiver"
            android:exported="false" />
{runtime_components_xml()}
{extra_app_children}
    </application>
</manifest>
"""


def _hex_rgb(value, fallback=(15, 118, 110)):
    try:
        v = str(value).lstrip("#")
        return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def generate_app_icon(project_dir, cfg, res_dir):
    """أيقونة تطبيق: صورة من assets/icons أو توليد تدرج+حرف من sahl.json.
    يرجع مرجع الأيقونة للمانيفست أو None للافتراضية."""
    icon_cfg = cfg.icon if cfg else None
    if icon_cfg is None and project_dir:
        for cand in ("assets/icons/app-icon.png", "assets/icon.png"):
            if os.path.isfile(os.path.join(project_dir, cand)):
                icon_cfg = cand
                break
    if icon_cfg is None:
        return None
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    size = 512
    img = None
    if isinstance(icon_cfg, str) and project_dir:
        # أيقونة بره المشروع (../) ماتتقراش (موجة BL)
        _root = os.path.realpath(project_dir)
        path = os.path.realpath(os.path.join(_root, icon_cfg))
        if path.startswith(_root + os.sep) and os.path.isfile(path):
            try:
                img = Image.open(path).convert("RGBA").resize((size, size))
            except Exception:
                img = None  # صورة تالفة: أيقونة مولدة بدل كراش
    if img is None:
        spec = icon_cfg if isinstance(icon_cfg, dict) else {}
        grad = spec.get("gradient")
        if not isinstance(grad, (list, tuple)) or not grad:
            grad = ["#0F766E", "#F59E0B"]
        a = _hex_rgb(grad[0])
        b = _hex_rgb(grad[1] if len(grad) > 1 else grad[0], (245, 158, 11))
        img = Image.new("RGBA", (size, size))
        px = img.load()
        for y in range(size):
            for x in range(size):
                t = (x + y) / (2 * size)
                px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t)
                                 for i in range(3)) + (255,)
        draw = ImageDraw.Draw(img)
        letter = str(spec.get("letter") or (cfg.name[:1] if cfg else "س"))
        font = None
        for cand in ("/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
                     "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.isfile(cand):
                try:
                    font = ImageFont.truetype(cand, 300)
                    break
                except Exception:
                    pass
        draw.text((size // 2, size // 2), letter, font=font,
                  fill=(255, 255, 255, 255), anchor="mm")
    mip = os.path.join(os.path.dirname(res_dir), "mipmap-xxxhdpi")
    os.makedirs(mip, exist_ok=True)
    img.save(os.path.join(mip, "ic_launcher.png"))
    img.save(os.path.join(mip, "ic_launcher_foreground.png"))
    # أيقونة تكيفية (adaptive) لأندرويد 8+ — الخلفية لون والمقدمة صورة
    # (ممنوع الإشارة لنفس الاسم وإلا يحصل تكرار لا نهائي)
    anydpi = os.path.join(os.path.dirname(res_dir), "mipmap-anydpi-v26")
    os.makedirs(anydpi, exist_ok=True)
    with open(os.path.join(anydpi, "ic_launcher.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                '    <background android:drawable="@color/ic_launcher_background"/>\n'
                '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
                '</adaptive-icon>\n')
    values = os.path.join(os.path.dirname(res_dir), "values")
    os.makedirs(values, exist_ok=True)
    with open(os.path.join(values, "ic_launcher_background.xml"),
              "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                '<resources>\n'
                '    <color name="ic_launcher_background">#0F766E</color>\n'
                '</resources>\n')
    return "@mipmap/ic_launcher"


def _project_assets(project_dir, cfg):
    """ملفات مجلد الأصول (images/icons/fonts/lottie) لدخول الـAPK."""
    if not project_dir:
        return []
    base = os.path.join(project_dir, cfg.assets if cfg else "assets")
    # حصر الأصول جوه المشروع (موجة BL): assets="../../.." أو مسار
    # مطلق في sahl.json طرف تالت كان بيحزم ملفات بره المشروع
    # (أسرار المستخدم) جوه الـAPK، وروابط رمزية جوه assets كانت
    # بتسرب محتوى بره بنفس الطريقة
    root_real = os.path.realpath(project_dir)
    base_real = os.path.realpath(base)
    if base_real != root_real and not base_real.startswith(
            root_real + os.sep):
        raise SahlError(
            "sahl.json: «assets» لازم يكون مجلد جوه المشروع — "
            f"المسار الحالي بيخرج بره: {cfg.assets if cfg else 'assets'}")
    out = []
    if os.path.isdir(base_real):
        for root, dirs, files in os.walk(base_real):
            dirs[:] = [d for d in dirs
                       if os.path.realpath(os.path.join(root, d))
                       .startswith(base_real + os.sep)]
            for fn in sorted(files):
                if fn.lower().endswith((".md", ".svg")):
                    continue
                full = os.path.join(root, fn)
                if not os.path.realpath(full).startswith(
                        base_real + os.sep):
                    continue  # رابط رمزي لبره: يتخطى، مايتسربش
                rel = os.path.relpath(full, base_real)
                out.append((full, "assets/" + rel.replace(os.sep, "/")))
    return out



# ---------------- ربط تبعيات Maven/AAR ----------------
_ANDROID_NS = "http://schemas.android.com/apk/res/android"
_TOOLS_NS = "http://schemas.android.com/tools"

# جسر Lottie الحقيقي: بيُزرع بس لما تبعية lottie معلنة ومربوطة،
# ومكوّن «متحرك» في سهل بيتحول له بدل المشغل المبسط المدمج.
LOTTIE_BRIDGE_JAVA = """package com.sahl.deps;

import android.content.Context;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import com.airbnb.lottie.LottieAnimationView;

/** Generated by Sahl when com.airbnb.android:lottie is a linked dependency.
 *  متحرك "success" loads assets/lottie/success.json with real Lottie;
 *  متحرك "lottie/x.json" / "x.json" are taken as asset paths as-is.
 *  Missing asset falls back to a small built-in pulse animation JSON. */
public final class SahlLottie {
    private SahlLottie() {}

    private static final String FALLBACK_JSON =
        "{\\"v\\":\\"5.7.4\\",\\"fr\\":30,\\"ip\\":0,\\"op\\":60,\\"w\\":200,\\"h\\":200,"
        + "\\"nm\\":\\"sahl-pulse\\",\\"ddd\\":0,\\"assets\\":[],\\"layers\\":[{"
        + "\\"ddd\\":0,\\"ind\\":1,\\"ty\\":4,\\"nm\\":\\"dot\\",\\"sr\\":1,"
        + "\\"ks\\":{\\"o\\":{\\"a\\":0,\\"k\\":100},\\"r\\":{\\"a\\":0,\\"k\\":0},"
        + "\\"p\\":{\\"a\\":0,\\"k\\":[100,100,0]},"
        + "\\"a\\":{\\"a\\":0,\\"k\\":[0,0,0]},"
        + "\\"s\\":{\\"a\\":1,\\"k\\":[{\\"i\\":{\\"x\\":[0.4,0.4,0.4],\\"y\\":[1,1,1]},"
        + "\\"o\\":{\\"x\\":[0.6,0.6,0.6],\\"y\\":[0,0,0]},\\"t\\":0,\\"s\\":[70,70,100]},"
        + "{\\"i\\":{\\"x\\":[0.4,0.4,0.4],\\"y\\":[1,1,1]},"
        + "\\"o\\":{\\"x\\":[0.6,0.6,0.6],\\"y\\":[0,0,0]},\\"t\\":30,\\"s\\":[110,110,100]},"
        + "{\\"t\\":60,\\"s\\":[70,70,100]}]}},\\"ao\\":0,\\"shapes\\":[{\\"ty\\":\\"el\\","
        + "\\"p\\":{\\"a\\":0,\\"k\\":[0,0]},\\"s\\":{\\"a\\":0,\\"k\\":[120,120]}},"
        + "{\\"ty\\":\\"fl\\",\\"c\\":{\\"a\\":0,\\"k\\":[0.18,0.42,0.27,1]},"
        + "\\"o\\":{\\"a\\":0,\\"k\\":100}}],\\"ip\\":0,\\"op\\":60,\\"st\\":0,\\"bm\\":0}]}";

    public static View lottie(ViewGroup parent, Object name) {
        Context c = parent.getContext();
        String raw = name == null ? "" : String.valueOf(name).trim();
        String asset = raw.endsWith(".json")
            ? (raw.contains("/") ? raw : "lottie/" + raw)
            : "lottie/" + raw + ".json";
        LottieAnimationView v = new LottieAnimationView(c);
        boolean exists = false;
        try {
            java.io.InputStream in = c.getAssets().open(asset);
            in.close();
            exists = true;
        } catch (Exception ignored) {}
        if (exists) {
            v.setAnimation(asset);
        } else {
            v.setAnimationFromJson(FALLBACK_JSON, "sahl-pulse");
        }
        v.setRepeatCount(com.airbnb.lottie.LottieDrawable.INFINITE);
        v.playAnimation();
        float density = c.getResources().getDisplayMetrics().density;
        int size = (int) (160 * density);
        LinearLayout.LayoutParams p =
            new LinearLayout.LayoutParams(size, size);
        p.gravity = Gravity.CENTER_HORIZONTAL;
        p.topMargin = (int) (14 * density);
        parent.addView(v, p);
        return v;
    }
}
"""


# جسر GeckoView الحقيقي: بيُزرع بس لما تبعية org.mozilla.geckoview
# معلنة ومربوطة، ومكوّن «متصفح_جيكو» في سهل بيتحول له. من غير
# التبعية البناء بيقف برسالة واضحة بدل خطأ javac غامض.
GECKO_BRIDGE_JAVA = """package com.sahl.deps;

import android.content.Context;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.Toast;
import java.io.File;
import java.io.FileWriter;
import org.mozilla.geckoview.AllowOrDeny;
import org.mozilla.geckoview.GeckoResult;
import org.mozilla.geckoview.GeckoRuntime;
import org.mozilla.geckoview.GeckoRuntimeSettings;
import org.mozilla.geckoview.GeckoSession;
import org.mozilla.geckoview.GeckoSessionSettings;
import org.mozilla.geckoview.GeckoView;
import org.mozilla.geckoview.WebExtension;
import org.mozilla.geckoview.WebExtensionController;

/** Generated by Sahl when org.mozilla.geckoview is a linked dependency.
 *  متصفح_جيكو("https://example.com") opens a real Firefox-engine
 *  GeckoView (GeckoRuntime + GeckoSession) and loads the URL;
 *  متصفح_جيكو_متخفي opens a private-mode session (real isolation,
 *  unlike the embedded web view cookies). One shared GeckoRuntime per process
 *  (GeckoView requirement); each component gets its own GeckoSession.
 *  WebExtensions install via WebExtensionController (ثبت_اضافة_جيكو,
 *  default uBlock Origin xpi from AMO) — async, result via toast.
 *  Proxy: network.proxy.* prefs in a Gecko config file, applied at
 *  runtime creation (next process start if runtime already exists).
 *  Proxy is not a VPN. MPL-2.0 library. */
public final class SahlGecko {
    private SahlGecko() {}

    /** uBlock Origin (GPL-3.0) latest signed xpi from AMO. */
    public static final String UBLOCK_ORIGIN_XPI =
            "https://addons.mozilla.org/firefox/downloads/latest/"
            + "ublock-origin/latest.xpi";

    private static GeckoRuntime runtime;
    private static boolean promptDelegateSet;

    private static void toast(Context c, String msg) {
        try {
            Toast.makeText(c, msg, Toast.LENGTH_LONG).show();
        } catch (Exception ignored) {}
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("sahl_gecko", Context.MODE_PRIVATE);
    }

    /** Gecko config file (YAML prefs) carrying the saved proxy. */
    private static File writeProxyConfig(Context c) {
        String hp = prefs(c).getString("proxy", "");
        if (hp == null || hp.isEmpty()) return null;
        String[] parts = hp.split(":", 2);
        if (parts.length != 2) return null;
        try {
            int port = Integer.parseInt(parts[1].trim());
            File f = new File(c.getFilesDir(), "sahl-gecko-config.yaml");
            try (FileWriter w = new FileWriter(f)) {
                w.write("prefs:\\n");
                w.write("  network.proxy.type: 1\\n");
                w.write("  network.proxy.http: \\"" + parts[0] + "\\"\\n");
                w.write("  network.proxy.http_port: " + port + "\\n");
                w.write("  network.proxy.ssl: \\"" + parts[0] + "\\"\\n");
                w.write("  network.proxy.ssl_port: " + port + "\\n");
                w.write("  network.proxy.socks: \\"" + parts[0] + "\\"\\n");
                w.write("  network.proxy.socks_port: " + port + "\\n");
                w.write("  network.proxy.no_proxies_on: \\"localhost\\"\\n");
            }
            return f;
        } catch (Exception e) {
            return null;
        }
    }

    private static synchronized GeckoRuntime runtime(Context c) {
        if (runtime == null) {
            Context app = c.getApplicationContext();
            File config = writeProxyConfig(app);
            if (config != null) {
                GeckoRuntimeSettings settings =
                        new GeckoRuntimeSettings.Builder()
                                .configFilePath(config.getAbsolutePath())
                                .build();
                runtime = GeckoRuntime.create(app, settings);
            } else {
                runtime = GeckoRuntime.create(app);
            }
        }
        return runtime;
    }

    private static String normalize(Object url) {
        String u = url == null ? "" : String.valueOf(url).trim();
        if (u.isEmpty()) return "about:blank";
        // تحصين زي العارض المدمج: http بيترقى https وfile مرفوض
        if (u.startsWith("http://")) return "https://" + u.substring(7);
        if (u.startsWith("file://") || u.startsWith("content://"))
            return "about:blank";
        if (!u.contains("://") && !u.startsWith("about:")
                && !u.startsWith("data:")) {
            u = "https://" + u;
        }
        return u;
    }

    private static View makeView(ViewGroup parent, Object url,
                                 boolean privateMode) {
        Context c = parent.getContext();
        GeckoSession session = privateMode
                ? new GeckoSession(new GeckoSessionSettings.Builder()
                        .usePrivateMode(true).build())
                : new GeckoSession();
        session.open(runtime(c));
        GeckoView view = new GeckoView(c);
        view.setSession(session);
        int screenH = c.getResources().getDisplayMetrics().heightPixels;
        view.setMinimumHeight((int) (screenH * 0.82f));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT);
        parent.addView(view, p);
        session.loadUri(normalize(url));
        return view;
    }

    public static View browser(ViewGroup parent, Object url) {
        return makeView(parent, url, false);
    }

    /** جلسة متخفية حقيقية: usePrivateMode بيعزل الكوكيز والتخزين. */
    public static View browserPrivate(ViewGroup parent, Object url) {
        return makeView(parent, url, true);
    }

    private static GeckoSession sessionOf(Object view) {
        return view instanceof GeckoView
            ? ((GeckoView) view).getSession() : null;
    }

    private static Context contextOf(Object view) {
        return view instanceof View ? ((View) view).getContext() : null;
    }

    public static Object load(Object view, Object url) {
        GeckoSession session = sessionOf(view);
        if (session != null) session.loadUri(normalize(url));
        return url;
    }

    public static Object back(Object view) {
        GeckoSession session = sessionOf(view);
        if (session != null) session.goBack();
        return true;
    }

    public static Object forward(Object view) {
        GeckoSession session = sessionOf(view);
        if (session != null) session.goForward();
        return true;
    }

    public static Object reload(Object view) {
        GeckoSession session = sessionOf(view);
        if (session != null) session.reload();
        return true;
    }

    /** وضع سطح مكتب جيكو: UserAgentMode الحقيقي في الجلسة. */
    public static Object setDesktop(Object view, Object on) {
        GeckoSession session = sessionOf(view);
        if (session == null) return false;
        boolean desktop = Boolean.TRUE.equals(on)
                || "صح".equals(String.valueOf(on))
                || "true".equalsIgnoreCase(String.valueOf(on));
        session.getSettings().setUserAgentMode(desktop
                ? GeckoSessionSettings.USER_AGENT_MODE_DESKTOP
                : GeckoSessionSettings.USER_AGENT_MODE_MOBILE);
        session.reload();
        return desktop;
    }

    /**
     * بروكسي جيكو "host:port": بيتحفظ وبيتكتب في ملف إعدادات
     * Gecko (network.proxy.*). لو المحرك شغال فعلاً التطبيق من
     * التشغيل الجاي للعملية وبيرجع غلط بصراحة. البروكسي مش VPN.
     */
    public static Object setProxy(Object view, Object hostPort) {
        Context c = contextOf(view);
        if (c == null) return false;
        String hp = hostPort == null ? "" : String.valueOf(hostPort).trim();
        String[] parts = hp.split(":", 2);
        boolean valid = parts.length == 2 && !parts[0].isEmpty();
        if (valid) {
            try {
                int port = Integer.parseInt(parts[1].trim());
                valid = port >= 1 && port <= 65535;
            } catch (Exception e) {
                valid = false;
            }
        }
        if (!valid) {
            toast(c, "صيغة البروكسي غلط — اكتب host:port");
            return false;
        }
        prefs(c).edit().putString("proxy", hp).apply();
        writeProxyConfig(c);
        boolean appliedNow = runtime == null;
        toast(c, appliedNow ? "اتحفظ بروكسي جيكو: " + hp
                : "اتحفظ بروكسي جيكو وهيتطبق من التشغيل الجاي: " + hp);
        return appliedNow;
    }

    private static synchronized void ensurePromptDelegate(Context c) {
        if (promptDelegateSet) return;
        promptDelegateSet = true;
        // التثبيت بيبدأ بس بنداء صريح من كود التطبيق (زر المستخدم)،
        // فالموافقة هنا على صلاحيات الإضافة المطلوبة بس، ومن غير
        // سماح بالتصفح المتخفي. الصلاحيات الاختيارية بتترفض.
        runtime(c).getWebExtensionController().setPromptDelegate(
                new WebExtensionController.PromptDelegate() {
            @Override
            public GeckoResult<WebExtension.PermissionPromptResponse>
                    onInstallPromptRequest(WebExtension extension,
                            String[] permissions, String[] origins,
                            String[] dataCollectionPermissions) {
                return GeckoResult.fromValue(
                        new WebExtension.PermissionPromptResponse(
                                true, false, false));
            }
            @Override
            public GeckoResult<AllowOrDeny> onOptionalPrompt(
                    WebExtension extension, String[] permissions,
                    String[] origins, String[] dataCollectionPermissions) {
                return GeckoResult.fromValue(AllowOrDeny.DENY);
            }
        });
    }

    /** تثبيت uBlock Origin الافتراضي من AMO (غير متزامن). */
    public static Object installExtension(Object view) {
        return installExtension(view, UBLOCK_ORIGIN_XPI);
    }

    /**
     * تثبيت WebExtension من رابط xpi موقّع عبر
     * GeckoRuntime.getWebExtensionController().install(url).
     * بيرجع صح بمعنى «بدأ التثبيت» بس؛ النتيجة الحقيقية
     * (نجاح/فشل) بتظهر في رسالة، ومش متجربة على جهاز هنا.
     */
    public static Object installExtension(Object view, Object url) {
        Context c = contextOf(view);
        if (c == null) return false;
        String xpi = url == null || String.valueOf(url).trim().isEmpty()
                ? UBLOCK_ORIGIN_XPI : String.valueOf(url).trim();
        ensurePromptDelegate(c);
        toast(c, "بيتثبت إضافة جيكو من: " + xpi);
        runtime(c).getWebExtensionController().install(xpi).accept(
                extension -> toast(c, "اتثبتت الإضافة: "
                        + (extension.metaData != null
                           ? extension.metaData.name + " "
                             + extension.metaData.version
                           : extension.id)),
                error -> toast(c, "فشل تثبيت الإضافة: "
                        + (error == null ? "خطأ غير معروف"
                                         : String.valueOf(error.getMessage()))));
        return true;
    }

    /** قائمة إضافات جيكو المثبتة (غير متزامنة، النتيجة رسالة). */
    public static Object listExtensions(Object view) {
        Context c = contextOf(view);
        if (c == null) return false;
        runtime(c).getWebExtensionController().list().accept(
                extensions -> {
                    StringBuilder sb = new StringBuilder(
                            "إضافات جيكو المثبتة: " + extensions.size());
                    for (WebExtension e : extensions) {
                        sb.append("\\n").append(e.metaData != null
                                ? e.metaData.name : e.id);
                    }
                    toast(c, sb.toString());
                },
                error -> toast(c, "مش قادر أجيب قائمة الإضافات"));
        return true;
    }
}
"""


def _extract_aar(aar_path, dest):
    """يفك AAR: classes.jar + libs/*.jar + res + assets + jni + manifest.
    حماية zip-slip. يرجع قاموس بالمسارات الموجودة فعلاً."""
    if os.path.islink(dest):
        os.unlink(dest)  # rmtree على رابط رمزي بيوقع OSError
    elif os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    dest_abs = os.path.abspath(dest)
    # حدود فك (موجة D): AAR مضغوط صغير ممكن يفك لجيجات
    # (zip bomb) فيملأ القرص أثناء البناء — عدد مدخلات وحجم
    # مفكوك إجمالي، والعد الفعلي أثناء النسخ مش إعلان الهيدر بس
    max_entries, max_total = 20000, 512 * 1024 * 1024
    total = 0
    try:
        return _extract_aar_inner(aar_path, dest, dest_abs,
                                  max_entries, max_total)
    except SahlError:
        shutil.rmtree(dest, ignore_errors=True)  # مفيش فك جزئي يفضل
        raise
    except (zipfile.BadZipFile, OSError, RuntimeError) as e:
        # AAR تالف/تعارض ملف-مجلد (a و a/b) كان كراش إنجليزي
        shutil.rmtree(dest, ignore_errors=True)
        raise SahlError(f"AAR مش سليم أو مش قابل للفك: {aar_path} ({e})")


def _extract_aar_inner(aar_path, dest, dest_abs, max_entries, max_total):
    total = 0
    with zipfile.ZipFile(aar_path) as z:
        infos = z.infolist()
        if len(infos) > max_entries:
            raise SahlError(
                f"AAR فيه مدخلات كتير قوي ({len(infos)}، الحد "
                f"{max_entries}) — مرفوض: {aar_path}")
        # رفض من إعلان الهيدر قبل كتابة أي بايت، والعد الفعلي
        # أثناء النسخ تحت دفاع تاني لو الهيدر كذاب
        declared = sum(info.file_size for info in infos
                       if not info.filename.endswith("/")
                       and not info.filename.startswith("__MACOSX"))
        if declared > max_total:
            raise SahlError(
                "حجم فك AAR عدى الحد 512MB — مرفوض "
                f"(zip bomb؟): {aar_path}")
        for info in infos:
            name = info.filename
            if name.endswith("/") or name.startswith("__MACOSX"):
                continue
            target = os.path.abspath(os.path.join(dest, name))
            if not target.startswith(dest_abs + os.sep):
                raise SahlError(f"AAR فيه مسار خطر بره مجلد الفك: {name}")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(info) as src, open(target, "wb") as out:
                while True:
                    chunk = src.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_total:
                        raise SahlError(
                            "حجم فك AAR عدى الحد 512MB — مرفوض "
                            f"(zip bomb؟): {aar_path}")
                    out.write(chunk)
    jars = []
    classes_jar = os.path.join(dest, "classes.jar")
    if os.path.isfile(classes_jar):
        jars.append(classes_jar)
    libs_dir = os.path.join(dest, "libs")
    if os.path.isdir(libs_dir):
        jars += [os.path.join(libs_dir, fn)
                 for fn in sorted(os.listdir(libs_dir))
                 if fn.endswith(".jar")]
    manifest = os.path.join(dest, "AndroidManifest.xml")
    package = None
    if os.path.isfile(manifest):
        try:
            package = parse_xml_file(manifest).get("package")
        except (ET.ParseError, ValueError, OSError):
            package = None
    def _dir(name):
        path = os.path.join(dest, name)
        return path if os.path.isdir(path) and os.listdir(path) else None
    return {"jars": jars, "res": _dir("res"), "assets": _dir("assets"),
            "jni": _dir("jni"),
            "manifest": manifest if os.path.isfile(manifest) else None,
            "package": package}


def _merge_library_manifests(lib_manifests, app_package, base_permissions):
    """دمج مانيفست أساسي من الـAARs: صلاحيات + uses-feature + queries +
    عناصر application (activity/service/receiver/provider/meta-data).
    بيرجع (permissions, top_level_xml, app_children_xml, warnings).
    حدود: خصائص application نفسها (theme/label) من المكتبة بتتجاهل،
    وtools:node/remove مش مدعومة (بتتشال)، و${applicationId} بيتبدل."""
    import xml.etree.ElementTree as ET
    ET.register_namespace("android", _ANDROID_NS)
    permissions = list(base_permissions)
    top_level, app_children, warnings = [], [], []
    seen_top, seen_child = set(), set()
    child_elems = {}  # (tag,name) -> element, for merging children of duplicates

    def clean(elem, lib_package):
        for child in list(elem.iter()):
            for attr in list(child.attrib):
                if attr.startswith(f"{{{_TOOLS_NS}}}"):
                    del child.attrib[attr]
                elif "${applicationId}" in child.attrib[attr]:
                    child.attrib[attr] = child.attrib[attr].replace(
                        "${applicationId}", app_package)
            name = child.get(f"{{{_ANDROID_NS}}}name")
            if name and lib_package and child is elem:
                if name.startswith("."):
                    child.set(f"{{{_ANDROID_NS}}}name", lib_package + name)
                elif "." not in name:
                    child.set(f"{{{_ANDROID_NS}}}name",
                              lib_package + "." + name)
        return elem

    for manifest_path, lib_package in lib_manifests:
        try:
            root = parse_xml_file(manifest_path)
        except (ET.ParseError, ValueError, OSError) as e:
            warnings.append(f"مانيفست مكتبة تالف {manifest_path}: {e}")
            continue
        for elem in root:
            tag = elem.tag.rsplit("}", 1)[-1]
            if tag in ("uses-permission", "uses-permission-sdk-23"):
                name = elem.get(f"{{{_ANDROID_NS}}}name")
                if name:
                    name = name.replace("${applicationId}", app_package)
                    if name not in permissions:
                        permissions.append(name)
            elif tag in ("permission", "uses-feature", "uses-library"):
                key = (tag, elem.get(f"{{{_ANDROID_NS}}}name"))
                if key not in seen_top:
                    seen_top.add(key)
                    top_level.append(ET.tostring(
                        clean(elem, lib_package), encoding="unicode"))
            elif tag == "queries":
                top_level.append(ET.tostring(
                    clean(elem, lib_package), encoding="unicode"))
            elif tag == "application":
                for child in elem:
                    ctag = child.tag.rsplit("}", 1)[-1]
                    if ctag not in ("activity", "activity-alias", "service",
                                    "receiver", "provider", "meta-data"):
                        continue
                    key = (ctag, child.get(f"{{{_ANDROID_NS}}}name"))
                    clean(child, lib_package)
                    if key in seen_child:
                        # Same component from another library (e.g. AndroidX
                        # InitializationProvider): merge its meta-data children
                        # instead of dropping them — dropping ProcessLifecycle
                        # meta-data crashes androidx.startup at launch.
                        existing = child_elems.get(key)
                        if existing is not None:
                            have = {(g.tag.rsplit("}",1)[-1],
                                     g.get(f"{{{_ANDROID_NS}}}name"))
                                    for g in existing}
                            for g in list(child):
                                gkey = (g.tag.rsplit("}",1)[-1],
                                        g.get(f"{{{_ANDROID_NS}}}name"))
                                if gkey not in have:
                                    existing.append(g)
                                    have.add(gkey)
                        continue
                    seen_child.add(key)
                    if ctag in ("activity", "service", "receiver") and \
                            child.get(f"{{{_ANDROID_NS}}}exported") is None \
                            and child.find("intent-filter") is not None:
                        child.set(f"{{{_ANDROID_NS}}}exported", "false")
                    child_elems[key] = child
                    app_children.append(child)
            # uses-sdk/package/خصائص application: بتتجاهل عمداً
    return permissions, "\n".join(top_level), "\n".join(
        ET.tostring(c, encoding="unicode") for c in app_children), warnings



def build_apk(source_path, out_apk, package=None, extra_java_dirs=None,
              activity_source=None, app_name_override=None, permissions_extra=None,
              fetch_deps=False, offline=False):
    """يبني APK من ملف .sahl أو مجلد مشروع (sahl.json). يرجع (apk, size, app_name).
    التبعيات المعلنة في sahl.json بتتربط فعلاً (AAR/JAR في dex/res/
    manifest/assets/jni). التنزيل بس بـ fetch_deps=True صراحة؛
    الافتراضي كاش أوفلاين وoffline=True بيمنع الشبكة حتى مع fetch."""
    started = time.time()
    target = resolve_target(source_path)
    cfg = target.config
    package = package or (cfg.package if cfg else DEFAULT_PACKAGE)
    javac, keytool, sdk = find_toolchain()
    android_jar = os.path.join(sdk, "platforms", "android-34", "android.jar")
    build_tools = os.path.join(sdk, "build-tools", "34.0.0")
    for p in (javac, android_jar, os.path.join(build_tools, "aapt2")):
        if not os.path.exists(p):
            raise SystemExit(
                f"مش لاقي أداة البناء: {p}\n"
                "ثبت JDK 17 وAndroid SDK (platform 34 + build-tools 34) "
                "أو حطهم في .toolchain جنب sahlc.py")

    program = load_program(target.entry, project_mode=target.is_project)
    strict = program.strict or bool(cfg is not None and cfg.strict_mode)
    errors = analyze(program.stmts, project_mode=target.is_project,
                     imported_stmts=program.imported_stmts, strict=strict)
    if errors:
        raise errors[0]
    source = program.sources[target.entry]
    java_code, app_name, permissions = transpile(
        source, package, base_dir=os.path.dirname(target.entry),
        filename=target.entry, project_mode=target.is_project,
        theme=cfg.theme if cfg else None, _program=program, strict=strict)
    app_name = app_name_override or (cfg.name if cfg and not program.app_name else app_name)
    for perm in normalize_permissions(cfg.permissions if cfg else []) + \
            integration_permissions(cfg.integrations if cfg else []) + \
            normalize_permissions(permissions_extra):
        if perm not in permissions:
            permissions.append(perm)
    # مكونات أندرويد متقدمة (wave4): ويدجت/رابط عميق/هدف مشاركة
    # من sahl.json + مسح الكود (رابط_عميق حرفي، عند_مشاركة)
    android_components = collect_components(
        cfg.raw if cfg else {}, program.stmts, app_name)
    for perm in android_components["permissions"]:
        if perm not in permissions:
            permissions.append(perm)

    # ---- تبعيات Maven/AAR: حل من الكاش (تنزيل بس بطلب صريح) ----
    resolved = None
    abi_filters = None
    if target.is_project:
        deps_report = load_project_deps(target.project_dir)
        if deps_report.dependencies:
            if fetch_deps and offline:
                raise SahlError("--fetch-deps و--offline عكس بعض — اختار واحد")
            resolved = resolve_dependencies(
                target.project_dir, report=deps_report,
                fetch=fetch_deps and not offline)
            for w in resolved.warnings:
                if w not in deps_report.warnings:
                    print("تحذير تبعيات:", w)
            print(f"تبعيات مربوطة: {len(resolved.artifacts)} مكتبة، "
                  f"{resolved.total_bytes / 1048576:.2f}MB قبل الحزم")
            for art in resolved.artifacts:
                print(f"  {'مباشرة' if art.direct else 'متعدية'} "
                      f"{art.coordinate} [{art.packaging}] "
                      f"{(art.size_bytes or 0) / 1024:.0f}KB")
        raw_abi = (cfg.raw or {}).get("abiFilters") if cfg else None
        if isinstance(raw_abi, list) and raw_abi:
            abi_filters = [str(a) for a in raw_abi]

    build_base = target.project_dir or REPO_ROOT
    work = os.path.join(build_base, "build", slugify(app_name))
    if os.path.isdir(work):
        shutil.rmtree(work)
    src_dir = os.path.join(work, "src")
    pkg_dir = os.path.join(src_dir, *package.split("."))
    os.makedirs(pkg_dir)
    final_source = activity_source or java_code
    has_lottie = resolved is not None and any(
        a.group == "com.airbnb.android" and a.artifact.startswith("lottie")
        and a.runtime for a in resolved.artifacts)
    if has_lottie and "SahlUI.lottie(" in final_source:
        # متحرك بيشتغل بمكتبة Lottie الحقيقية المربوطة، مش المبسطة
        final_source = final_source.replace(
            "SahlUI.lottie(", "com.sahl.deps.SahlLottie.lottie(")
        bridge_dir = os.path.join(src_dir, "com", "sahl", "deps")
        os.makedirs(bridge_dir, exist_ok=True)
        with open(os.path.join(bridge_dir, "SahlLottie.java"), "w",
                  encoding="utf-8") as f:
            f.write(LOTTIE_BRIDGE_JAVA)
        print("متحرك: مربوط بمكتبة Lottie الحقيقية (assets/lottie/*.json)")
    has_gecko = resolved is not None and any(
        a.group == "org.mozilla.geckoview" and a.runtime
        for a in resolved.artifacts)
    if "com.sahl.deps.SahlGecko." in final_source:
        if not has_gecko:
            raise SahlError(
                "«متصفح_جيكو» محتاج تبعية GeckoView مربوطة فعلاً — ضيف "
                "في sahl.json: repositories فيها "
                "\"https://maven.mozilla.org/maven2\" وdependencies فيها "
                "\"org.mozilla.geckoview:geckoview-arm64-v8a:<إصدار مثبّت>\" "
                "و\"abiFilters\": [\"arm64-v8a\"]، وبعدين "
                "python3 sahlc.py deps <project> --fetch "
                "(حوالي 94MB تنزيل — قرار حصة، مش تلقائي أبداً). "
                "البديل الخفيف: «متصفح» (WebView مدمج من غير أي زيادة).")
        bridge_dir = os.path.join(src_dir, "com", "sahl", "deps")
        os.makedirs(bridge_dir, exist_ok=True)
        with open(os.path.join(bridge_dir, "SahlGecko.java"), "w",
                  encoding="utf-8") as f:
            f.write(GECKO_BRIDGE_JAVA)
        print("متصفح_جيكو: مربوط بمحرك GeckoView الحقيقي "
              "(GeckoRuntime/GeckoSession)")
    # جسور AndroidX (CameraX/Media3/Room/WorkManager): بتُزرع بس
    # لو مستخدمة وتبعياتها مربوطة، وإلا خطأ عربي واضح قبل javac
    from .androidx_bridges import install_bridges as _install_androidx
    _install_androidx(final_source, resolved, src_dir)
    with open(os.path.join(pkg_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
        f.write(final_source)
    _widget_java, _widget_res = generated_files(android_components, package)
    for _rel, _content in _widget_java.items():
        _dest = os.path.join(src_dir, _rel)
        os.makedirs(os.path.dirname(_dest), exist_ok=True)
        with open(_dest, "w", encoding="utf-8") as f:
            f.write(_content)
    if _widget_java:
        print(f"ويدجت شاشة رئيسية: {len(_widget_java)} "
              "(AppWidgetProvider مولد + layout/info XML)")
    java_dirs = [os.path.join(REPO_ROOT, "runtime")]
    if cfg and cfg.integrations:
        # مصادر تكاملات جاهزة: integrations/android في المشروع أو جنب المترجم
        for cand in (os.path.join(target.project_dir, "integrations", "android"),
                     os.path.join(REPO_ROOT, "integrations", "android")):
            if os.path.isdir(cand) and cand not in java_dirs:
                java_dirs.append(cand)
    for extra in java_dirs + list(extra_java_dirs or []):
        for root, _dirs, files in os.walk(extra):
            for fn in files:
                if fn.endswith(".java"):
                    rel = os.path.relpath(os.path.join(root, fn), extra)
                    dest = os.path.join(src_dir, rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    shutil.copy(os.path.join(root, fn), dest)

    # ---- ناتيف (JNI/C) + إعدادات أمان مولّدة ----
    native_info = None
    project_native_libs = []
    if cfg is not None and cfg.native:
        project_native_libs, native_info = compile_native(
            target.project_dir, cfg.native,
            os.path.join(work, "native"), repo_root=REPO_ROOT)
        print(f"ناتيف: lib{cfg.native['library']}.so "
              f"({', '.join(cfg.native['abi'])}) — {native_info['compiler']}")
        gen_native = os.path.join(
            src_dir, "com", "sahl", "runtime", "SahlNative.java")
        os.makedirs(os.path.dirname(gen_native), exist_ok=True)
        with open(gen_native, "w", encoding="utf-8") as f:
            f.write(generate_native_java(
                cfg.native["library"], cfg.native.get("signatures")))
    if cfg is not None and cfg.security.get("pins"):
        gen_sec = os.path.join(
            src_dir, "com", "sahl", "runtime", "SahlSecurityConfig.java")
        os.makedirs(os.path.dirname(gen_sec), exist_ok=True)
        with open(gen_sec, "w", encoding="utf-8") as f:
            f.write(generate_security_java(cfg.security["pins"]))
        print("تثبيت شهادة: " + "، ".join(sorted(cfg.security["pins"])))
    if install_i18n_java(src_dir, cfg):
        print("ترجمات locales: " + "، ".join(
            sorted(cfg.locales["locales"]))
            + f" (الافتراضية {cfg.locales['default']})")

    res_dir = os.path.join(work, "res", "drawable")
    os.makedirs(res_dir)
    with open(os.path.join(res_dir, "ic_launcher.xml"), "w", encoding="utf-8") as f:
        f.write(ICON_XML)
    icon_ref = generate_app_icon(target.project_dir, cfg, res_dir) \
        or "@drawable/ic_launcher"
    for _rel, _content in _widget_res.items():
        _dest = os.path.join(work, "res", _rel)
        os.makedirs(os.path.dirname(_dest), exist_ok=True)
        with open(_dest, "w", encoding="utf-8") as f:
            f.write(_content)
    _w12 = android_components.get("wave12") or {}
    if _w12.get("static_shortcuts") and _w12.get("shortcuts"):
        from .wave12_android import (wave12_shortcuts_strings_xml,
                                       wave12_shortcuts_xml)
        _xml_dir = os.path.join(work, "res", "xml")
        os.makedirs(_xml_dir, exist_ok=True)
        with open(os.path.join(_xml_dir, "sahl_shortcuts.xml"), "w",
                  encoding="utf-8") as f:
            f.write(wave12_shortcuts_xml(_w12["shortcuts"], package))
        _values_dir = os.path.join(work, "res", "values")
        os.makedirs(_values_dir, exist_ok=True)
        with open(os.path.join(_values_dir,
                               "sahl_shortcuts_strings.xml"), "w",
                  encoding="utf-8") as f:
            f.write(wave12_shortcuts_strings_xml(_w12["shortcuts"]))
    # تحصين (allowBackup/cleartext) + strings.xml من locales
    write_hardening_res(os.path.join(work, "res"))
    write_i18n_res(os.path.join(work, "res"), cfg)

    # ---- فك الـAARs وتجميع أجزاء الربط ----
    compile_jars, runtime_jars = [], []
    lib_res_dirs, lib_manifests, lib_packages = [], [], []
    aar_assets, native_libs = [], []   # (full, arcname)
    if resolved is not None:
        for art in resolved.artifacts:
            if art.packaging == "aar":
                dest = os.path.join(
                    work, "deps",
                    f"{art.group}-{art.artifact}-{art.version}")
                parts = _extract_aar(art.path, dest)
                jars = parts["jars"]
                if art.runtime:
                    if parts["res"]:
                        lib_res_dirs.append((art, parts["res"]))
                    if parts["manifest"]:
                        lib_manifests.append((parts["manifest"],
                                              parts["package"]))
                    if parts["package"] and parts["package"] != package \
                            and parts["package"] not in lib_packages:
                        lib_packages.append(parts["package"])
                    if parts["assets"]:
                        for root, _d, files in os.walk(parts["assets"]):
                            for fn in sorted(files):
                                full = os.path.join(root, fn)
                                rel = os.path.relpath(full, parts["assets"])
                                aar_assets.append(
                                    (full, "assets/" + rel.replace(os.sep, "/")))
                    if parts["jni"]:
                        for abi in sorted(os.listdir(parts["jni"])):
                            if abi_filters and abi not in abi_filters:
                                continue
                            abi_dir = os.path.join(parts["jni"], abi)
                            if not os.path.isdir(abi_dir):
                                continue
                            for fn in sorted(os.listdir(abi_dir)):
                                if fn.endswith(".so"):
                                    native_libs.append(
                                        (os.path.join(abi_dir, fn),
                                         f"lib/{abi}/{fn}"))
            else:
                jars = [art.path]
            if art.compile:
                compile_jars += jars
            if art.runtime:
                runtime_jars += jars

    native_libs = project_native_libs + native_libs
    extra_top, extra_children = "", ""
    if lib_manifests:
        permissions, extra_top, extra_children, mw = \
            _merge_library_manifests(lib_manifests, package, permissions)
        for w in mw:
            print("تحذير مانيفست:", w)
    manifest = os.path.join(work, "AndroidManifest.xml")
    with open(manifest, "w", encoding="utf-8") as f:
        _children = "\n".join(
            x for x in (app_children_xml(android_components, package),
                        extra_children) if x)
        f.write(manifest_xml(
            package, app_name, permissions, icon=icon_ref,
            extra_top_level=extra_top, extra_app_children=_children,
            activity_filters=activity_filters_xml(android_components),
            adaptive=cfg.adaptive if cfg else None))

    # ---- موارد: aapt2 compile لكل res (تطبيق + مكتبات) ثم link واحد ----
    # link بيولد R.java للتطبيق ولكل باكدج مكتبة (--extra-packages)
    aapt2 = os.path.join(build_tools, "aapt2")
    compiled_res = []
    app_res_zip = os.path.join(work, "res.zip")
    _run_tool([aapt2, "compile", "--dir", os.path.join(work, "res"),
               "-o", app_res_zip])
    compiled_res.append(app_res_zip)
    for i, (art, res_path) in enumerate(lib_res_dirs):
        out_zip = os.path.join(work, f"res-lib-{i}.zip")
        _run_tool([aapt2, "compile", "--dir", res_path, "-o", out_zip])
        compiled_res.append(out_zip)
    unsigned = os.path.join(work, "unsigned.apk")
    gen_dir = os.path.join(work, "gen")
    link_cmd = [aapt2, "link", "-o", unsigned, "-I", android_jar,
                "--manifest", manifest, "--min-sdk-version", "26",
                "--target-sdk-version", "34"]
    if lib_res_dirs:
        os.makedirs(gen_dir, exist_ok=True)
        link_cmd += ["--auto-add-overlay", "--java", gen_dir]
        if lib_packages:
            link_cmd += ["--extra-packages", ":".join(lib_packages)]
    link_cmd += compiled_res
    _run_tool(link_cmd)

    classes = os.path.join(work, "classes")
    os.makedirs(classes)
    java_files = [os.path.join(root, fn)
                  for root, _d, files in os.walk(src_dir)
                  for fn in files if fn.endswith(".java")]
    if lib_res_dirs and os.path.isdir(gen_dir):
        java_files += [os.path.join(root, fn)
                       for root, _d, files in os.walk(gen_dir)
                       for fn in files if fn.endswith(".java")]
    classpath = os.pathsep.join([android_jar] + compile_jars)
    _run_tool([javac, "-encoding", "UTF-8", "-source", "8", "-target", "8",
               "-cp", classpath, "-d", classes] + java_files)

    dex_dir = os.path.join(work, "dex")
    os.makedirs(dex_dir)
    class_files = [os.path.join(root, fn)
                   for root, _d, files in os.walk(classes)
                   for fn in files if fn.endswith(".class")]
    # d8 بياخد classes التطبيق + jars المكتبات (classes.jar من الـAAR)
    _run_tool(d8_command(build_tools, javac) + ["--lib", android_jar,
               "--min-api", "26", "--output", dex_dir]
              + class_files + runtime_jars)
    dex_files = sorted(fn for fn in os.listdir(dex_dir)
                       if re.match(r"classes\d*\.dex$", fn))
    if not dex_files:
        raise SystemExit("d8 ماطلعش أي dex")
    dex_bytes = sum(os.path.getsize(os.path.join(dex_dir, fn))
                    for fn in dex_files)
    written = set()
    with zipfile.ZipFile(unsigned, "a") as z:
        # ضغط حقيقي للـdex والأصول والمكتبات native: من غيره .so بتاعة
        # GeckoView بتتخزن خام والـAPK بيعدي 200MB (اتقاس) بدل ~100MB.
        # (resources.arsc بتاعة aapt2 بره الجزء ده وبتفضل زي ما هي.)
        for fn in dex_files:
            z.write(os.path.join(dex_dir, fn), fn,
                    compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
            written.add(fn)
        # أصول المشروع تكسب أي تعارض مع أصول المكتبات
        for full, arc in _project_assets(target.project_dir, cfg) \
                + aar_assets + native_libs:
            if arc in written:
                print(f"تحذير: {arc} مكرر — اتساب الأول واتخطى التاني")
                continue
            z.write(full, arc, compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=6)
            written.add(arc)
    native_bytes = sum(os.path.getsize(full) for full, _a in native_libs)

    aligned = os.path.join(work, "aligned.apk")
    aligned = os.path.join(work, "aligned.apk")
    align_cmd = [os.path.join(build_tools, "zipalign"), "-f"]
    if native_libs:
        align_cmd.append("-p")   # محاذاة صفحات للـ.so
    _run_tool(align_cmd + ["4", unsigned, aligned])

    keystore = os.path.join(REPO_ROOT, "build", "sahl-debug.keystore")
    if not os.path.exists(keystore):
        os.makedirs(os.path.dirname(keystore), exist_ok=True)
        _run_tool([keytool, "-genkeypair", "-keystore", keystore, "-storepass", "android",
                   "-keypass", "android", "-alias", "sahl", "-keyalg", "RSA",
                   "-keysize", "2048", "-validity", "10000",
                   "-dname", "CN=Sahl, O=Mostafa, C=EG"])
    out_apk = os.path.abspath(out_apk)
    os.makedirs(os.path.dirname(out_apk) or ".", exist_ok=True)
    _run_tool([os.path.join(build_tools, "apksigner"), "sign", "--ks", keystore,
               "--ks-pass", "pass:android", "--key-pass", "pass:android",
               "--out", out_apk, aligned])
    size = os.path.getsize(out_apk)
    report = {
        "app_name": app_name, "package": package,
        "version": cfg.version if cfg else "1.0.0",
        "sahl_version": __version__, "theme": cfg.theme if cfg else "sage",
        "apk": out_apk, "apk_size_bytes": size,
        "duration_ms": int((time.time() - started) * 1000),
        "permissions": permissions,
        "integrations": list(cfg.integrations) if cfg else [],
        "dependencies": [a.to_lock_entry() for a in resolved.artifacts]
        if resolved is not None else [],
        "deps_total_bytes": resolved.total_bytes if resolved else 0,
        "dex_files": dex_files, "dex_bytes": dex_bytes,
        "native_libs_bytes": native_bytes,
        "abi_filters": abi_filters,
        "native": native_info,
        "android_components": {
            "widgets": len(android_components["widgets"]),
            "deep_links": android_components["deep_links"],
            "share_target": android_components["share"],
            "used": android_components["used"],
        },
        "certificate_pinning": sorted(
            (cfg.security.get("pins") or {}).keys()) if cfg else [],
        "counts": {
            "source_files": len(program.files),
            "source_lines": sum(s.count("\n") + 1 for s in program.sources.values()),
            "java_files": len(java_files),
            "components": len(component_functions(program.stmts)),
            "pages": sum(1 for s in walk_stmts(program.stmts) if s[0] == "page"),
            "icons": len(icon_names(program.stmts)),
        },
        "files": program.files,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    for report_path in (os.path.join(work, "build-report.json"),
                        os.path.join(build_base, "build", "reports", "build-report.json")):
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"تم بناء APK: {out_apk} ({size/1024:.0f} KB) — {app_name}")
    if resolved is not None and resolved.artifacts:
        print(f"  dex: {len(dex_files)} ملف {dex_bytes/1048576:.2f}MB | "
              f"مكتبات مربوطة: {len(resolved.artifacts)} "
              f"({resolved.total_bytes/1048576:.2f}MB AAR/JAR) | "
              f"native: {native_bytes/1048576:.2f}MB")
    return out_apk, size, app_name


_SKIP_DIRS = {"build", "dist", ".git", "__pycache__", ".toolchain"}


def _zip_tree(z, root, arc_prefix=""):
    for dirpath, dirs, files in os.walk(root):
        # موجة BD: روابط رمزية (ملف أو مجلد) ماتتحزمش — رابط لملف
        # حساس بره المشروع كان محتواه بيتسرب جوه zip التصدير
        # (نفس حماية publish في packages من موجة D)
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS
                   and not os.path.islink(os.path.join(dirpath, d))]
        for fn in files:
            if fn.endswith((".apk", ".zip", ".pyc")):
                continue
            full = os.path.join(dirpath, fn)
            if os.path.islink(full):
                continue
            z.write(full, os.path.join(arc_prefix, os.path.relpath(full, root)))


def _zip_compiler(z):
    for name in ("sahl.py", "transpiler.py", "sahlc.py"):
        p = os.path.join(REPO_ROOT, name)
        if os.path.exists(p):
            z.write(p, name)
    _zip_tree(z, os.path.join(REPO_ROOT, "sahl_lang"), "sahl_lang")
    _zip_tree(z, os.path.join(REPO_ROOT, "runtime"), "runtime")


def export_project(source_path, out_zip):
    """يصدّر مشروع كامل (أو ملف + مستورداته) مع المترجم لبناء سحابي على GitHub."""
    target = resolve_target(source_path)
    program = None
    if not target.is_project:
        # تحقق قبل فتح الـzip عشان مفيش ملف جزئي يفضل عند الرفض
        program = load_program(target.entry)
        if len(program.files) > 1:
            base = os.path.dirname(target.entry)
            for f in program.files:
                arc = os.path.relpath(f, base)
                if arc.startswith(".." + os.sep) or os.path.isabs(arc):
                    # موجة BD: مدخل «../» في zip التصدير خطر
                    # zip-slip على اللي يفكه، والبناء السحابي
                    # أصلاً مش هيلاقي الملف في مكانه
                    raise SahlError(
                        f"الملف المستورد «{f}» بره مجلد الملف "
                        f"الرئيسي — التصدير بيحزم مجلد واحد بس، "
                        f"انقل المستوردات جنب الرئيسي أو صدّر "
                        f"المشروع كله")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        if target.is_project:
            _zip_tree(z, target.project_dir)
            _zip_compiler(z)
            if not os.path.exists(os.path.join(
                    target.project_dir, ".github", "workflows", "build.yml")):
                z.writestr(".github/workflows/build.yml",
                           WORKFLOW_YML.replace("{target}", "."))
        else:
            if len(program.files) == 1:
                z.writestr("app.sahl", program.sources[target.entry])
                workflow_target = "app.sahl"
            else:
                base = os.path.dirname(target.entry)
                for f in program.files:
                    z.write(f, os.path.relpath(f, base))
                workflow_target = os.path.basename(target.entry)
            _zip_compiler(z)
            readme = os.path.join(REPO_ROOT, "README.md")
            if os.path.exists(readme):
                z.write(readme, "README.md")
            z.writestr(".github/workflows/build.yml",
                       WORKFLOW_YML.replace("{target}", workflow_target))
    print(f"تم تصدير المشروع: {out_zip} ({os.path.getsize(out_zip)/1024:.0f} KB)")
    print("ارفعه على GitHub وفعّل Actions وهيتبني APK على السحابة من موبايلك.")
    return out_zip
