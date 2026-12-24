#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كتالوج قوالب سهل — قائمة صادقة بالقوالب المسجلة واللي على القرص.

بيقرأ القوالب المسجلة في sahl_lang.scaffolder.TEMPLATES ويقارنها
بمجلدات templates/ الفعلية، ولكل قالب على القرص بيبلغ:
- الاسم العربي والوصف والصلاحيات من sahl.json (لو صالح).
- عدد الملفات وملفات .sahl وأسطرها، وعدد الصفحات في src/main.sahl.
- هل الشجرة «كاملة» (30 ملفاً بالهيكل القياسي) ولا أخف من كده،
  وإيه الناقص من الهيكل القياسي بالاسم — من غير تجميل.
- قوالب مسجلة من غير مجلد (بتتولد من variant في scaffolder بس)
  بتتعلّم صراحة، ومجلدات مش مسجلة بتتعلّم برضه.

الاستخدام:
    python3 tools/template_catalog.py [--json] [--only NAME] [--check]
--check بيرجع 1 لو فيه قالب مسجل شجرته ناقصة عن الحد الأدنى
(sahl.json + src/main.sahl + شاشة + اختبار) أو مجلد مش مسجل.
القوالب اللي من variant بس مش خطأ في --check، لكنها بتتبلغ.
بيرجع 2 لخطأ استخدام.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

# الهيكل القياسي الكامل (30 ملفاً) اللي قوالب الموجات الحديثة ماشية عليه
STANDARD_PATHS = (
    "sahl.json", "README.md", "AGENTS.md",
    "config/app.json", "config/README.md",
    "design/tokens.json", "design/colors.md",
    "docs/README.md", "docs/architecture.md",
    "build/README.md",
    "assets/README.md", "assets/icon.svg",
    "assets/icons/README.md", "assets/images/README.md",
    "assets/fonts/README.md", "assets/lottie/README.md",
    "src/main.sahl", "src/state.sahl", "src/themes/theme.sahl",
    "src/services/storage.sahl",
    "src/components/header.sahl",
    "src/screens/home.sahl", "src/screens/details.sahl",
    "src/screens/settings.sahl",
    "tests/test_main.sahl", "tests/smoke.sahl", "tests/README.md",
)
# الحد الأدنى اللي أي قالب على القرص لازم يحققه
MINIMUM_PATHS = ("sahl.json", "src/main.sahl", "src/screens/home.sahl",
                 "tests/test_main.sahl")
PAGE_RE = re.compile(r'صفحة\s+"([^"]+)"')


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def describe_template(name, templates_dir):
    """وصف قالب واحد على القرص، أو None لو مفيش مجلد."""
    folder = os.path.join(templates_dir, name)
    if not os.path.isdir(folder):
        return None
    files, sahl_files, sahl_lines = [], 0, 0
    for dirpath, dirs, filenames in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fn in sorted(filenames):
            rel = os.path.relpath(os.path.join(dirpath, fn), folder)
            if rel.startswith("build" + os.sep) and \
                    rel != os.path.join("build", "README.md"):
                continue  # مخرجات بناء، مش جزء من القالب
            files.append(rel)
            if fn.endswith(".sahl"):
                sahl_files += 1
                sahl_lines += len(_read(os.path.join(dirpath, fn))
                                  .splitlines())
    manifest = {}
    try:
        manifest = json.loads(_read(os.path.join(folder, "sahl.json")))
        if not isinstance(manifest, dict):
            manifest = {}
    except (ValueError, json.JSONDecodeError):
        manifest = {}
    main_text = _read(os.path.join(folder, "src", "main.sahl"))
    present = set(files)
    missing_standard = [p for p in STANDARD_PATHS if p not in present]
    missing_minimum = [p for p in MINIMUM_PATHS if p not in present]
    return {
        "name": name,
        "title_ar": manifest.get("nameAr", ""),
        "description": manifest.get("description", ""),
        "package": manifest.get("package", ""),
        "permissions": manifest.get("permissions", []),
        "files": len(files),
        "sahl_files": sahl_files,
        "sahl_lines": sahl_lines,
        "pages": PAGE_RE.findall(main_text),
        "full_tree": not missing_standard and len(files) >= 30,
        "missing_standard": missing_standard,
        "missing_minimum": missing_minimum,
        "create_command": f"python3 sahlc.py new my-{name} --template {name}",
    }


def build_catalog(root=ROOT):
    """يرجع dict الكتالوج كامل: مسجل/على القرص/فروق صادقة."""
    from sahl_lang.scaffolder import TEMPLATES
    templates_dir = os.path.join(root, "templates")
    on_disk = sorted(d for d in os.listdir(templates_dir)
                     if os.path.isdir(os.path.join(templates_dir, d))) \
        if os.path.isdir(templates_dir) else []
    entries = []
    for name in TEMPLATES:
        entry = describe_template(name, templates_dir)
        if entry is None:
            entries.append({"name": name, "on_disk": False,
                            "variant_only": True,
                            "create_command":
                                f"python3 sahlc.py new my-{name} "
                                f"--template {name}"})
        else:
            entry["on_disk"] = True
            entry["variant_only"] = False
            entries.append(entry)
    unregistered = [d for d in on_disk if d not in TEMPLATES]
    problems = []
    for entry in entries:
        if entry.get("missing_minimum"):
            problems.append(
                f"{entry['name']}: ناقص حد أدنى {entry['missing_minimum']}")
    for name in unregistered:
        problems.append(f"{name}: مجلد قالب مش مسجل في scaffolder")
    return {
        "registered": len(TEMPLATES),
        "on_disk": len(on_disk),
        "full_tree": sum(1 for e in entries if e.get("full_tree")),
        "variant_only": [e["name"] for e in entries
                         if e.get("variant_only")],
        "unregistered_dirs": unregistered,
        "problems": problems,
        "templates": entries,
    }


def main(argv):
    only = ""
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 >= len(argv):
            print("استخدام: template_catalog.py [--json] [--only NAME] "
                  "[--check]")
            return 2
        only = argv[idx + 1]
    catalog = build_catalog()
    if only:
        catalog["templates"] = [e for e in catalog["templates"]
                                if e["name"] == only]
        if not catalog["templates"]:
            print(f"قالب مش معروف: {only}")
            return 2
    if "--json" in argv:
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
    else:
        print(f"قوالب مسجلة: {catalog['registered']} — على القرص: "
              f"{catalog['on_disk']} — شجرة كاملة: {catalog['full_tree']}")
        if catalog["variant_only"]:
            print("من variant بس (مفيش مجلد templates/): " +
                  ", ".join(catalog["variant_only"]))
        for e in catalog["templates"]:
            if e.get("variant_only"):
                print(f"- {e['name']}: variant بس — {e['create_command']}")
                continue
            mark = "كاملة" if e["full_tree"] else "أخف"
            print(f"- {e['name']} ({e['title_ar']}): {e['files']} ملف، "
                  f"{e['sahl_files']} سهل/{e['sahl_lines']} سطر، "
                  f"صفحات {len(e['pages'])}، شجرة {mark}")
            if e["missing_standard"]:
                print(f"    ناقص عن القياسي: "
                      f"{', '.join(e['missing_standard'])}")
        for problem in catalog["problems"]:
            print("مشكلة:", problem)
    if "--check" in argv and catalog["problems"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
