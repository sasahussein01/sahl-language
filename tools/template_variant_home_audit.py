#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق اتساق variant السقالة مع قالب القرص (موجة T).

لكل قالب مسجل بيقارن _VARIANTS في السقالة بشجرة القرص:
العنوان يساوي nameAr في sahl.json، الصلاحيات تساوي صلاحيات
المانيفست، ومفاتيح التخزين في home الـvariant موجودة فعلاً
في شاشة home على القرص (عشان المشروع المتولد من غير شجرة
والقالب الكامل بيحفظوا في نفس المفاتيح). اختلافات القوالب
الأساسية القديمة ملاحظات، و--strict بيفشل عليها؛ الكسر
الصريح غياب الـvariant أو المانيفست أو شاشة home.

الاستخدام:
    python3 tools/template_variant_home_audit.py [--json] [--check] [--strict]
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES, _VARIANTS  # noqa: E402

KEY_RE = re.compile(r'(?:اقرا_قيمة|احفظ_قيمة)\("([^"]+)"')


def audit_template(name, root=ROOT, variants=None):
    variants = _VARIANTS if variants is None else variants
    issues = []
    notes = []
    variant = variants.get(name)
    if variant is None:
        return {"name": name, "variant_keys": [], "disk_keys": [],
                "issues": ["مفيش variant مسجل في السقالة"], "notes": []}
    folder = os.path.join(root, "templates", name)
    manifest = {}
    manifest_path = os.path.join(folder, "sahl.json")
    if os.path.isfile(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    else:
        issues.append("sahl.json مفقود على القرص")
    if manifest.get("nameAr") and variant.get("title") != manifest["nameAr"]:
        notes.append(
            f"عنوان الـvariant «{variant.get('title')}» != "
            f"nameAr «{manifest['nameAr']}»")
    if sorted(variant.get("permissions", [])) != sorted(
            manifest.get("permissions", [])):
        notes.append("صلاحيات الـvariant مختلفة عن المانيفست")
    variant_keys = sorted(set(KEY_RE.findall(variant.get("home", ""))))
    home_path = os.path.join(folder, "src", "screens", "home.sahl")
    disk_keys = []
    if os.path.isfile(home_path):
        disk_keys = sorted(set(KEY_RE.findall(
            open(home_path, encoding="utf-8").read())))
    else:
        issues.append("src/screens/home.sahl مفقودة")
    missing = [k for k in variant_keys if k not in disk_keys]
    if missing:
        notes.append(f"مفاتيح variant مش في شاشة القرص: {missing}")
    if not variant_keys:
        notes.append("home الـvariant من غير مفاتيح تخزين")
    return {"name": name, "variant_keys": variant_keys,
            "disk_keys": disk_keys, "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None, variants=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root, variants=variants) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {
        "registered": len(names),
        "consistent": len(rows) - len(broken),
        "broken": broken,
        "total_variant_keys": sum(len(r["variant_keys"]) for r in rows),
        "with_notes": len([r for r in rows if r["notes"]]),
        "templates": rows,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة variant/قرص: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— بملاحظات قديمة: {report['with_notes']} "
              f"— مفاتيح variant: {report['total_variant_keys']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
            for note in row["notes"]:
                print(f"  {row['name']} (ملاحظة): {note}")
    if "--check" in argv and report["broken"]:
        return 1
    if "--strict" in argv and (report["broken"] or report["with_notes"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
