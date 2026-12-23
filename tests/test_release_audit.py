#!/usr/bin/env python3
# اختبارات تدقيق الإصدار (موجة 5): قواعد EBNF متحقق منها من المحلل،
# تدقيق APK (صلاحيات/debuggable/minSdk/توقيع)، SBOM لكل الأمثلة،
# واكتمال SPEC. شغلها: python3 tests/test_release_audit.py
import glob
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from audit_apks import audit_apk, collect_apks, parse_axml  # noqa: E402
from sahl_lang.keywords import KEYWORDS  # noqa: E402
from sahl_lang.lexer import tokenize  # noqa: E402
from sahl_lang.native_security import generate_sbom  # noqa: E402
from sahl_lang.parser import Parser  # noqa: E402

passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def parse(src):
    return Parser(tokenize(src)).parse()


GRAMMAR = open(os.path.join(ROOT, "docs", "grammar.ebnf"),
               encoding="utf-8").read()
# شيل التعليقات قبل تحليل الإنتاجات
GRAMMAR_CODE = re.sub(r"\(\*.*?\*\)", "", GRAMMAR, flags=re.S)


def t_grammar_all_keywords():
    for word in KEYWORDS:
        assert f'"{word}"' in GRAMMAR, f"كلمة محجوزة ناقصة في القواعد: {word}"


def t_grammar_nonterminals_defined():
    defined = set(re.findall(r"(?m)^([a-z][a-z0-9-]*)\s*=", GRAMMAR_CODE))
    assert len(defined) > 80, len(defined)
    body = re.sub(r'"[^"]*"', "", GRAMMAR_CODE)
    body = re.sub(r"\?[^?]*\?", "", body)  # special sequences
    referenced = set(re.findall(r"\b([a-z][a-z0-9]*(?:-[a-z0-9]+)+)\b", body))
    missing = referenced - defined
    assert not missing, f"non-terminals مش معرفة: {sorted(missing)}"


def t_grammar_samples_parse():
    samples = {
        "let": 'متغير س: رقم = 5 ثابت ص = "أ$س و${س + 1}" اطبع س، ص',
        "control": "لو س > 1 { اطبع 1 } ولا لو س == 1 { } ولا { } "
                   "طالما س < 9 { س += 1 لو س == 5 { اقطع } ولا { كمل } } "
                   "كرر i من 1 الى 10 خطوة 2 { اطبع i } "
                   "كرر ع في 1..3 { اطبع ع } كرر ع في 1..<3 { }",
        "fun": "دالة حيي(الاسم: نص = \"ضيف\") { رجع \"أهلا \" + الاسم } "
               "متغير ف = غير_متزامن دالة(س) { رجع س * 2 } "
               "اطبع حيي(الاسم: \"سارة\")",
        "class": "مختوم صنف نتيجة(نجاح، فشل) { صنف نجاح يرث نتيجة { } } "
                 "واجهة شكل { دالة مساحة(): رقم } "
                 "صنف مربع ينفذ شكل { متغير ضلع = 2 "
                 "دالة مساحة(): رقم { رجع نفسه.ضلع ** 2 } } "
                 "تعداد لون { أحمر = 1، أخضر } "
                 "صنف_بيانات نقطة(س: رقم = 0، ص: رقم = 0) "
                 "اسم_نوع أسماء = قائمة<نص>",
        "generics": "صنف صندوق<منتج نوع يرث حيوان> { متغير قيمة: نوع؟ } "
                    "دالة هوية<نوع: حيوان>(س: نوع): نوع { رجع س } "
                    "اطبع هوية<كلب>(كلب())",
        "extension": "دالة نص.كبر() { رجع نفسه + \"!\" } "
                     "امتداد دالة قائمة<رقم>.أول_أو_صفر { رجع 0 } "
                     "@وسم(\"قيمة\", مستوى = 3) دالة معلمة() { }",
        "match": "طابق س { حالة 1 أو 2 => اطبع \"صغير\" "
                 "حالة 3..9 لو س > 5 { اطبع \"وسط\" } حالة _ => اطبع \"كبير\" } "
                 "متغير نتيجة_طابق = طابق س { حالة [أ، ب] => أ حالة لون.أحمر => 1 "
                 "حالة رقم ن => ن حالة _ => 0 }",
        "errors": "حاول { ارمي \"غلط\" } امسك خطأ { اطبع خطأ } اخيرا { } "
                  "استورد رياضيات استورد \"screens/home.sahl\"",
        "exprs": "متغير أ = س?.طول ?: 0 متغير ب = س > 0 ? \"موجب\" : \"لا\" "
                 "متغير ج = ق[1:3] متغير د = ق[::-1] متغير ه = 2 ** 3 ** 2 "
                 "متغير واو = -2 ** 2 متغير ز = 1 <= س <= 10 و مش غلط او صح "
                 "متغير ح = {\"م\": [1، 2،]} متغير ط = فاضي",
        "concurrency": "نطاق_متزامن { اطلق دالة() { نام(10) } اطلق { اطبع 1 } } "
                       "متغير م = اطلق شغل() متغير ن = انتظر م الغاء م "
                       "متغير ق = نطاق_متزامن { رجع 3 }",
        "ui": 'تطبيق "اسمي" { صلاحية "اهتزاز" سمة "calm-light" '
              'صفحة "الرئيسية" ايقونة "home" { بطاقة { عنوان "أهلا" وصف "نص" '
              'صف { زر "زوّد" ايقونة "add" { تنبيه "تمام" } } مسافة 16 } } '
              'شريط_تنقل { عنصر_تنقل "الرئيسية" ايقونة "home" } '
              'حوار "متأكد؟" "هتمسح" { زر "أيوه" { } } شيت "خيارات" { '
              'عنصر_قائمة "مشاركة" ايقونة "share" { } } بحث "دور" '
              'بروفايل "مصطفى" "مطور" شريحة "الكل" { } فاصل شارة "جديد" '
              'قائمة { عنصر_قائمة "عنصر" { } } درج { } تبويبات { } '
              'مجموعة "إعدادات" { زجاجية { متدرجة { } } } '
              'حرك "ظهور" { عمود { متحرك "نجاح" } } تنقل "الإعدادات" ارجع }',
        "assign": "س = 1 س += 2 ق[0] = 3 س?.قيمة = 5 الغاء = 7 اطبع الغاء",
    }
    for name, src in samples.items():
        stmts = parse(src)
        assert stmts, name


def t_grammar_node_kinds_documented():
    # كل نوع عقدة بيطلعه المحلل مذكور في تعليقات القواعد
    src = open(os.path.join(ROOT, "sahl_lang", "parser.py"),
               encoding="utf-8").read()
    kinds = set(re.findall(r'\(\"([a-z_]+)\"', src))
    kinds |= {"safe_call", "safe_index", "safe_slice", "index", "slice",
              "call", "bin", "unary", "var", "num", "str", "interp"}
    missing = [k for k in sorted(kinds) if f'"{k}"' not in GRAMMAR]
    assert not missing, f"أنواع عقد مش موثقة في القواعد: {missing}"


def t_audit_dist_apks():
    apks = collect_apks([os.path.join(ROOT, "dist")])
    assert len(apks) >= 14, apks
    for apk in apks:
        r = audit_apk(apk)
        assert r["package"], apk
        assert r["min_sdk"] == 26, (apk, r["min_sdk"])
        assert r["target_sdk"] == 34, (apk, r["target_sdk"])
        assert r["debuggable"] is False, apk
        assert r["signature_schemes"], apk
        assert r["dex_files"], apk
        assert not r["problems"], (apk, r["problems"])
        assert r["supports_rtl"] is True, apk


def t_audit_release_apks():
    rel = os.path.join(ROOT, "dist", "release")
    apks = collect_apks([rel]) if os.path.isdir(rel) else []
    assert len(apks) >= 11, f"release APKs ناقصة: {apks}"
    for apk in apks:
        r = audit_apk(apk)
        assert r["version_code"] and r["version_name"], apk
        assert r["debuggable"] is False and not r["problems"], apk
        assert "v2" in r["signature_schemes"], apk


def t_axml_parser_rejects_garbage():
    try:
        parse_axml(b"not a manifest")
    except ValueError:
        return
    raise AssertionError("كان لازم يرفض")


def t_sbom_all_examples():
    projects = sorted(glob.glob(os.path.join(ROOT, "examples", "*",
                                             "sahl.json")))
    assert len(projects) >= 14, projects
    for cfg in projects:
        project = os.path.dirname(cfg)
        sbom = generate_sbom(project)
        assert sbom["bomFormat"] == "CycloneDX", project
        refs = [c["bom-ref"] for c in sbom["components"]]
        assert len(refs) == len(set(refs)), project
        assert any(r.startswith("sahl-runtime:") for r in refs), project
        runtime = [c for c in sbom["components"]
                   if c["name"] == "sahl-runtime"][0]
        assert runtime["licenses"][0]["license"]["id"] == "MIT"
        assert sbom["dependencies"][0]["dependsOn"] == refs, project
        saved = os.path.join(project, "sbom.cdx.json")
        assert os.path.isfile(saved), f"SBOM مش محفوظ: {saved}"
        json.load(open(saved, encoding="utf-8"))


def t_sbom_known_licenses():
    lottie = generate_sbom(os.path.join(ROOT, "examples", "lottie-proof"))
    by_name = {c["name"]: c for c in lottie["components"]}
    assert by_name["lottie"]["licenses"][0]["license"]["id"] == "Apache-2.0"
    noor = generate_sbom(os.path.join(ROOT, "examples", "ai-chat"))
    fonts = [c for c in noor["components"] if c["name"] == "bundled-fonts"]
    assert fonts and fonts[0]["licenses"][0]["license"]["id"] == "OFL-1.1"


def t_spec_complete():
    spec = open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8").read()
    for needle in ("grammar.ebnf", "نطاق_متزامن", "#صارم", "قناة", "تدفق",
                   "منتج", "جيسون", "وصف_وصول", "supportsRtl",
                   "ويدجت", "خدمة_خلفية", "عمل_مجدول", "بصمة_حيوية",
                   "release", "R8", "ناتيف", "احفظ_آمن", "CycloneDX",
                   "release-sizes.md", "release-audit.md"):
        assert needle in spec, f"SPEC ناقصه: {needle}"
    sections = re.findall(r"(?m)^## (\d+)\.", spec)
    assert sections == [str(i) for i in range(1, len(sections) + 1)], sections
    assert "لسه مفيش: وراثة" not in spec  # حد قديم اتجاوزه 0.7


def t_a11y_i18n_runtime():
    ui = open(os.path.join(ROOT, "runtime", "com", "sahl", "runtime",
                           "SahlUI.java"), encoding="utf-8").read()
    for needle in ("setContentDescription", "setAccessibilityHeading",
                   "ANIMATOR_DURATION_SCALE", "isRtlTitle",
                   "LAYOUT_DIRECTION_RTL", "LAYOUT_DIRECTION_LTR",
                   "setMinHeight(dp(c, 48))"):
        assert needle in ui, needle
    project = open(os.path.join(ROOT, "sahl_lang", "project.py"),
                   encoding="utf-8").read()
    assert 'android:supportsRtl="true"' in project


def t_release_sizes_doc():
    doc = open(os.path.join(ROOT, "docs", "release-sizes.md"),
               encoding="utf-8").read()
    for name in ("Masroufaty", "Noor", "SahlBank", "SahlBrowser",
                 "SahlDevStudio", "SahlFiles", "SahlGame", "SahlMaps",
                 "SahlMusic", "SahlPro", "SahlStore", "Showcase", "Yawmy",
                 "SahlStudio"):
        assert name in doc, name


def t_user_class_shadowing_builtin_type():
    # صنف مهمة (زي يومي) كان بيولد case مكررة وjavac بيرفض البناء
    from transpiler import transpile
    java, _name, _perms = transpile(
        'صنف مهمة { متغير عنوان = "x" }\nتطبيق "تجربة" { عنوان "أهلا" }',
        "com.example.t")
    assert java.count('case "مهمة"') == 1
    assert 'case "task"' in java  # اسم المدمج الإنجليزي لسه شغال


if __name__ == "__main__":
    for name, fn in sorted({k: v for k, v in globals().items()
                            if k.startswith("t_")}.items()):
        check(name, fn)
    print(f"\n{passed} ناجح، {failed} فاشل")
    sys.exit(1 if failed else 0)
