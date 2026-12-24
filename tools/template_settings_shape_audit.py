#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق شكل إعدادات القوالب (موجة W).

شاشة الإعدادات القياسية: مفتاحا إشعارات واهتزاز بمتغيرات
مسبوقة باسم القالب (مفتاح_اشعارات_<slug>) وحفظ بمفتاحي
«اشعارات» و«اهتزاز» عبر خدمة التخزين المسبوقة. غياب شاشة
الإعدادات أو مفتاح من الاتنين كسر؛ متغيرات من غير لاحقة
القالب أو مفاتيح حفظ ناقصة ملاحظة تاريخية.

الاستخدام:
    python3 tools/template_settings_shape_audit.py [--json] [--check]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402

SWITCH_RE = re.compile(r'(\S+)\s*=\s*مفتاح\("([^"]+)"\)')
KEY_RE = re.compile(r'(?:احفظ|اقرا)_قيمة\("([^"]+)"')
EXPECTED_KEYS = {"اشعارات", "اهتزاز"}


def audit_template(name, root=ROOT):
    path = os.path.join(root, "templates", name,
                        "src", "screens", "settings.sahl")
    switches, keys = [], []
    issues, notes = [], []
    if not os.path.isfile(path):
        issues.append("src/screens/settings.sahl مفقودة")
    else:
        text = open(path, encoding="utf-8").read()
        switches = [{"variable": var, "label": label}
                    for var, label in SWITCH_RE.findall(text)]
        keys = sorted(set(KEY_RE.findall(text)))
        labels = [s["label"] for s in switches]
        if not any("إشعارات" in label for label in labels):
            issues.append("مفيش مفتاح إشعارات في الإعدادات")
        if not any("اهتزاز" in label for label in labels):
            issues.append("مفيش مفتاح اهتزاز في الإعدادات")
        unsuffixed = [s["variable"] for s in switches
                      if not s["variable"].endswith("_" + name)]
        if unsuffixed:
            notes.append(f"متغيرات مفاتيح من غير لاحقة القالب: {unsuffixed}")
        missing = sorted(EXPECTED_KEYS - set(keys))
        if missing:
            notes.append(f"مفاتيح حفظ إعدادات ناقصة: {missing}")
        extra = sorted(set(keys) - EXPECTED_KEYS)
        if extra:
            notes.append(f"مفاتيح حفظ إعدادات إضافية: {extra}")
    return {"name": name, "switches": switches,
            "switch_count": len(switches), "storage_keys": keys,
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "total_switches": sum(r["switch_count"] for r in rows),
        "with_expected_keys": len(
            [r for r in rows if set(r["storage_keys"]) == EXPECTED_KEYS]),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— مفاتيح كلية: {report['total_switches']} — بمفتاحي "
              f"الحفظ القياسيين: {report['with_expected_keys']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
