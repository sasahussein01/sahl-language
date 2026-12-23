#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# اختبارات wave7: استوديو IDE — إكمال/تشخيص/شجرة مشروع/جيت/تصدير/تبويبات
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl_lang.codegen import transpile
from sahl_lang.project import check_target
from sahl_lang.tools import completion_items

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
تطبيق "استوديو" {
    متغير المحرر = محرر_كود("اطبع 1")
    متغير الترمينال = ترمينال()
    شجرة_مشروع(المحرر, دالة(مسار_الملف) { اطبع مسار_الملف })
    زر "إكمال" { اظهر_الاكمال(المحرر) }
    زر "تشخيص" { اطبع تشخيص_المحرر(المحرر) }
    زر "إعدادات" {
        اكمال_تلقائي(المحرر, صح)
        تشخيص_تلقائي(المحرر, غلط)
        خط_وجه_المحرر(المحرر, "sans")
        خط_المحرر(المحرر, 16)
        بدل_السمة("calm-dark")
    }
    زر "جيت" {
        اطبع حالة_جيت()
        اطبع هيئ_جيت()
        اطبع لقطة_جيت()
        اطبع احفظ_في_المشروع(المحرر)
        اطبع الملف_المفتوح()
    }
    زر "صدّر" { صدر_لبناء_جيت_هاب(المحرر, "مشروعي") }
    زر "تبويب" {
        تبويب_ترمينال_جديد(الترمينال)
        اطبع عدد_تبويبات_الترمينال(الترمينال)
    }
}
"""
java, _name, _perms = transpile(SRC)
for needle, label in [
    ("SahlDev.projectTree(root", "شجرة_مشروع بمحتوى وحاوية"),
    ("SahlDev.showCompletion", "اظهر_الاكمال"),
    ("SahlDev.editorDiagnostics", "تشخيص_المحرر"),
    ("SahlDev.setCompletionEnabled", "اكمال_تلقائي"),
    ("SahlDev.setDiagnosticsEnabled", "تشخيص_تلقائي"),
    ("SahlDev.editorFontFamily", "خط_وجه_المحرر"),
    ("SahlDev.gitStatus", "حالة_جيت"),
    ("SahlDev.gitInit", "هيئ_جيت"),
    ("SahlDev.gitSnapshot", "لقطة_جيت"),
    ("SahlDev.saveToProject", "احفظ_في_المشروع"),
    ("SahlDev.currentProjectFile", "الملف_المفتوح"),
    ("SahlDev.exportForGitHub", "صدر_لبناء_جيت_هاب"),
    ("SahlDev.newTerminalTab", "تبويب_ترمينال_جديد"),
    ("SahlDev.terminalTabCount", "عدد_تبويبات_الترمينال"),
]:
    check(f"تحويل {label}", needle in java)

# المفسر يعرف الدوال الجديدة (قيم رمزية صادقة)
from sahl_lang.interpreter import Interpreter
out = io.StringIO()
interp = Interpreter(out=out)
interp.run(
    'اطبع حالة_جيت()\nاطبع الملف_المفتوح()\n'
    'اطبع عدد_تبويبات_الترمينال(ترمينال())\n')
text = out.getvalue()
check("المفسر: حالة_جيت", "الاستوديو" in text, text)
check("المفسر: الملف_المفتوح", "src/main.sahl" in text, text)

# إكمال LSP يشمل الدوال الجديدة
labels = {item["label"] for item in completion_items("")}
for name in ["شجرة_مشروع", "حالة_جيت", "صدر_لبناء_جيت_هاب",
             "تبويب_ترمينال_جديد", "تشخيص_المحرر"]:
    check(f"إكمال LSP فيه {name}", name in labels)

# runtime: الميزات حقيقية مش واجهات وهمية
runtime = open(os.path.join(
    ROOT, "runtime/com/sahl/runtime/SahlDev.java"), encoding="utf-8").read()
for needle, label in [
    ("PopupWindow", "قائمة إكمال منبثقة"),
    ("completionCandidates", "مرشحي إكمال كلمات/مدمجات/رموز ملف"),
    ("SYMBOL_RE", "رموز المستند في الإكمال"),
    ("UnderlineSpan", "تشخيص معلّم تحته خط في مكانه"),
    ("diagBar", "شريط تشخيص تحت المحرر"),
    ("static List<String> analyze", "محلل تشخيص (أقواس/نصوص/تكرار)"),
    ("collectFiles", "شجرة ملفات حقيقية من التخزين"),
    ("seedProject", "مشروع ابتدائي حقيقي على الجهاز"),
    ("refs/heads/main", "هيكل .git حقيقي"),
    ("sahl-snapshot", "لقطة جيت للمقارنة"),
    (".github/workflows/build.yml", "تصدير workflow GitHub Actions"),
    ("sasahussein01/sahl-language", "الـworkflow بيجيب مترجم سهل"),
    ("ZipOutputStream", "تصدير zip حقيقي"),
    ("ACTION_CREATE_DOCUMENT", "حفظ zip بمنتقي ملفات النظام"),
    ("class Session", "جلسات ترمينال منفصلة للتبويبات"),
    ("rebuildTabBar", "شريط تبويبات الترمينال"),
    ("/system/bin/sh", "شل أندرويد حقيقي"),
]:
    check(f"runtime: {label}", needle in runtime)

android = open(os.path.join(
    ROOT, "runtime/com/sahl/runtime/SahlAndroid.java"),
    encoding="utf-8").read()
check("تصدير zip مربوط بنتيجة النشاط",
      "SahlDev.handleActivityResult" in android)

# مشروع الاستوديو نفسه بيستخدم الميزات وبيعدي الفحص
app = os.path.join(ROOT, "examples", "dev-studio")
_target, program, errors = check_target(app)
check("مشروع الاستوديو سليم دلالياً", not errors, str(errors[:1]))
screens = ""
for rel in ["src/screens/editor.sahl", "src/screens/files.sahl",
            "src/screens/terminal.sahl", "src/screens/settings.sahl",
            "src/state.sahl", "src/main.sahl"]:
    screens += open(os.path.join(app, rel), encoding="utf-8").read()
for needle, label in [
    ("اظهر_الاكمال(المحرر)", "زر إكمال في المحرر"),
    ("تشخيص_المحرر(المحرر)", "زر تشخيص في المحرر"),
    ("شجرة_مشروع(المحرر", "شجرة المشروع في الملفات"),
    ("صدر_لبناء_جيت_هاب(المحرر", "زر تصدير GitHub Actions"),
    ("حالة_جيت()", "حالة جيت في الملفات"),
    ("تبويب_ترمينال_جديد(الترمينال)", "تبويب جديد في الترمينال"),
    ("خط_وجه_المحرر(المحرر", "وجه خط في الإعدادات"),
    ("calm-dark", "سمة هادية في الإعدادات"),
    ("dev_completion", "حفظ إعداد الإكمال"),
    ("dev_diagnostics", "حفظ إعداد التشخيص"),
]:
    check(f"الاستوديو: {label}", needle in screens)

print(f"\nالنتيجة: {passed} ناجح، {failed} فشل")
sys.exit(1 if failed else 0)
