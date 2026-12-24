"""كاش بناء تزايدي (incremental): بصمات مصادر وتخطي خطوات ثابتة.

    python3 sahlc.py check myapp --incremental
    python3 sahlc.py build myapp -o app.apk --incremental

الفكرة: كل خطوة (check/build) بتتسجل في .sahl-cache/cache.json
مع بصمة SHA-256 لكل ملف مصدر دخل فيها + إصدار المترجم + مفتاح
إضافي (اسم المخرج/الحزمة). لو البصمات زي ما هي والمخرجات لسه
موجودة، الخطوة بتتخطى ويتقال كده صراحة في التقرير. أي تغيير
في ملف أو حذف مخرج أو اختلاف إصدار = إعادة تنفيذ كاملة للخطوة.
الكاش ده تخطي آمن على مستوى الخطوة كلها، مش تجميع جزئي لملفات
منفردة (codegen/dex بيشتغلوا على البرنامج المدمج كله).

تحسين wave1.1 (قياساته في docs/wave11-tools.md):
- مسار سريع بالـstat: التسجيل بيحفظ {sha256, size, mtime_ns} لكل
  مصدر، ولو الحجم وmtime_ns زي ما هما البصمة بتتاخد من التسجيل
  من غير قراءة الملف أصلاً (زي make/ninja). لو الـstat اتغير
  الملف بيتهشّم فعلاً، فـ«لمس» الملف من غير تغيير محتوى لسه
  fresh. المقايضة الصريحة: تغيير محتوى بنفس الحجم ونفس mtime_ns
  بالضبط (عبث مقصود أو نظام ملفات خشن) مش هيتلقط في المسار
  السريع — ``strict_hash=True`` أو ``SAHL_CACHE_STRICT=1`` بيهشّم
  كل ملف كل مرة زي قبل كده.
- بصمات بتتمزج (memo) جوه العملية بمفتاح (مسار، حجم، mtime_ns)،
  فـplan وبعدها record في نفس التشغيلة مش بيقروا الملفات مرتين.
- مفيش تسجيل/مفتاح أو إصدار مختلف = قرار فوري من غير تهشيم أي ملف.
- التسجيلات القديمة ({مسار: بصمة نصية}) لسه بتتقرا وبتشتغل؛
  أول record جديد بيكتب الصيغة الجديدة.
"""
import hashlib
import json
import os
import time

from . import __version__
from .tools import iter_sahl_files

CACHE_DIR_NAME = ".sahl-cache"
CACHE_FILE = "cache.json"


_HASH_MEMO = {}


def hash_file(path, memo=True):
    """بصمة ملف، مموّزة جوه العملية بمفتاح (مسار، حجم، mtime_ns).

    ``memo=False`` بيقرا الملف فعلاً وبيحدّث الممو — ده مسار
    strict_hash، عشان الممو نفسه مفتاحه stat فممكن يخفي تغيير
    بنفس الحجم وmtime_ns حصل جوه نفس العملية.
    """
    ap = os.path.abspath(path)
    try:
        st = os.stat(ap)
        key = (ap, st.st_size, st.st_mtime_ns)
    except OSError:
        key = None
    if memo and key is not None and key in _HASH_MEMO:
        return _HASH_MEMO[key]
    h = hashlib.sha256()
    with open(ap, "rb") as f:
        for chunk in iter(lambda: f.read(262144), b""):
            h.update(chunk)
    digest = h.hexdigest()
    if key is not None:
        if len(_HASH_MEMO) > 8192:      # حد بسيط لذاكرة العملية
            _HASH_MEMO.clear()
        _HASH_MEMO[key] = digest
    return digest


def _source_entry(path):
    """{sha256, size, mtime_ns} لملف، أو None لو مش موجود."""
    ap = os.path.abspath(path)
    try:
        st = os.stat(ap)
    except OSError:
        return None
    return {"sha256": hash_file(ap), "size": st.st_size,
            "mtime_ns": st.st_mtime_ns}


def _entry_sha(entry):
    """بصمة من تسجيل جديد (dict) أو قديم (نص) أو None."""
    if isinstance(entry, dict):
        return entry.get("sha256")
    return entry


def hash_sources(paths):
    """{مسار مطلق: بصمة} — الملف الناقص بصمته None (يعتبر تغيير)."""
    out = {}
    for path in paths:
        ap = os.path.abspath(path)
        out[ap] = hash_file(ap) if os.path.isfile(ap) else None
    return out


_BUILD_INPUT_DIRS = ("assets", "config", "design", "libs", "native",
                     "src", "tests")
_BUILD_INPUT_FILES = ("sahl.json", "sahl.lock.json")
_SKIP_INPUT_DIRS = ("build", ".git", "__pycache__", ".sahl-cache",
                    ".toolchain", ".sahl")


def target_sources(target, step=None):
    """ملفات مصدر هدف اللي الكاش بيراقبها حسب الخطوة (موجة 17).

    check: ملفات .sahl + sahl.json بس (الأصول مبتأثرش على الفحص).
    build (وأي خطوة تانية): كل مدخلات البناء الحقيقية — .sahl في
    كل المشروع + assets/config/design/libs/native + sahl.json
    والقفل. قبل موجة 17 تغيير صورة أو خط أو مكتبة محلية ماكانش
    بيبطل كاش البناء، فالـAPK القديم كان بيتسلم على إنه جديد.
    """
    if os.path.isfile(target):
        return [os.path.abspath(target)]
    files = iter_sahl_files(target)
    config = os.path.join(target, "sahl.json")
    if os.path.isfile(config):
        files.append(os.path.abspath(config))
    if step == "check":
        return sorted(set(files))
    root = os.path.abspath(target)
    for name in _BUILD_INPUT_FILES:
        path = os.path.join(root, name)
        if os.path.isfile(path):
            files.append(path)
    for dirname in _BUILD_INPUT_DIRS:
        base = os.path.join(root, dirname)
        if not os.path.isdir(base):
            continue
        for dirpath, dirs, filenames in os.walk(base):
            dirs[:] = sorted(d for d in dirs
                             if d not in _SKIP_INPUT_DIRS)
            for fn in sorted(filenames):
                files.append(os.path.join(dirpath, fn))
    return sorted(set(files))


def compiler_fingerprint():
    """بصمة مصادر المترجم والرن تايم نفسه (موجة D).

    الكاش كان بيكتفي برقم الإصدار، فتغيير codegen/runtime من
    غير رفع إصدار (تطوير/موجات على نفس الرقم) كان بيخلي
    --incremental يتخطى بناء بمترجم مختلف ويسلم APK قديم.
    البصمة من stat بس (مسار/حجم/mtime_ns لكل .py في sahl_lang
    و.java في runtime) — رخيصة، ونفس مقايضة المسار السريع
    الموثقة فوق: عبث بنفس الحجم وmtime بالضبط مش هيتلقط."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    h = hashlib.sha256()
    for sub, ext in (("sahl_lang", ".py"), ("runtime", ".java")):
        base = os.path.join(root, sub)
        for dirpath, dirs, filenames in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for fn in sorted(filenames):
                if not fn.endswith(ext):
                    continue
                path = os.path.join(dirpath, fn)
                try:
                    st = os.stat(path)
                except OSError:
                    continue
                h.update(os.path.relpath(path, root).encode("utf-8"))
                h.update(f":{st.st_size}:{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


def cache_dir_for(target, cache_dir=None):
    if cache_dir:
        return cache_dir
    env = os.environ.get("SAHL_CACHE_DIR")
    if env:
        return env
    base = target if os.path.isdir(target) else os.path.dirname(
        os.path.abspath(target))
    return os.path.join(base, CACHE_DIR_NAME)


class BuildCache:
    """مانيفست خطوات: {step: {key, sources, outputs, recorded_at}}."""

    def __init__(self, target, cache_dir=None, strict_hash=None):
        self.strict_hash = (os.environ.get("SAHL_CACHE_STRICT") == "1"
                            if strict_hash is None else strict_hash)
        self.target = target
        self.dir = cache_dir_for(target, cache_dir)
        self.path = os.path.join(self.dir, CACHE_FILE)
        self.data = self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("steps"), dict):
                # تنقية أنواع (موجة BL): كاش طرف تالت بأنواع غلط
                # (خطوة نص، recorded_at نص، outputs نص) كان بيوقع
                # status/prune/plan بـAttributeError/TypeError
                steps = {}
                for name, record in data["steps"].items():
                    if not isinstance(record, dict):
                        continue
                    record = dict(record)
                    if not isinstance(record.get("recorded_at"),
                                      (int, float)) or isinstance(
                            record.get("recorded_at"), bool):
                        record["recorded_at"] = 0
                    if not isinstance(record.get("outputs"), list):
                        record["outputs"] = []
                    record["outputs"] = [o for o in record["outputs"]
                                         if isinstance(o, str)]
                    if not isinstance(record.get("sources"), dict):
                        record["sources"] = {}
                    if not isinstance(record.get("output_entries"), dict):
                        record["output_entries"] = {}
                    steps[name] = record
                data["steps"] = steps
                return data
        except (OSError, ValueError):
            pass  # كاش تالف/مش موجود = بداية نظيفة، مش خطأ
        return {"version": __version__, "steps": {}}

    def _save(self):
        os.makedirs(self.dir, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def plan(self, step, key="", sources=None, outputs=()):
        """قرار التخطي: {fresh, changed, added, removed, reason}.

        fresh=True بس لو: الخطوة متسجلة، نفس المفتاح وإصدار
        المترجم، كل المصادر بنفس البصمة، وكل المخرجات موجودة.
        """
        sources = target_sources(self.target, step) if sources is None else sources
        paths = [os.path.abspath(p) for p in sources]
        record = self.data["steps"].get(step)
        # قرارات فورية من غير تهشيم أي ملف
        if not record:
            return {"fresh": False, "changed": sorted(paths),
                    "added": [], "removed": [],
                    "code": "no_record", "reason": "مفيش تسجيل سابق للخطوة دي"}
        if self.data.get("version") != __version__:
            return {"fresh": False, "changed": sorted(paths),
                    "added": [], "removed": [],
                    "code": "version_changed",
                    "reason": f"إصدار المترجم اتغير ({self.data.get('version')} "
                              f"-> {__version__})"}
        if record.get("key", "") != key:
            return {"fresh": False, "changed": sorted(paths),
                    "added": [], "removed": [],
                    "code": "key_changed",
                    "reason": "مفتاح الخطوة اتغير (مخرج/حزمة مختلفة)"}
        if record.get("compiler_fingerprint") != compiler_fingerprint():
            return {"fresh": False, "changed": sorted(paths),
                    "added": [], "removed": [],
                    "code": "compiler_changed",
                    "reason": "مصادر المترجم/الرن تايم اتغيرت من آخر "
                              "تسجيل (حتى لو رقم الإصدار ثابت)"}
        old = record.get("sources") or {}
        changed, added = [], []
        for path in paths:
            if path not in old:
                added.append(path)
                continue
            entry = old[path]
            try:
                st = os.stat(path)
            except OSError:
                changed.append(path)        # اتمسح: تغيير أكيد
                continue
            # مسار سريع: نفس الحجم وmtime_ns = نفس البصمة المسجلة
            if not self.strict_hash and isinstance(entry, dict) and \
                    entry.get("size") == st.st_size and \
                    entry.get("mtime_ns") == st.st_mtime_ns and \
                    entry.get("sha256"):
                continue
            if hash_file(path, memo=not self.strict_hash) != _entry_sha(entry):
                changed.append(path)
        removed = sorted(p for p in old if p not in set(paths))
        changed, added = sorted(changed), sorted(added)
        missing = [o for o in outputs if not os.path.isfile(o)]
        if changed or added or removed:
            parts = []
            if changed:
                parts.append(f"{len(changed)} ملف اتغير")
            if added:
                parts.append(f"{len(added)} ملف جديد")
            if removed:
                parts.append(f"{len(removed)} ملف اتشال")
            return {"fresh": False, "changed": changed, "added": added,
                    "removed": removed, "code": "sources_changed",
                    "reason": "، ".join(parts)}
        if missing:
            return {"fresh": False, "changed": [], "added": [],
                    "removed": [], "code": "output_missing",
                    "reason": f"المخرج مش موجود: {missing[0]}"}
        # سلامة المخرج نفسه (موجة 17): APK اتعدل/اتقطع بعد البناء
        # ميتسلمش على إنه طازج لمجرد إنه موجود
        recorded_outputs = record.get("output_entries") or {}
        for out in outputs:
            entry = recorded_outputs.get(os.path.abspath(out))
            if not isinstance(entry, dict) or not entry.get("sha256"):
                continue            # تسجيل قديم: الوجود بس هو المتاح
            try:
                st = os.stat(out)
            except OSError:
                continue
            if not self.strict_hash and entry.get("size") == st.st_size \
                    and entry.get("mtime_ns") == st.st_mtime_ns:
                continue
            if hash_file(out, memo=not self.strict_hash) != entry["sha256"]:
                return {"fresh": False, "changed": [], "added": [],
                        "removed": [], "code": "output_changed",
                        "reason": f"المخرج اتغير بعد آخر بناء: {out}"}
        return {"fresh": True, "changed": [], "added": [], "removed": [],
                "code": "fresh",
                "reason": f"{len(paths)} ملف مصدر من غير تغيير"}

    def record(self, step, key="", sources=None, outputs=()):
        """تسجيل خطوة نجحت ببصمات مصادرها الحالية."""
        sources = target_sources(self.target, step) if sources is None else sources
        self.data["version"] = __version__
        self.data["steps"][step] = {
            "key": key,
            "compiler_fingerprint": compiler_fingerprint(),
            "sources": {os.path.abspath(p): _source_entry(p)
                        for p in sources},
            "outputs": [os.path.abspath(o) for o in outputs],
            "output_entries": {os.path.abspath(o): _source_entry(o)
                               for o in outputs},
            "recorded_at": int(time.time()),
        }
        self._save()
        return self.data["steps"][step]

    def invalidate(self, step=None):
        """مسح تسجيل خطوة (أو الكل) — التنفيذ الجاي هيبقى كامل."""
        if step is None:
            self.data["steps"] = {}
        else:
            self.data["steps"].pop(step, None)
        self._save()

    def status(self):
        """حالة الكاش للعرض/JSON: خطوات وأعمار ومصادر ومخرجات."""
        now = int(time.time())
        steps = []
        for name in sorted(self.data.get("steps") or {}):
            record = self.data["steps"][name] or {}
            recorded = record.get("recorded_at") or 0
            steps.append({
                "step": name, "key": record.get("key", ""),
                "sources": len(record.get("sources") or {}),
                "outputs": record.get("outputs") or [],
                "recorded_at": recorded,
                "age_seconds": max(0, now - recorded) if recorded else None,
            })
        size = os.path.getsize(self.path) if os.path.isfile(self.path) else 0
        return {"ok": True, "command": "cache status",
                "cache_dir": self.dir, "cache_file": self.path,
                "bytes": size, "version": self.data.get("version"),
                "compiler_version": __version__,
                "strict_hash": self.strict_hash, "steps": steps}

    def prune(self, max_age_days=None, now=None):
        """يشيل تسجيلات أقدم من max_age_days (أو مخرجاتها اختفت).

        يرجع أسماء الخطوات اللي اتشالت. من غير max_age_days بيشيل
        بس الخطوات اللي كل مخرجاتها المسجلة مش موجودة.
        """
        now = int(time.time()) if now is None else now
        removed = []
        for name in list(self.data.get("steps") or {}):
            record = self.data["steps"][name] or {}
            recorded = record.get("recorded_at") or 0
            too_old = max_age_days is not None and recorded and \
                now - recorded > max_age_days * 86400
            outputs = record.get("outputs") or []
            outputs_gone = bool(outputs) and not any(
                os.path.isfile(o) for o in outputs)
            if too_old or outputs_gone:
                removed.append(name)
                del self.data["steps"][name]
        if removed:
            self._save()
        return sorted(removed)


def format_plan(step, plan):
    """سطر تقرير عربي لقرار الكاش."""
    names = {"check": "الفحص", "build": "البناء"}
    label = names.get(step, step)
    if plan["fresh"]:
        return f"كاش تزايدي: تخطي {label} — {plan['reason']}"
    return f"كاش تزايدي: تنفيذ {label} — {plan['reason']}"
