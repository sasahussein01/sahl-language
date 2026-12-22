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
import zipfile
from dataclasses import dataclass, field

from . import __version__
from .ast_utils import (app_name_of, component_functions, icon_names,
                        walk_stmts)
from .codegen import PERMISSION_MAP, transpile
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
    raw: dict = field(default_factory=dict)

    def to_dict(self):
        return {"name": self.name, "package": self.package, "entry": self.entry,
                "version": self.version, "permissions": list(self.permissions),
                "theme": self.theme, "hot_reload": dict(self.hot_reload),
                "integrations": list(self.integrations),
                "icon": self.icon, "assets": self.assets}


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
    return cfg


# صلاحيات كل تكامل معروف (integrations/BUILTINS.md لو موجود بيكمل عليها)
INTEGRATION_PERMISSIONS = {
    "http": ["android.permission.INTERNET"],
    "api": ["android.permission.INTERNET"],
    "شبكة": ["android.permission.INTERNET"],
    "اجلب_رابط": ["android.permission.INTERNET"],
    "weather": ["android.permission.INTERNET"],
    "طقس": ["android.permission.INTERNET"],
    "location": ["android.permission.ACCESS_FINE_LOCATION"],
    "موقع": ["android.permission.ACCESS_FINE_LOCATION"],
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

    @property
    def app_name(self):
        return app_name_of(self.stmts)


class _Loader:
    def __init__(self, project_mode=False):
        self.project_mode = project_mode
        self.visited = {}       # abspath -> stmts
        self.stack = []
        self.files = []
        self.imported_stmts = []
        self.sources = {}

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
            raise SahlError(e.msg, e.line, filename=os.path.basename(name))
        self.sources[name] = source
        if name not in self.files:
            self.files.append(name)
        merged = []
        for stmt in stmts:
            if stmt[0] == "import" and not is_stdlib_module(stmt[1]):
                if not is_file_import(stmt[1]):
                    merged.append(stmt)  # الفحص الدلالي هيبلغ عن الاستيراد المجهول
                    continue
                target = os.path.normpath(os.path.join(base_dir, stmt[1]))
                if not os.path.isfile(target):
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
                         sources=loader.sources)


def load_source_program(source, base_dir=None, name="<source>", project_mode=False):
    loader = _Loader(project_mode=project_mode)
    stmts = loader.load_source(source, base_dir, name)
    return MergedProgram(stmts=stmts, files=loader.files, entry=name,
                         imported_stmts=loader.imported_stmts,
                         sources=loader.sources)


def check_target(path):
    """فحص دلالي لملف/مشروع؛ يرجع (Target, MergedProgram, [errors])."""
    target = resolve_target(path)
    program = load_program(target.entry, project_mode=target.is_project)
    errors = analyze(program.stmts, project_mode=target.is_project,
                     imported_stmts=program.imported_stmts)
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


def slugify(name, fallback="sahl-app"):
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return slug or fallback


def normalize_permissions(permissions):
    out = []
    for perm in permissions or []:
        mapped = PERMISSION_MAP.get(perm, perm)
        if mapped not in out:
            out.append(mapped)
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


def manifest_xml(package, app_name, permissions, activity=".MainActivity",
                 icon="@drawable/ic_launcher"):
    perms = "\n".join(
        f'    <uses-permission android:name="{p}" />' for p in permissions)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{package}">
{perms}
    <application
        android:label="{app_name}"
        android:icon="{icon}"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.Light.NoActionBar">
        <activity android:name="{activity}" android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
        <receiver android:name="com.sahl.runtime.SahlMedia$NotifyReceiver"
            android:exported="false" />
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
        path = os.path.join(project_dir, icon_cfg)
        if os.path.isfile(path):
            img = Image.open(path).convert("RGBA").resize((size, size))
    if img is None:
        spec = icon_cfg if isinstance(icon_cfg, dict) else {}
        grad = spec.get("gradient") or ["#0F766E", "#F59E0B"]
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
    out = []
    if os.path.isdir(base):
        for root, _dirs, files in os.walk(base):
            for fn in sorted(files):
                if fn.lower().endswith((".md", ".svg")):
                    continue
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, base)
                out.append((full, "assets/" + rel.replace(os.sep, "/")))
    return out



def build_apk(source_path, out_apk, package=None, extra_java_dirs=None,
              activity_source=None, app_name_override=None, permissions_extra=None):
    """يبني APK من ملف .sahl أو مجلد مشروع (sahl.json). يرجع (apk, size, app_name)."""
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
    errors = analyze(program.stmts, project_mode=target.is_project,
                     imported_stmts=program.imported_stmts)
    if errors:
        raise errors[0]
    source = program.sources[target.entry]
    java_code, app_name, permissions = transpile(
        source, package, base_dir=os.path.dirname(target.entry),
        filename=target.entry, project_mode=target.is_project,
        theme=cfg.theme if cfg else None, _program=program)
    app_name = app_name_override or (cfg.name if cfg and not program.app_name else app_name)
    for perm in normalize_permissions(cfg.permissions if cfg else []) + \
            integration_permissions(cfg.integrations if cfg else []) + \
            normalize_permissions(permissions_extra):
        if perm not in permissions:
            permissions.append(perm)

    build_base = target.project_dir or REPO_ROOT
    work = os.path.join(build_base, "build", slugify(app_name))
    if os.path.isdir(work):
        shutil.rmtree(work)
    src_dir = os.path.join(work, "src")
    pkg_dir = os.path.join(src_dir, *package.split("."))
    os.makedirs(pkg_dir)
    with open(os.path.join(pkg_dir, "MainActivity.java"), "w", encoding="utf-8") as f:
        f.write(activity_source or java_code)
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

    res_dir = os.path.join(work, "res", "drawable")
    os.makedirs(res_dir)
    with open(os.path.join(res_dir, "ic_launcher.xml"), "w", encoding="utf-8") as f:
        f.write(ICON_XML)
    icon_ref = generate_app_icon(target.project_dir, cfg, res_dir) \
        or "@drawable/ic_launcher"
    manifest = os.path.join(work, "AndroidManifest.xml")
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(manifest_xml(package, app_name, permissions, icon=icon_ref))

    classes = os.path.join(work, "classes")
    os.makedirs(classes)
    java_files = [os.path.join(root, fn)
                  for root, _d, files in os.walk(src_dir)
                  for fn in files if fn.endswith(".java")]
    _run_tool([javac, "-encoding", "UTF-8", "-source", "8", "-target", "8",
               "-cp", android_jar, "-d", classes] + java_files)

    dex_dir = os.path.join(work, "dex")
    os.makedirs(dex_dir)
    class_files = [os.path.join(root, fn)
                   for root, _d, files in os.walk(classes)
                   for fn in files if fn.endswith(".class")]
    _run_tool([os.path.join(build_tools, "d8"), "--lib", android_jar,
               "--min-api", "26", "--output", dex_dir] + class_files)

    compiled = os.path.join(work, "res.zip")
    _run_tool([os.path.join(build_tools, "aapt2"), "compile", "--dir",
               os.path.join(work, "res"), "-o", compiled])
    unsigned = os.path.join(work, "unsigned.apk")
    _run_tool([os.path.join(build_tools, "aapt2"), "link", "-o", unsigned,
               "-I", android_jar, "--manifest", manifest,
               "--min-sdk-version", "26", "--target-sdk-version", "34", compiled])
    with zipfile.ZipFile(unsigned, "a") as z:
        z.write(os.path.join(dex_dir, "classes.dex"), "classes.dex")
        for full, arc in _project_assets(target.project_dir, cfg):
            z.write(full, arc)

    aligned = os.path.join(work, "aligned.apk")
    _run_tool([os.path.join(build_tools, "zipalign"), "-f", "4", unsigned, aligned])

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
    return out_apk, size, app_name


_SKIP_DIRS = {"build", "dist", ".git", "__pycache__", ".toolchain"}


def _zip_tree(z, root, arc_prefix=""):
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS]
        for fn in files:
            if fn.endswith((".apk", ".zip", ".pyc")):
                continue
            full = os.path.join(dirpath, fn)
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
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        if target.is_project:
            _zip_tree(z, target.project_dir)
            _zip_compiler(z)
            if not os.path.exists(os.path.join(
                    target.project_dir, ".github", "workflows", "build.yml")):
                z.writestr(".github/workflows/build.yml",
                           WORKFLOW_YML.replace("{target}", "."))
        else:
            program = load_program(target.entry)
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
