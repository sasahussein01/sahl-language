#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# اختبارات محرر/ترمينال/سمات أبيض وأسود + مشروع استوديو سهل برو
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.codegen import transpile
from sahl_lang.project import check_target

ROOT = os.path.join(os.path.dirname(__file__), "..")
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  ناجح: {name}")
    else:
        failed += 1
        print(f"  فشل: {name}" + (f" — {detail}" if detail else ""))


SRC = """
تطبيق "محرر" {
    سمة "mono-dark"
    متغير المحرر = محرر_كود("اطبع 1")
    متغير الترمينال = ترمينال()
    زر "شغل" ايقونة "play_arrow" {
        شغل_كود_سهل(المحرر, الترمينال)
        نفذ_امر(الترمينال, "ls -la")
        بدل_السمة("mono-light")
    }
}
"""
java, name, _perms = transpile(SRC)
check("محرر_كود بيتحول لـ SahlDev.editor", "SahlDev.editor(root" in java)
check("ترمينال بيتحول لـ SahlDev.terminal", "SahlDev.terminal(root)" in java)
check("شغل_كود_سهل موجود", "SahlDev.runSahlCode" in java)
check("نفذ_امر موجود", "SahlDev.execCommand" in java)
check("بدل_السمة موجود", "SahlDev.switchTheme" in java)
check("سمة mono-dark في الإعداد", '"mono-dark"' in java)

java2, _n, _p = transpile('تطبيق "أ" { سمة "mono-light" عنوان "س" }')
check("سمة mono-light مقبولة دلالياً", '"mono-light"' in java2)

app = os.path.join(ROOT, "examples", "dev-studio")
check("مشروع الاستوديو موجود", os.path.isdir(app))
for rel in ["sahl.json", "README.md", "src/main.sahl", "src/state.sahl",
            "src/screens/home.sahl", "src/screens/editor.sahl",
            "src/screens/terminal.sahl", "src/screens/files.sahl",
            "src/screens/settings.sahl", "src/examples/samples.sahl",
            "design/tokens.json", "config/app.json"]:
    check(f"ملف {rel}", os.path.isfile(os.path.join(app, rel)))

_target, program, errors = check_target(app)
check("المشروع بيتحمل 9 ملفات سهل", len(program.files) == 9,
      str(len(program.files)))
check("مفيش أخطاء دلالية", not errors, str(errors[:1]))

runtime = open(os.path.join(
    ROOT, "runtime/com/sahl/runtime/SahlDev.java"), encoding="utf-8").read()
check("الترمينال شل حقيقي ProcessBuilder", "/system/bin/sh" in runtime)
check("المحرر تلوين كود", "ForegroundColorSpan" in runtime)
check("المحرر أرقام أسطر", "updateGutter" in runtime)

print(f"\nالنتيجة: {passed} ناجح، {failed} فشل")
sys.exit(1 if failed else 0)
