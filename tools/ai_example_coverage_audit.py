#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق تغطية أمثلة موجة AI (موجة AI).

`examples/programs-waveAI/` لازم يكون 96 برنامجاً: ستة لكل قالب AI (أربعة حسابات ونقاط وتقدم)، وكل برنامج بيستورد خدمة قالبه فعلياً وبيطبع ناتجين، وبرامج الحسابات شايلة تعليق الحد الصريح. أي نقص كسر في صف القالب المتأثر.

الاستخدام:
    python3 tools/ai_example_coverage_audit.py [--json] [--check]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from sahl_lang.scaffolder import TEMPLATES  # noqa: E402


def _read(root, *parts):
    path = os.path.join(root, *parts)
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def _modern(name, root):
    home = _read(root, "templates", name, "src", "screens", "home.sahl")
    details = _read(root, "templates", name, "src", "screens", "details.sahl")
    return 'زر "ضيف العنصر"' in home and 'شريحة "نص الهدف"' in details

AI_TEMPLATES = ("promptlab","ragsearch","visiontag","speechscribe","agentflow","modelbench","datasetcurator","finetuneplan","embeddingsmap","tokenbudget","guardrails","evalsuite","ttsstudio","imageplan","codeassistant","summarizer")
SUFFIXES = ("calc1", "calc2", "calc3", "calc4", "points", "progress")


def audit_template(name, root=ROOT):
    issues, notes = [], []
    if name not in AI_TEMPLATES:
        notes.append("قالب مش من موجة AI")
        return {"name": name, "modern": False, "programs": 0,
                "issues": issues, "notes": notes}
    folder = os.path.join(root, "examples", "programs-waveAI")
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    mine = [f for f in files if f"-{name}-" in f]
    if len(mine) != 6:
        issues.append(f"برامج {name} عددها {len(mine)} مش 6")
    for suffix in SUFFIXES:
        match = [f for f in mine if f.endswith(f"-{suffix}.sahl")]
        if len(match) != 1:
            issues.append(f"برنامج {name}-{suffix} مش موجود مرة واحدة")
            continue
        text = _read(root, "examples", "programs-waveAI", match[0])
        if f"templates/{name}/src/services/{name}.sahl" not in text:
            issues.append(f"{match[0]} مش بيستورد خدمة {name}")
        if len(re.findall(r"(?m)^اطبع ", text)) != 2:
            issues.append(f"{match[0]} مش بيطبع ناتجين")
        if suffix.startswith("calc") and "مش نموذج ذكاء اصطناعي حقيقي" not in text:
            issues.append(f"{match[0]} من غير تعليق حد صريح")
    return {"name": name, "modern": True, "programs": len(mine),
            "issues": issues, "notes": notes}


def build_report(root=ROOT, templates=None):
    names = tuple(templates) if templates is not None else TEMPLATES
    rows = [audit_template(n, root=root) for n in names]
    broken = sorted(r["name"] for r in rows if r["issues"])
    return {"registered": len(names), "consistent": len(rows) - len(broken),
            "broken": broken,
            "modern": sum(1 for r in rows if r["modern"]),
            "templates": rows}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = build_report()
    if "--json" in argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب: {report['registered']} — متسقة: "
              f"{report['consistent']} — مكسورة: {len(report['broken'])} "
              f"— حديثة: {report['modern']}")
        for row in report["templates"]:
            for issue in row["issues"]:
                print(f"  {row['name']}: {issue}")
    if "--check" in argv and report["broken"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
