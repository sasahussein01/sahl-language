"""مدير حزم سهل المحلي: publish/add من غير أي سجل شبكي.

حزمة مكتبة = ملف .sahlpkg (zip حتمي) جواه sahl-package.json
(الاسم/الإصدار/ملف الدخول وبصمة sha256 لكل ملف) وملفات .sahl.
«publish» بيحزم مجلد مكتبة أو ملف .sahl واحد، و«add» بيفك حزمة
محلية في <project>/libs/<name>/ بعد التحقق من البصمات، ويسجلها
في sahl.json تحت «packages»، والمكتبة بتستورد بعدها بـ:
    استورد "libs/<name>"
(المحمل بيحلها لملف دخول الحزمة من جذر المشروع حتى من src/).

حدود صريحة: مفيش سجل مركزي ولا تنزيل ولا حل إصدارات متعدية —
حزم محلية بس، وإضافة نفس الحزمة بتستبدل نسختها في libs/.
"""
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
import zlib

from . import __version__
from .errors import SahlError
from .lexer import tokenize
from .parser import Parser

MANIFEST_NAME = "sahl-package.json"
# حدود حزمة (موجة D): المضغوط نفسه محدود في السجل (50MB) بس
# المفكوك مكانش محدود — zip bomb بحزمة صغيرة يملأ القرص عند
# add. مكتبة سهل نصية، فالحدود دي واسعة جداً لأي مكتبة حقيقية.
MAX_PACKAGE_FILES = 2000
MAX_PACKAGE_FILE_BYTES = 20 * 1024 * 1024
MAX_PACKAGE_TOTAL_BYTES = 50 * 1024 * 1024
_SKIP_DIRS = ("build", ".git", "__pycache__", ".sahl", ".toolchain", "dist")
_NAME_RE = re.compile(r"^[\w\u0600-\u06FF][\w\u0600-\u06FF.-]*$")
_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][\w.-]+)?$")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _check_name_version(name, version):
    # موجة BD: manifest طرف تالت بأنواع غلط (رقم/قائمة) كان بيوقع
    # TypeError إنجليزي بدل خطأ عربي
    if not isinstance(name, str) or not _NAME_RE.match(name) \
            or ".." in name:
        raise SahlError(
            f"اسم حزمة غلط: «{name}» — حروف/أرقام/-/_ بس، من غير مسارات")
    if not isinstance(version, str) or not _VERSION_RE.match(version):
        raise SahlError(
            f"إصدار حزمة غلط: «{version}» — مثال: 1.0.0")


def _collect_library(path, name=None, version=None, entry=None):
    """-> (manifest dict من غير files, [(arcname, bytes)]) من مجلد/ملف."""
    path = os.path.abspath(path)
    meta = {}
    files = []
    if os.path.isfile(path):
        if not path.endswith(".sahl"):
            raise SahlError(f"الحزمة من ملف لازم تكون .sahl: {path}")
        arc = os.path.basename(path)
        files.append((arc, open(path, "rb").read()))
        meta = {"name": name or os.path.splitext(arc)[0],
                "version": version or "1.0.0", "entry": entry or arc}
    elif os.path.isdir(path):
        config_path = os.path.join(path, "sahl.json")
        if os.path.isfile(config_path):
            try:
                config = json.load(open(config_path, encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError, OSError) as e:
                raise SahlError(f"sahl.json مش JSON سليم: {e}")
            if isinstance(config, dict):
                meta = {key: config[key] for key in
                        ("name", "version", "entry", "description", "author")
                        if isinstance(config.get(key), str)}
        for dirpath, dirs, filenames in os.walk(path):
            # روابط رمزية بره المكتبة ماتتحزمش (موجة D): README.md
            # رابط لملف حساس كان هيتسرب محتواه جوه الحزمة
            dirs[:] = sorted(
                d for d in dirs if d not in _SKIP_DIRS
                and not os.path.islink(os.path.join(dirpath, d)))
            for fn in sorted(filenames):
                if fn.endswith((".sahlpkg", ".apk", ".pyc")):
                    continue
                if not (fn.endswith(".sahl") or fn in
                        ("README.md", "LICENSE", "sahl.json")):
                    continue
                full = os.path.join(dirpath, fn)
                if os.path.islink(full):
                    continue
                arc = os.path.relpath(full, path).replace(os.sep, "/")
                files.append((arc, open(full, "rb").read()))
        sahl_files = [arc for arc, _data in files if arc.endswith(".sahl")]
        if not sahl_files:
            raise SahlError(f"مفيش ملفات .sahl في {path} عشان تتحزم مكتبة")
        meta["name"] = name or meta.get("name") or os.path.basename(path)
        meta["version"] = version or meta.get("version") or "1.0.0"
        if entry:
            meta["entry"] = entry
        elif not meta.get("entry") or meta["entry"] not in sahl_files:
            for candidate in ("main.sahl", "lib.sahl",
                              meta["name"] + ".sahl", "src/main.sahl"):
                if candidate in sahl_files:
                    meta["entry"] = candidate
                    break
            else:
                if len(sahl_files) == 1:
                    meta["entry"] = sahl_files[0]
                else:
                    raise SahlError(
                        "مش عارف ملف دخول المكتبة — سمّي واحد main.sahl "
                        "أو حدده بـ --entry (الملفات: "
                        + "، ".join(sahl_files) + ")")
    else:
        raise SahlError(f"مش لاقي مكتبة: {path}")
    _check_name_version(meta["name"], meta["version"])
    arcs = [arc for arc, _data in files]
    if meta["entry"] not in arcs:
        raise SahlError(f"ملف دخول الحزمة مش موجود: {meta['entry']}")
    for arc, data in files:      # كل .sahl لازم يتحلل قبل النشر
        if arc.endswith(".sahl"):
            try:
                Parser(tokenize(data.decode("utf-8"))).parse()
            except UnicodeDecodeError:
                raise SahlError(
                    f"{arc}: الملف مش نص UTF-8 سليم — احفظه بترميز "
                    f"UTF-8 قبل النشر")
            except SahlError as e:
                raise SahlError(f"{arc}: {e.msg}", e.line)
    return meta, sorted(files)


def publish_package(path, out=None, name=None, version=None, entry=None):
    """يحزم مكتبة في .sahlpkg. يرجع (مسار الحزمة، manifest)."""
    meta, files = _collect_library(path, name=name, version=version,
                                   entry=entry)
    manifest = dict(meta)
    manifest["sahl_version"] = __version__
    manifest["files"] = [{"path": arc, "sha256": _sha256(data),
                          "size": len(data)} for arc, data in files]
    if out is None:
        out = f"{meta['name']}-{meta['version']}.sahlpkg"
    if not out.endswith(".sahlpkg"):
        out += ".sahlpkg"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for arc, data in files:
            info = zipfile.ZipInfo(arc, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data)
        info = zipfile.ZipInfo(MANIFEST_NAME, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(info, json.dumps(manifest, ensure_ascii=False,
                                     indent=2, sort_keys=True) + "\n")
    return out, manifest


def read_package(package_path):
    """يقرأ manifest حزمة ويتحقق من بصمات كل ملفاتها. يرجع manifest."""
    if not os.path.isfile(package_path):
        raise SahlError(f"الحزمة مش موجودة: {package_path}")
    try:
        zf = zipfile.ZipFile(package_path)
    except (zipfile.BadZipFile, OSError) as e:
        raise SahlError(
            f"دي مش حزمة سهل سليمة (zip بايظ): {package_path} ({e})")
    with zf:
        names = zf.namelist()
        if len(names) > MAX_PACKAGE_FILES + 1:
            raise SahlError(
                f"الحزمة فيها ملفات كتير قوي ({len(names)}، الحد "
                f"{MAX_PACKAGE_FILES}) — مرفوضة")
        if len(set(names)) != len(names):
            raise SahlError("الحزمة فيها مدخلات مكررة بنفس الاسم — مرفوضة")
        # حدود مفكوك من الهيدر قبل أي قراءة (zip bomb، موجة D)
        total = 0
        for info in zf.infolist():
            if info.file_size > MAX_PACKAGE_FILE_BYTES:
                raise SahlError(
                    f"ملف في الحزمة أكبر من الحد 20MB: {info.filename}")
            total += info.file_size
            if total > MAX_PACKAGE_TOTAL_BYTES:
                raise SahlError(
                    "حجم فك الحزمة أكبر من الحد 50MB — مرفوضة "
                    "(zip bomb؟)")
        if MANIFEST_NAME not in names:
            raise SahlError(
                f"الحزمة مفيهاش {MANIFEST_NAME} — اعملها بـ sahlc publish")
        try:
            manifest = json.loads(zf.read(MANIFEST_NAME).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError, OSError,
                RuntimeError, NotImplementedError, zipfile.BadZipFile,
                zlib.error) as e:
            raise SahlError(f"manifest الحزمة بايظ: {e}")
        if not isinstance(manifest, dict):
            raise SahlError("manifest الحزمة لازم يكون قاموس JSON")
        _check_name_version(manifest.get("name"), manifest.get("version"))
        if not isinstance(manifest.get("files"), list):
            raise SahlError("manifest الحزمة: «files» لازم تكون قائمة")
        listed = {}
        for entry in manifest.get("files") or []:
            if not isinstance(entry, dict) or \
                    not isinstance(entry.get("path"), str) or \
                    not isinstance(entry.get("sha256"), str) or \
                    ("size" in entry and (isinstance(entry["size"], bool)
                     or not isinstance(entry["size"], int)
                     or entry["size"] < 0)):
                raise SahlError(
                    "manifest الحزمة: كل ملف محتاج path/sha256 نصيين "
                    "وsize رقم صحيح غير سالب لو موجود")
            if entry["path"] in listed:
                raise SahlError(
                    f"ملف مكرر في manifest الحزمة: {entry['path']}")
            listed[entry["path"]] = entry
        if not isinstance(manifest.get("entry"), str):
            raise SahlError("manifest الحزمة: «entry» لازم يكون نص")
        if manifest.get("entry") not in listed:
            raise SahlError("ملف دخول الحزمة مش في قائمة ملفاتها")
        # ملف ومجلد بنفس البادئة («a» و«a/b») كان بيوقع الفك
        # بـOSError إنجليزي في نص الاستخراج (موجة BD)
        arcs_sorted = sorted(a for a in listed if isinstance(a, str))
        for i, arc in enumerate(arcs_sorted):
            if i + 1 < len(arcs_sorted) and \
                    arcs_sorted[i + 1].startswith(arc + "/"):
                raise SahlError(
                    f"مسارات متعارضة في الحزمة: «{arc}» ملف ومجلد "
                    f"في نفس الوقت")
        for arc in listed:
            if arc not in names:
                raise SahlError(f"ملف مسجل في manifest ومش في الحزمة: {arc}")
            # مسار خطر بأي صيغة: مطلق/ويندوز/هروب (موجة D —
            # backslash كان بيعدي ويفك بره على ويندوز)
            parts = arc.split("/")
            if "\\" in arc or arc.startswith("/") or \
                    any(part in ("", ".", "..") for part in parts) or \
                    re.match(r"^[A-Za-z]:", arc) or "\x00" in arc:
                raise SahlError(f"مسار خطر أو غير مطبع في الحزمة: {arc}")
        for arc in names:
            if arc == MANIFEST_NAME:
                continue
            if arc not in listed:
                raise SahlError(f"ملف في الحزمة مش مسجل في manifest: {arc}")
            try:
                data = zf.read(arc)
            except (OSError, RuntimeError, NotImplementedError,
                    zipfile.BadZipFile, zlib.error) as e:
                raise SahlError(f"ملف تالف في الحزمة {arc}: {e}")
            declared = listed[arc].get("size")
            if declared is not None and declared != len(data):
                raise SahlError(
                    f"حجم ملف في الحزمة مش مطابق للـmanifest: {arc}")
            if _sha256(data) != listed[arc].get("sha256"):
                raise SahlError(
                    f"بصمة ملف في الحزمة مش مطابقة (اتعدل بعد النشر؟): {arc}")
    return manifest


def add_package(package_path, project="."):
    """يفك حزمة محلية في <project>/libs/<name>/ ويسجلها في sahl.json.

    يرجع dict فيه name/version/dir/import_line. إضافة نسخة جديدة
    من نفس الحزمة بتستبدل القديمة بالكامل.
    """
    manifest = read_package(package_path)
    project = os.path.abspath(project)
    if not os.path.isdir(project):
        raise SahlError(f"مجلد المشروع مش موجود: {project}")
    # تحقق من sahl.json قبل لمس libs: config تالف كان بيخلي
    # الحزمة تتفك وبعدين العملية تفشل بنص حالة
    config_path = os.path.join(project, "sahl.json")
    config = None
    if os.path.isfile(config_path):
        try:
            with open(config_path, encoding="utf-8") as f:
                config = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError) as e:
            raise SahlError(f"sahl.json مش JSON سليم: {e}")
        if not isinstance(config, dict):
            raise SahlError("sahl.json لازم يكون قاموس JSON")
    libs_dir = os.path.join(project, "libs")
    if os.path.islink(libs_dir):
        os.unlink(libs_dir)
    os.makedirs(libs_dir, exist_ok=True)
    dest = os.path.join(libs_dir, manifest["name"])
    # فك مرحلي: النسخة القديمة تفضل سليمة لو الفك وقع في النص
    staging = tempfile.mkdtemp(prefix=".sahlpkg-", dir=libs_dir)
    try:
        with zipfile.ZipFile(package_path) as zf:
            for entry in manifest["files"]:
                arc = entry["path"]
                target = os.path.normpath(os.path.join(staging, arc))
                if not target.startswith(
                        os.path.abspath(staging) + os.sep):
                    raise SahlError(f"مسار خطر في الحزمة: {arc}")
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "wb") as f:
                    f.write(zf.read(arc))
            with open(os.path.join(staging, MANIFEST_NAME), "wb") as f:
                f.write(zf.read(MANIFEST_NAME))
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    if os.path.islink(dest) or os.path.isfile(dest):
        os.unlink(dest)
    elif os.path.isdir(dest):
        shutil.rmtree(dest)
    os.rename(staging, dest)
    import_line = f'استورد "libs/{manifest["name"]}"'
    if config is not None:
        packages = config.get("packages")
        if not isinstance(packages, dict):
            packages = {}
        packages[manifest["name"]] = {
            "version": manifest["version"],
            "entry": f"libs/{manifest['name']}/{manifest['entry']}",
            "source": os.path.basename(package_path),
        }
        config["packages"] = packages
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return {"name": manifest["name"], "version": manifest["version"],
            "dir": dest, "entry": manifest["entry"],
            "import_line": import_line, "manifest": manifest}
