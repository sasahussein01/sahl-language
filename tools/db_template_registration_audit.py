#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تسجيل قوالب موجة DB في السقالة: الستة عشر قالب
فواكه استوائية (papayaorchard..soursopgrove) مسجلة في `TEMPLATES`
و`_VARIANTS` في `sahl_lang/scaffolder.py` فوق الـ400 القديمة
(416 كلها)، والـvariant بتاع كل قالب مطابق لقالبِه على القرص:
العنوان والسمة والصلاحيات من `sahl.json`، ومفاتيح التخزين
وحقل الإدخال والحد الصريح «مش تنفيذ فعلي من التطبيق» من
شاشته الرئيسية، واسمه حاضر في قائمة قوالب AGENTS المدمجة.
وكمان مفيش قالب على القرص بره التسجيل ولا مسجل من غير مجلد.

الاستخدام:
    python3 tools/db_template_registration_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب DB أو التسجيل كله فيه كسر.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
try:
    from sahl_lang.scaffolder import AGENTS_MD, TEMPLATES, _VARIANTS
except Exception:  # pragma: no cover
    AGENTS_MD, TEMPLATES, _VARIANTS = "", (), {}

DB_TEMPLATES = ('papayaorchard', 'pineapplefield', 'coconutgrove', 'passionfruitvine',
                'dragonfruitpatch', 'lycheegrove', 'rambutangrove', 'mangosteengrove',
                'duriangrove', 'jackfruitorchard', 'breadfruitorchard', 'tamarindgrove',
                'carambolagrove', 'sapodillagrove', 'custardappleorchard', 'soursopgrove')
HONEST = "مش تنفيذ فعلي من التطبيق"
EXPECTED_REGISTERED = 416


def _read(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _json(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def audit_template(name, root=ROOT):
    issues = []
    if name not in TEMPLATES:
        issues.append(f"{name} مش مسجل في TEMPLATES")
    variant = _VARIANTS.get(name)
    if variant is None:
        issues.append(f"{name} من غير variant في _VARIANTS")
        variant = {}
    cfg = _json(root, "templates", name, "sahl.json")
    if not cfg:
        issues.append(f"{name} من غير sahl.json على القرص")
    if variant.get("title") != cfg.get("nameAr"):
        issues.append(f"عنوان variant {name} مش مطابق nameAr القالب")
    if variant.get("theme") != cfg.get("theme"):
        issues.append(f"سمة variant {name} مش مطابقة سمة القالب")
    if variant.get("permissions") != cfg.get("permissions"):
        issues.append(f"صلاحيات variant {name} مش مطابقة صلاحيات القالب")
    home = variant.get("home", "")
    if HONEST not in home:
        issues.append(f"رئيسية variant {name} من غير الحد الصريح")
    if cfg.get("nameAr") and f'عنوان "{cfg["nameAr"]}"' not in home:
        issues.append(f"رئيسية variant {name} من غير عنوان القالب")
    template_home = _read(root, "templates", name,
                          "src", "screens", "home.sahl")
    if not template_home:
        issues.append(f"{name} من غير شاشة رئيسية على القرص")
    for pattern, label in (
            (r'اقرا_قيمة\("([^"]+)", "0"\)', "مفتاح العدد"),
            (r'اقرا_قيمة\("(اخر_[^"]+)", "لسه مفيش"\)', "مفتاح آخر عنصر"),
            (r'حقل_ادخال\("([^"]+)"\)', "حقل الإدخال")):
        match = re.search(pattern, template_home)
        if not match:
            issues.append(f"رئيسية قالب {name} ناقصها {label}")
        elif match.group(1) not in home:
            issues.append(f"variant {name} مش شايل {label} القالب")
    if f"|{name}" not in AGENTS_MD and f"--template {name}" not in AGENTS_MD:
        issues.append(f"{name} مش في قائمة قوالب AGENTS المدمجة")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in DB_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    templates_dir = os.path.join(root, "templates")
    on_disk = (sorted(os.listdir(templates_dir))
               if os.path.isdir(templates_dir) else [])
    unregistered = [n for n in on_disk if n not in TEMPLATES]
    missing_disk = [n for n in TEMPLATES if n not in on_disk]
    global_issues = []
    if len(TEMPLATES) < EXPECTED_REGISTERED:
        global_issues.append(
            f"المسجل {len(TEMPLATES)} أقل من {EXPECTED_REGISTERED}")
    if len(set(TEMPLATES)) != len(TEMPLATES):
        global_issues.append("TEMPLATES فيه أسماء مكررة")
    if set(TEMPLATES) != set(_VARIANTS):
        global_issues.append("TEMPLATES و_VARIANTS مش متطابقين")
    if unregistered:
        global_issues.append(
            "قوالب على القرص بره التسجيل: " + ", ".join(unregistered))
    if missing_disk:
        global_issues.append(
            "مسجلة من غير مجلد: " + ", ".join(missing_disk))
    return {"registered": len(TEMPLATES), "db": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in DB_TEMPLATES
                                     if n not in TEMPLATES],
            "on_disk": len(on_disk),
            "unregistered_on_disk": unregistered,
            "registered_missing_disk": missing_disk,
            "global_issues": global_issues,
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب DB: {report['db']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مسجلة في السقالة: {report['registered']} "
              f"— على القرص: {report['on_disk']} "
              f"— تسجيل DB المعلق: {len(report['registration_pending'])}")
        for issue in report["global_issues"]:
            print(f"  تسجيل: {issue}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and (report["broken"]
                               or report["global_issues"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
