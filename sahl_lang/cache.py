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
"""
import hashlib
import json
import os
import time

from . import __version__
from .tools import iter_sahl_files

CACHE_DIR_NAME = ".sahl-cache"
CACHE_FILE = "cache.json"


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_sources(paths):
    """{مسار مطلق: بصمة} — الملف الناقص بصمته None (يعتبر تغيير)."""
    out = {}
    for path in paths:
        ap = os.path.abspath(path)
        out[ap] = hash_file(ap) if os.path.isfile(ap) else None
    return out


def target_sources(target):
    """ملفات مصدر هدف (ملف .sahl أو مجلد مشروع) اللي الكاش بيراقبها."""
    if os.path.isfile(target):
        return [os.path.abspath(target)]
    files = iter_sahl_files(target)
    config = os.path.join(target, "sahl.json")
    if os.path.isfile(config):
        files.append(os.path.abspath(config))
    return sorted(files)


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

    def __init__(self, target, cache_dir=None):
        self.target = target
        self.dir = cache_dir_for(target, cache_dir)
        self.path = os.path.join(self.dir, CACHE_FILE)
        self.data = self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("steps"), dict):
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
        sources = target_sources(self.target) if sources is None else sources
        current = hash_sources(sources)
        record = self.data["steps"].get(step)
        if not record:
            return {"fresh": False, "changed": sorted(current),
                    "added": [], "removed": [],
                    "reason": "مفيش تسجيل سابق للخطوة دي"}
        if self.data.get("version") != __version__:
            return {"fresh": False, "changed": sorted(current),
                    "added": [], "removed": [],
                    "reason": f"إصدار المترجم اتغير ({self.data.get('version')} "
                              f"-> {__version__})"}
        if record.get("key", "") != key:
            return {"fresh": False, "changed": sorted(current),
                    "added": [], "removed": [],
                    "reason": "مفتاح الخطوة اتغير (مخرج/حزمة مختلفة)"}
        old = record.get("sources") or {}
        changed = sorted(p for p in current
                         if p in old and current[p] != old[p])
        added = sorted(p for p in current if p not in old)
        removed = sorted(p for p in old if p not in current)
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
                    "removed": removed, "reason": "، ".join(parts)}
        if missing:
            return {"fresh": False, "changed": [], "added": [],
                    "removed": [],
                    "reason": f"المخرج مش موجود: {missing[0]}"}
        return {"fresh": True, "changed": [], "added": [], "removed": [],
                "reason": f"{len(current)} ملف مصدر من غير تغيير"}

    def record(self, step, key="", sources=None, outputs=()):
        """تسجيل خطوة نجحت ببصمات مصادرها الحالية."""
        sources = target_sources(self.target) if sources is None else sources
        self.data["version"] = __version__
        self.data["steps"][step] = {
            "key": key,
            "sources": hash_sources(sources),
            "outputs": [os.path.abspath(o) for o in outputs],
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


def format_plan(step, plan):
    """سطر تقرير عربي لقرار الكاش."""
    names = {"check": "الفحص", "build": "البناء"}
    label = names.get(step, step)
    if plan["fresh"]:
        return f"كاش تزايدي: تخطي {label} — {plan['reason']}"
    return f"كاش تزايدي: تنفيذ {label} — {plan['reason']}"
