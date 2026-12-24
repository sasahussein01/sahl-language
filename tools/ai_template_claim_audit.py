#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق ادعاءات قوالب الذكاء الاصطناعي (موجة AI).

قوالب موجة AI الستة عشر تخطيط وحسابات محلية بس: لازم كل قالب يقول صراحة في README والرئيسية والخدمة إنه مش نموذج ذكاء اصطناعي حقيقي، وممنوع عبارات ادعاء تشغيل فعلي أو اتصال بنموذج، وخدمته من غير أي نداء شبكة أو رابط أو مفتاح. قالب AI من غير الحد الصريح أو بادعاء كسر؛ غير AI ملاحظة.

الاستخدام:
    python3 tools/ai_template_claim_audit.py [--json] [--check]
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
HONEST = "مش نموذج ذكاء اصطناعي حقيقي"
FORBIDDEN = ("نموذج حقيقي بيشتغل", "اتصال مباشر بنموذج", "يولد فعلياً",
             "ذكاء اصطناعي حقيقي يعمل", "ردود ذكية فورية من نموذج")
NETWORK = ("جلب(", "طلب_شبكة", "http://", "https://", "مفتاح_واجهة")


def audit_template(name, root=ROOT):
    issues, notes = [], []
    if name not in AI_TEMPLATES:
        notes.append("قالب مش من موجة AI")
        return {"name": name, "modern": False, "issues": issues, "notes": notes}
    parts = (("README", _read(root, "templates", name, "README.md")),
             ("الرئيسية", _read(root, "templates", name, "src", "screens", "home.sahl")),
             ("الخدمة", _read(root, "templates", name, "src", "services", name + ".sahl")))
    for label, text in parts:
        if HONEST not in text:
            issues.append(f"{label} من غير حد صريح: {HONEST}")
        for phrase in FORBIDDEN:
            if phrase in text:
                issues.append(f"{label} فيه ادعاء ممنوع: {phrase}")
    for token in NETWORK:
        if token in parts[2][1]:
            issues.append(f"الخدمة فيها نداء شبكة/رابط: {token}")
    return {"name": name, "modern": True, "issues": issues, "notes": notes}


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
