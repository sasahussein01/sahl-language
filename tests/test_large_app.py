#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# اختبارات بنية مثال «يومي» الكبير وتوثيق سهل — شغلها:
#   python3 tests/test_large_app.py
# الفحص على مستوى البنية والتحليل: عدّ الملفات والصفحات، صحة sahl.json،
# حل الاستيرادات، أهداف التنقل، غياب الإيموجي، وكتلة «تطبيق» واحدة.
# ملفات واجهة الصفحات بتستخدم DSL الصفحات الجديد (صفحة/شريط_تنقل/حوار...):
# لو المحلل الحالي بيدعمه بيتم تحليلها كاملة، ولو لسه بيتبني بيتم فحصها
# بنيوياً (رموز وتوازن أقواس وصفحات وتنقل) وبيتطبع تنبيه صريح بده.
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Parser, tokenize, SahlError

ROOT = os.path.join(os.path.dirname(__file__), "..")
APP = os.path.join(ROOT, "examples", "large-app")
DOCS = os.path.join(ROOT, "docs")

passed = failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ناجح: {name}")
    else:
        failed += 1
        print(f"  فشل: {name}" + (f" — {detail}" if detail else ""))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def walk_files(base, suffix=None):
    out = []
    for dirpath, _dirs, files in os.walk(base):
        for name in sorted(files):
            if suffix is None or name.endswith(suffix):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


def rel(path):
    return os.path.relpath(path, APP)


# ---------- وجود المشروع وهيكله ----------
print("هيكل مشروع يومي:")
check("مجلد المشروع موجود", os.path.isdir(APP))

required_files = [
    "sahl.json", "README.md",
    "src/main.sahl", "src/state.sahl",
    "src/screens/welcome.sahl", "src/screens/home.sahl",
    "src/screens/expenses.sahl", "src/screens/tasks.sahl",
    "src/screens/notes.sahl", "src/screens/stats.sahl",
    "src/screens/profile.sahl", "src/screens/settings.sahl",
    "src/screens/analytics.sahl", "src/models/result.sahl",
    "src/services/analytics.sahl",
    "src/components/header.sahl", "src/components/stat_card.sahl",
    "src/components/empty_state.sahl", "src/components/action_row.sahl",
    "src/services/storage.sahl", "src/services/budget.sahl",
    "src/services/notifications.sahl", "src/services/share.sahl",
    "src/models/expense.sahl", "src/models/task.sahl", "src/models/note.sahl",
    "src/themes/theme.sahl", "src/animations/motion.sahl",
    "src/utils/format.sahl", "src/utils/validate.sahl", "src/utils/dates.sahl",
    "design/tokens.json", "design/colors.md", "design/gallery.sahl",
    "assets/README.md", "assets/icons/README.md", "assets/lottie/README.md",
    "build/README.md", "config/app.json", "config/hot-reload.json",
    "config/preview.json", "docs/README.md",
    "tests/test_models.sahl", "tests/test_utils.sahl",
    "tests/test_budget_logic.sahl", "tests/test_analytics.sahl",
]
missing = [p for p in required_files if not os.path.isfile(os.path.join(APP, p))]
check(f"كل الملفات المطلوبة موجودة ({len(required_files)})", not missing, ", ".join(missing))

src_sahl = walk_files(os.path.join(APP, "src"), ".sahl")
all_sahl = walk_files(APP, ".sahl")
all_files = walk_files(APP)
print(f"  عدّ: {len(src_sahl)} ملف سهل في src، {len(all_sahl)} في المشروع كله، {len(all_files)} ملف إجمالاً")
check("ملفات سهل في src لا تقل عن 24", len(src_sahl) >= 24, str(len(src_sahl)))
check("ملفات سهل في المشروع لا تقل عن 29", len(all_sahl) >= 29, str(len(all_sahl)))
for folder, minimum in [("screens", 8), ("components", 4), ("services", 4),
                        ("models", 3), ("utils", 3), ("themes", 1), ("animations", 1)]:
    count = len(walk_files(os.path.join(APP, "src", folder), ".sahl"))
    check(f"src/{folder} فيها {minimum} ملفات على الأقل", count >= minimum, str(count))

# ---------- sahl.json وملفات الإعدادات ----------
print("ملفات الإعدادات:")
try:
    manifest = json.loads(read(os.path.join(APP, "sahl.json")))
    check("sahl.json JSON سليم", True)
except Exception as e:
    manifest = {}
    check("sahl.json JSON سليم", False, str(e))
check("اسم التطبيق يومي", manifest.get("name") == "يومي", repr(manifest.get("name")))
check("الحزمة com.mostafa.yawmy", manifest.get("package") == "com.mostafa.yawmy")
check("نقطة الدخول src/main.sahl وموجودة",
      manifest.get("entry") == "src/main.sahl"
      and os.path.isfile(os.path.join(APP, manifest.get("entry", ""))))
check("الإصدار موجود", bool(manifest.get("version")))
check("السمة sage الهادية", manifest.get("theme") == "sage")
check("الصلاحيات اهتزاز واشعارات",
      manifest.get("permissions") == ["اهتزاز", "اشعارات"], repr(manifest.get("permissions")))

for cfg in ["config/app.json", "config/hot-reload.json", "config/preview.json",
            "design/tokens.json"]:
    try:
        json.loads(read(os.path.join(APP, cfg)))
        check(f"{cfg} JSON سليم", True)
    except Exception as e:
        check(f"{cfg} JSON سليم", False, str(e))

# ---------- تحليل كل ملفات سهل ----------
print("تحليل ملفات سهل:")
NEW_DSL = ["صفحة", "شريط_تنقل", "عنصر_تنقل", "تنقل", "حوار", "شيت",
           "تنبيه", "قائمة", "عنصر_قائمة", "بحث", "بروفايل", "شريحة", "فاصل"]
dsl_supported = tokenize("صفحة")[0].type != "IDENT"
if not dsl_supported:
    print("  تنبيه: محلل الصفحات الجديد لسه مش في sahl.py، "
          "ملفات DSL الصفحات هتتفحص بنيوياً لحد ما يوصل")

def strip_strings_comments(src):
    src = re.sub(r'"(?:\\.|[^"\\])*"', '""', src)
    return re.sub(r"#[^\n]*", "", src)

for path in all_sahl:
    src = read(path)
    uses_new_dsl = any(re.search(r"(?<![\w])" + w + r"(?![\w])", strip_strings_comments(src))
                       for w in NEW_DSL)
    try:
        tokenize(src)
        if dsl_supported or not uses_new_dsl:
            Parser(tokenize(src)).parse()
            check(f"تحليل كامل: {rel(path)}", True)
        else:
            body = strip_strings_comments(src)
            balanced = body.count("{") == body.count("}") and body.count("(") == body.count(")")
            check(f"فحص بنيوي (DSL صفحات): {rel(path)}", balanced,
                  f"أقواس {{ }}: {body.count('{')}/{body.count('}')}")
    except SahlError as e:
        check(f"تحليل: {rel(path)}", False, str(e))

# ---------- الاستيرادات ----------
print("الاستيرادات:")
STDLIB = {"رياضيات", "نصوص", "قوائم", "وقت"}
import_re = re.compile(r'^\s*استورد\s+"([^"]+)"', re.M)
stdlib_re = re.compile(r'^\s*استورد\s+([^\s"]+)\s*$', re.M)
unresolved, bad_stdlib = [], []
for path in all_sahl:
    src = read(path)
    for target in import_re.findall(src):
        resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
        if not os.path.isfile(resolved):
            unresolved.append(f"{rel(path)} -> {target}")
    for mod in stdlib_re.findall(src):
        if mod not in STDLIB:
            bad_stdlib.append(f"{rel(path)} -> {mod}")
check("كل استيرادات الملفات بتودي لملفات موجودة", not unresolved, "; ".join(unresolved))
check("استيرادات المكتبات القياسية معروفة", not bad_stdlib, "; ".join(bad_stdlib))

main_src = read(os.path.join(APP, "src", "main.sahl"))
main_imports = {os.path.normpath(os.path.join(APP, "src", t))
                for t in import_re.findall(main_src)}
not_imported = [rel(p) for p in src_sahl
                if os.path.basename(p) != "main.sahl"
                and os.path.normpath(p) not in main_imports]
check("main.sahl بيستورد كل ملفات src", not not_imported, ", ".join(not_imported))

# ---------- كتلة تطبيق واحدة وصفحات وتنقل ----------
print("الصفحات والتنقل:")
app_blocks = []
for path in src_sahl:
    if re.search(r"^تطبيق\s+\"", read(path), re.M):
        app_blocks.append(rel(path))
check("كتلة تطبيق واحدة بس في src وفي main.sahl",
      app_blocks == ["src/main.sahl"], ", ".join(app_blocks))

page_re = re.compile(r'صفحة\s+"([^"]+)"\s+ايقونة\s+"([^"]+)"')
pages = {name: "src/main.sahl" for name, _icon in page_re.findall(main_src)}
check("9 صفحات معلنة في main.sahl", len(pages) == 9, repr(sorted(pages)))
screen_fns = ["شاشة_الترحيب", "شاشة_الرئيسية", "شاشة_المصروفات", "شاشة_المهام",
              "شاشة_الملاحظات", "شاشة_الاحصائيات", "شاشة_البروفايل", "شاشة_الاعدادات",
              "شاشة_التحليلات"]
screens_text = "\n".join(read(path) for path in
                         walk_files(os.path.join(APP, "src", "screens"), ".sahl"))
for fn in screen_fns:
    check(f"دالة الشاشة {fn} معرفة وبتتنادى من main",
          f"دالة {fn}()" in screens_text and f"{fn}()" in main_src)
expected_pages = {"الترحيب", "الرئيسية", "المصروفات", "المهام",
                  "الملاحظات", "الإحصائيات", "البروفايل", "الإعدادات", "التحليلات"}
check("الصفحات التسعة موجودة", set(pages) == expected_pages,
      f"الموجود: {sorted(pages)}")

nav_targets = re.findall(r'عنصر_تنقل\s+"([^"]+)"', main_src)
check("شريط التنقل فيه 7 عناصر", len(nav_targets) == 7, repr(nav_targets))
check("كل عنصر تنقل ليه صفحة بنفس الاسم",
      all(t in pages for t in nav_targets),
      ", ".join(t for t in nav_targets if t not in pages))

goto_targets = []
for path in src_sahl:
    goto_targets += re.findall(r'تنقل\s+"([^"]+)"', read(path))
check("كل أهداف تنقل البرمجية ليها صفحات",
      bool(goto_targets) and all(t in pages for t in goto_targets),
      ", ".join(sorted({t for t in goto_targets if t not in pages})))
print(f"  عدّ: {len(pages)} صفحات، {len(nav_targets)} عناصر تنقل، "
      f"{len(goto_targets)} عملية تنقل برمجية")

# ---------- عناصر DSL والوظائف ----------
print("عناصر الواجهة والوظائف:")
src_text = "\n".join(read(p) for p in src_sahl)
for label, pattern, minimum in [
        ("حوارات تأكيد", r"(?<![\w])حوار\s+\"", 4),
        ("شيت إضافة سريعة", r"(?<![\w])شيت\s+\"", 2),
        ("تنبيهات داخلية", r"(?<![\w])تنبيه\s+\"", 3),
        ("قوائم", r"(?<![\w])قائمة\s*\{", 2),
        ("عناصر قائمة", r"عنصر_قائمة\s+\"", 8),
        ("حقول بحث", r"(?<![\w])بحث\s+\"", 3),
        ("شرائح اختيار", r"شريحة\s+\"", 7),
        ("فواصل", r"(?<![\w])فاصل(?![\w])", 5),
        ("ترويسة بروفايل", r"(?<![\w])بروفايل\s", 1),
        ("حفظ دائم احفظ", r"احفظ\(", 10),
        ("قراءة محفوظة اقرا", r"اقرا\(", 10),
        ("إشعارات نظام اشعار", r"(?<![\w])اشعار\(", 3),
        ("مشاركة شارك", r"(?<![\w])شارك\(", 4),
        ("أزرار بأيقونات", r"زر\s+\"[^\"]+\"\s+ايقونة\s+\"", 20)]:
    count = len(re.findall(pattern, src_text))
    check(f"{label}: {minimum} على الأقل", count >= minimum, str(count))

# الأيقونات المستخدمة من مجموعة Material المعروفة
icons_path = os.path.join(ROOT, "assets", "material-icons.json")
if os.path.isfile(icons_path):
    known_icons = set(json.loads(read(icons_path)).keys())
else:
    known_icons = {"home", "add", "delete", "save", "share", "settings"}
used_icons = set(re.findall(r'ايقونة\s+"([^"]+)"', src_text))
used_icons |= set(re.findall(r'ايقونة\s+"([^"]+)"',
                              read(os.path.join(APP, "design", "gallery.sahl"))))
check("كل الأيقونات من Material Symbols المعروفة",
      used_icons <= known_icons, ", ".join(sorted(used_icons - known_icons)))
print(f"  عدّ: {len(used_icons)} أيقونة مختلفة مستخدمة")

# ---------- أسماء مكررة بعد الدمج ----------
decl_re = re.compile(r"^(?:دالة|صنف|متغير|ثابت)\s+(\S+?)(?:\(|\s|=|$)", re.M)
declared = {}
duplicates = []
for path in src_sahl:
    for name in decl_re.findall(read(path)):
        if name in declared:
            duplicates.append(f"{name} في {declared[name]} و{rel(path)}")
        declared[name] = rel(path)
check("مفيش أسماء عامة مكررة بعد دمج الملفات", not duplicates, "; ".join(duplicates))
print(f"  عدّ: {len(declared)} تعريف عام فريد في src")

# ---------- من غير إيموجي ----------
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\U0001F000-\U0001F2FF]")
emoji_hits = []
for path in walk_files(APP) + walk_files(DOCS, ".md"):
    if os.path.splitext(path)[1] in (".sahl", ".md", ".json"):
        hits = EMOJI_RE.findall(read(path))
        if hits:
            emoji_hits.append(f"{os.path.relpath(path, ROOT)}: {hits[:3]}")
check("من غير إيموجي في المشروع والتوثيق", not emoji_hits, "; ".join(emoji_hits))

# ---------- التوثيق ----------
print("التوثيق:")
doc_files = ["getting-started.md", "language-guide.md", "ui-design.md",
             "project-structure.md", "permissions.md", "building-apk.md",
             "stdlib.md", "faq.md", "unique-features.md"]
for name in doc_files:
    path = os.path.join(DOCS, name)
    ok = os.path.isfile(path) and len(read(path)) > 600
    check(f"docs/{name} موجود ومكتمل", ok,
          str(len(read(path))) if os.path.isfile(path) else "مفقود")
docs_text = "\n".join(read(os.path.join(DOCS, n)) for n in doc_files
                      if os.path.isfile(os.path.join(DOCS, n)))
for token in ["sahlc.py new", "sahlc.py build", "sahlc.py run",
              "sahlc.py check", "sahlc.py tree", "sahl.json",
              "صفحة", "شريط_تنقل", "حوار", "شيت"]:
    check(f"التوثيق بيغطي: {token}", token in docs_text)

print(f"\nالنتيجة: {passed} ناجح، {failed} فشل")
sys.exit(1 if failed else 0)
