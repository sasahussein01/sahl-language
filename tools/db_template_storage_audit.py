#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تخزين قوالب موجة DB: مفاتيح محفوظة محلياً بمسبوق اسم القالب في خدمة التخزين، وكل مفتاح مكتوب في الشاشات أو البطاقة مقروء في حتة (غير مفاتيح الإعدادات)، والعكس.

قوالب موجة DB مسجلة في سقالة `sahlc.py new` فوق الـ400
القديمة (416 كلها)، فالأداة بتدقق الستة عشر قالب DB بالاسم
وبتبلغ حالة التسجيل بصراحة.

الاستخدام:
    python3 tools/db_template_storage_audit.py [--json] [--check]
--check بيرجع 1 لو أي قالب DB فيه كسر.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
try:
    from sahl_lang.scaffolder import TEMPLATES
except Exception:  # pragma: no cover
    TEMPLATES = ()

DB_TEMPLATES = ('papayaorchard', 'pineapplefield', 'coconutgrove', 'passionfruitvine',
                'dragonfruitpatch', 'lycheegrove', 'rambutangrove', 'mangosteengrove',
                'duriangrove', 'jackfruitorchard', 'breadfruitorchard', 'tamarindgrove',
                'carambolagrove', 'sapodillagrove', 'custardappleorchard', 'soursopgrove')
HONEST = "مش تنفيذ فعلي من التطبيق"


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _json(root, *parts):
    path = os.path.join(root, *parts)
    if not os.path.isfile(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def audit_template(name, root=ROOT):
    issues = []
    storage = _read(root, "templates", name, "src", "services",
                    "storage.sahl")
    if f'احفظ("{name}_" + مفتاح_الحفظ' not in storage:
        issues.append(f"حفظ {name} من غير مسبوق اسم القالب")
    if f'اقرا("{name}_" + مفتاح_القراءة' not in storage:
        issues.append(f"قراءة {name} من غير مسبوق اسم القالب")
    reads, writes = set(), set()
    screens = [os.path.join("src", "screens", s)
               for s in ("home.sahl", "details.sahl", "settings.sahl")]
    comp_dir = os.path.join(root, "templates", name, "src", "components")
    if os.path.isdir(comp_dir):
        screens += [os.path.join("src", "components", f)
                    for f in sorted(os.listdir(comp_dir))
                    if f.endswith("_card.sahl")]
    for rel in screens:
        text = _read(root, "templates", name, rel)
        reads |= set(re.findall(r'اقرا_قيمة\("([^"]+)"', text))
        writes |= set(re.findall(r'احفظ_قيمة\("([^"]+)"', text))
    exempt = {"اشعارات", "اهتزاز"}
    for key in sorted(writes - reads - exempt):
        issues.append(f"مفتاح {name} مكتوب ومش مقروء: {key}")
    for key in sorted(reads - writes - exempt):
        issues.append(f"مفتاح {name} مقروء ومش مكتوب: {key}")
    if len(reads - exempt) < 3:
        issues.append(f"مفاتيح تخزين {name} أقل من 3: {sorted(reads)}")
    return {"name": name, "issues": issues}


def build_report(root=ROOT):
    rows = [audit_template(n, root=root) for n in DB_TEMPLATES]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(TEMPLATES), "db": len(rows),
            "consistent": len(rows) - len(broken), "broken": broken,
            "registration_pending": [n for n in DB_TEMPLATES
                                     if n not in TEMPLATES],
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
              f"— تسجيل DB المعلق: {len(report['registration_pending'])}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
