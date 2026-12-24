"""اختبارات موجة 40 — مثلثات/لوغاريتمات رياضيات بتكافؤ مفسر/Java
(كانت فجوة جذرية: stdlib بتحسب لوغاريتم2 بالتنصيف) + أداة تدقيق
الشاشات الميتة والتنقل الديناميكي. شاملة فاز للأداة: مانيفست
بايظ، بايتات عشوائية، تعليقات ونصوص فيها كلمة تنقل، ومجلد مفقود.
"""
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import dead_screen_audit  # noqa: E402
from sahl_lang.codegen import BUILTINS, STD_ARITY, transpile  # noqa: E402
from sahl_lang.errors import SahlError  # noqa: E402
from sahl_lang.interpreter import Interpreter  # noqa: E402
from sahl_lang.project import find_toolchain  # noqa: E402
from sahl_lang.stdlib_registry import FUNCTION_DOCS, make_modules  # noqa: E402

MATH40 = {
    "جيب": "sin", "جيب_تمام": "cos", "ظل": "tan",
    "قوس_جيب": "asin", "قوس_جيب_تمام": "acos", "قوس_ظل": "atan",
    "قوس_ظل2": "atan2", "جيب_زائدي": "sinh",
    "جيب_تمام_زائدي": "cosh", "ظل_زائدي": "tanh",
    "لوغاريتم": "log", "لوغاريتم10": "log10", "لوغاريتم2": "log2",
    "اسي": "exp", "أسي": "exp", "جذر_تكعيبي": "cbrt",
    "وتر": "hypot", "حول_لدرجات": "toDegrees",
    "حول_لراديان": "toRadians",
}


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue().strip()


def run_num(expr):
    return float(run(f"استورد رياضيات\nاطبع {expr}"))


class TrigLogInterpreterTest(unittest.TestCase):
    def test_values(self):
        cases = [
            ("جيب(حول_لراديان(90))", 1.0),
            ("جيب_تمام(0)", 1.0),
            ("ظل(حول_لراديان(45))", 1.0),
            ("حول_لدرجات(قوس_جيب(1))", 90.0),
            ("حول_لدرجات(قوس_جيب_تمام(0))", 90.0),
            ("حول_لدرجات(قوس_ظل(1))", 45.0),
            ("حول_لدرجات(قوس_ظل2(1، -1))", 135.0),
            ("جيب_زائدي(0)", 0.0),
            ("جيب_تمام_زائدي(0)", 1.0),
            ("ظل_زائدي(0)", 0.0),
            ("لوغاريتم(أويلر)", 1.0),
            ("لوغاريتم(8، 2)", 3.0),
            ("لوغاريتم10(1000)", 3.0),
            ("لوغاريتم2(1024)", 10.0),
            ("اسي(1)", math.e),
            ("أسي(0)", 1.0),
            ("جذر_تكعيبي(-8)", -2.0),
            ("وتر(3، 4)", 5.0),
            ("حول_لراديان(180)", math.pi),
            ("باي", math.pi),
            ("أويلر", math.e),
            # هوية: جيب² + جيب_تمام² = 1 لأي زاوية
            ("جيب(0.7) * جيب(0.7) + جيب_تمام(0.7) * جيب_تمام(0.7)",
             1.0),
            # وتر بأرقام ضخمة من غير فيض وسيط
            ("وتر(3e200، 4e200) / 1e200", 5.0),
        ]
        for expr, expected in cases:
            with self.subTest(expr=expr):
                self.assertAlmostEqual(run_num(expr), expected,
                                       places=9)

    def test_domain_and_type_errors_arabic(self):
        cases = [
            ("قوس_جيب(2)", "بين -1 و1"),
            ("قوس_جيب_تمام(-1.5)", "بين -1 و1"),
            ("لوغاريتم(0)", "صفر أو سالب"),
            ("لوغاريتم10(-5)", "صفر أو سالب"),
            ("لوغاريتم2(0)", "صفر أو سالب"),
            ("لوغاريتم(8، 1)", "الأساس لازم يكون موجب ومش 1"),
            ("لوغاريتم(8، -2)", "الأساس لازم يكون موجب ومش 1"),
            ("جيب(\"نص\")", "بتاخد رقم واحد بس"),
            ("جيب(صح)", "بتاخد رقم واحد بس"),
            ("جيب()", "بتاخد رقم واحد بس"),
            ("جيب(1، 2)", "بتاخد رقم واحد بس"),
            ("وتر(1)", "بتاخد رقمين بس"),
            ("قوس_ظل2(1)", "بتاخد رقمين بس"),
            ("اسي(10000)", "الناتج كبير قوي"),
            ("جيب_تمام_زائدي(10000)", "الناتج كبير قوي"),
        ]
        for expr, needle in cases:
            with self.subTest(expr=expr):
                with self.assertRaises(SahlError) as ctx:
                    run(f"استورد رياضيات\nاطبع {expr}")
                self.assertIn(needle, str(ctx.exception))

    def test_parity_tables_and_java_source(self):
        mods = make_modules()["رياضيات"]
        with open(os.path.join(
                ROOT, "runtime/com/sahl/runtime/SahlRT.java"),
                encoding="utf-8") as f:
            java = f.read()
        for name, method in MATH40.items():
            with self.subTest(name=name):
                self.assertIn(name, mods)
                self.assertEqual(BUILTINS[name], f"SahlRT.{method}")
                self.assertEqual(STD_ARITY[name][2],
                                 f"SahlRT.{method}")
                self.assertIn(f"Object {method}(", java)
        for name in MATH40:
            if name != "أسي":  # بديل همزة، توثيقه مع اسي
                self.assertIn(name, FUNCTION_DOCS)
        # رسائل النطاق نفسها حرفياً في Java (تكافؤ مش تقريب)
        for needle in ("بين -1 و1", "صفر أو سالب",
                       "الأساس لازم يكون موجب ومش 1",
                       "الناتج كبير قوي",
                       "«جذر» لعدد سالب مالهاش ناتج حقيقي"):
            self.assertIn(needle, java)

    def test_codegen_calls_and_arity(self):
        src = ("استورد رياضيات\n"
               "تطبيق \"حاسبة\" { صفحة \"الرئيسية\" { "
               "وصف نص(جيب(حول_لراديان(30)) + لوغاريتم(8، 2) "
               "+ وتر(3، 4) + أويلر) } }\n")
        java, _name, _perms = transpile(src)
        for needle in ("SahlRT.sin(", "SahlRT.toRadians(",
                       "SahlRT.log(", "SahlRT.hypot(", "Math.E"):
            self.assertIn(needle, java)
        with self.assertRaises(SahlError):
            transpile("استورد رياضيات\nاطبع جيب(1، 2)\n")
        with self.assertRaises(SahlError):
            transpile("استورد رياضيات\nاطبع وتر(1)\n")

    def test_host_jvm_parity(self):
        javac, _keytool, sdk = find_toolchain()
        android_jar = os.path.join(
            sdk, "platforms", "android-34", "android.jar")
        java_bin = os.path.join(os.path.dirname(javac), "java")
        if not (os.path.exists(javac)
                and os.path.exists(android_jar)
                and os.path.exists(java_bin)):
            self.skipTest("مفيش toolchain أندرويد هنا")
        main = """
import com.sahl.runtime.SahlRT;
public class Main40 {
    static void p(String label, Object v) {
        System.out.println(label + "=" + v);
    }
    static void err(String label, Runnable r) {
        try { r.run(); System.out.println(label + "=NO-ERROR"); }
        catch (RuntimeException e) {
            System.out.println(label + "!" + e.getMessage());
        }
    }
    public static void main(String[] args) {
        p("sin90", SahlRT.sin(Math.toRadians(90)));
        p("log82", SahlRT.log(8L, 2L));
        p("log10", SahlRT.log10(1000L));
        p("hypot", SahlRT.hypot(3L, 4L));
        p("cbrt", SahlRT.cbrt(-8L));
        p("atan2", Math.toDegrees(
            ((Number) SahlRT.atan2(1L, -1L)).doubleValue()));
        err("asin", () -> SahlRT.asin(2L));
        err("log0", () -> SahlRT.log(0L));
        err("logbase", () -> SahlRT.log(8L, 1L));
        err("sinbool", () -> SahlRT.sin(Boolean.TRUE));
        err("exp", () -> SahlRT.exp(10000L));
        err("sqrtneg", () -> SahlRT.sqrt(-1L));
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "Main40.java"), "w",
                      encoding="utf-8") as f:
                f.write(main)
            # SahlSecurityConfig بتتولد لكل تطبيق؛ بديل فاضي للتجميع
            stub_dir = os.path.join(tmp, "com", "sahl", "runtime")
            os.makedirs(stub_dir)
            with open(os.path.join(stub_dir,
                                   "SahlSecurityConfig.java"),
                      "w", encoding="utf-8") as f:
                f.write("package com.sahl.runtime;\n"
                        "public final class SahlSecurityConfig {\n"
                        "    public static final String[][] PINS ="
                        " new String[0][];\n}\n")
            runtime = os.path.join(ROOT, "runtime/com/sahl/runtime")
            comp = subprocess.run(
                [javac, "-encoding", "UTF-8", "-cp", android_jar,
                 "-d", tmp,
                 os.path.join(runtime, "SahlRT.java"),
                 os.path.join(runtime, "SahlSecure.java"),
                 os.path.join(stub_dir, "SahlSecurityConfig.java"),
                 os.path.join(tmp, "Main40.java")],
                capture_output=True, text=True, timeout=180)
            self.assertEqual(comp.returncode, 0, comp.stderr)
            out = subprocess.run(
                [java_bin, "-cp", tmp + os.pathsep + android_jar,
                 "Main40"],
                capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
        lines = dict(
            line.split("=", 1) if "=" in line
            else line.split("!", 1)
            for line in out.stdout.strip().splitlines())
        self.assertAlmostEqual(float(lines["sin90"]), 1.0, places=9)
        self.assertAlmostEqual(float(lines["log82"]), 3.0, places=9)
        self.assertAlmostEqual(float(lines["log10"]), 3.0, places=9)
        self.assertAlmostEqual(float(lines["hypot"]), 5.0, places=9)
        self.assertAlmostEqual(float(lines["cbrt"]), -2.0, places=9)
        self.assertAlmostEqual(float(lines["atan2"]), 135.0, places=9)
        self.assertIn("بين -1 و1", lines["asin"])
        self.assertIn("صفر أو سالب", lines["log0"])
        self.assertIn("الأساس لازم يكون موجب ومش 1", lines["logbase"])
        self.assertIn("بتاخد رقم واحد بس", lines["sinbool"])
        self.assertIn("الناتج كبير قوي", lines["exp"])
        self.assertIn("مالهاش ناتج حقيقي", lines["sqrtneg"])


def write(root, rel, content):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(content, bytes) else "w"
    with open(path, mode, **({} if mode == "wb"
                             else {"encoding": "utf-8"})) as f:
        f.write(content)
    return path


def make_project(tmp, main=None, manifest="default", extra=None):
    proj = os.path.join(tmp, "proj")
    os.makedirs(proj)
    if manifest == "default":
        write(proj, "sahl.json", json.dumps(
            {"name": "proj", "package": "com.example.proj",
             "entry": "src/main.sahl", "version": "1.0.0"},
            ensure_ascii=False))
    elif manifest is not None:
        write(proj, "sahl.json", manifest)
    write(proj, "src/main.sahl", main if main is not None else (
        'تطبيق "proj" {\n'
        '    صفحة "الرئيسية" ايقونة "home" { زر "افتح" { تنقل "التفاصيل" } }\n'
        '    صفحة "التفاصيل" ايقونة "info" { وصف "حارس تنقل وصف نصي" }\n'
        '    صفحة "المهجورة" ايقونة "star" { وصف "محدش بيفتحها" }\n'
        '    شريط_تنقل {\n'
        '        عنصر_تنقل "الرئيسية" ايقونة "home"\n'
        '    }\n'
        '}\n'))
    for rel, content in (extra or {}).items():
        write(proj, rel, content)
    return proj


def run_cli(*args):
    return subprocess.run(
        [sys.executable,
         os.path.join(ROOT, "tools", "dead_screen_audit.py"), *args],
        capture_output=True, text=True, timeout=60)


class DeadScreenAuditTest(unittest.TestCase):
    def test_dead_reachable_and_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(make_project(tmp))
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["dead"], ["المهجورة"])
            self.assertEqual(set(result["reachable"]),
                             {"الرئيسية", "التفاصيل"})
            self.assertEqual(result["dynamic_sites"], [])
            home = result["pages"][0]
            self.assertIn("أول صفحة في ملف الدخول (الرئيسية)",
                          home["reachable_by"])

    def test_all_literal_routes(self):
        main = (
            'تطبيق "x" {\n'
            '    صفحة "الرئيسية" { }\n'
            '    صفحة "أ" { }\n    صفحة "ب" { }\n'
            '    صفحة "ج" { }\n    صفحة "د" { }\n'
            '    صفحة "هـ" { }\n'
            '    زر "1" { تنقل_بدون_رجوع "أ" }\n'
            '    زر "2" { ارجع_لـ("ب") }\n'
            '    زر "3" { تنقل_مع("ج"، {"معرف": 1}) }\n'
            '    زر "4" { تنقل("د") }\n'
            '    عرف_رابط_عميق("x://open", "هـ")\n'
            '    حارس_تنقل("الرئيسية"، دالة(م، هـ، ع) { رجع صح })\n'
            '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(
                make_project(tmp, main=main))
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["dead"], [])
            self.assertEqual(len(result["reachable"]), 6)

    def test_guard_alone_is_not_reachable(self):
        main = ('تطبيق "x" {\n    صفحة "الرئيسية" { }\n'
                '    صفحة "الخزنة" { }\n'
                '    حارس_تنقل("الخزنة"، دالة(م، هـ، ع) { رجع صح })\n'
                '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(
                make_project(tmp, main=main))
            self.assertEqual(result["dead"], ["الخزنة"])

    def test_dynamic_navigation_marks_maybe(self):
        main = ('تطبيق "x" {\n    صفحة "الرئيسية" { }\n'
                '    صفحة "أ" { }\n    صفحة "ب" { }\n'
                '    متغير هدف = "أ"\n'
                '    زر "افتح" { تنقل(هدف) }\n'
                '    زر "تاني" { تنقل "صفحة " + هدف }\n'
                '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(
                make_project(tmp, main=main))
            self.assertEqual(result["dead"], [])
            self.assertEqual(set(result["maybe_dynamic"]), {"أ", "ب"})
            self.assertEqual(len(result["dynamic_sites"]), 2)

    def test_interpolated_and_name_list_maybe_dynamic(self):
        main = ('تطبيق "x" {\n    صفحة "الرئيسية" { }\n'
                '    صفحة "تقارير" { }\n'
                '    متغير صفحات = ["تقارير"]\n'
                '    زر "افتح" { تنقل "$هدف" }\n'
                '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(
                make_project(tmp, main=main))
            self.assertEqual(result["dead"], [])
            self.assertEqual(result["maybe_dynamic"], ["تقارير"])
            self.assertEqual(len(result["dynamic_sites"]), 1)

    def test_broken_target_and_duplicate(self):
        main = ('تطبيق "x" {\n    صفحة "الرئيسية" { }\n'
                '    صفحة "الرئيسية" { }\n'
                '    زر "غلط" { تنقل "مش_موجودة" }\n'
                '    عنصر_تنقل "شبح" ايقونة "home"\n'
                '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp, main=main)
            result = dead_screen_audit.audit_screens(proj)
            self.assertFalse(result["ok"])
            self.assertEqual(
                {b["name"] for b in result["broken_targets"]},
                {"مش_موجودة", "شبح"})
            self.assertEqual(
                [d["name"] for d in result["duplicates"]],
                ["الرئيسية"])
            self.assertEqual(run_cli(proj).returncode, 1)

    def test_comments_and_prose_ignored(self):
        main = ('# صفحة "وهمية" وتنقل "وهمية"\n'
                'تطبيق "x" {\n    صفحة "الرئيسية" { '
                'وصف "حارس تنقل ورابط عميق" }\n'
                '    متغير س = نص(معامل_تنقل("معرف"))\n'
                '}\n')
        with tempfile.TemporaryDirectory() as tmp:
            result = dead_screen_audit.audit_screens(
                make_project(tmp, main=main))
            self.assertTrue(result["ok"], result)
            self.assertEqual([p["name"] for p in result["pages"]],
                             ["الرئيسية"])
            self.assertEqual(result["dynamic_sites"], [])

    def test_cli_json_strict_usage_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(tmp)
            ok = run_cli(proj, "--json")
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["dead"],
                             ["المهجورة"])
            self.assertEqual(run_cli(proj, "--strict").returncode, 1)
            self.assertEqual(run_cli().returncode, 2)
            self.assertEqual(run_cli("/no/such/dir").returncode, 1)

    def test_fuzz_broken_manifest_and_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = make_project(
                tmp, manifest="{مش جيسون",
                extra={"src/junk.sahl": bytes(range(256)) * 8,
                       "build/gen.sahl": 'صفحة "مولدة" { }\n'})
            result = dead_screen_audit.audit_screens(proj)
            self.assertEqual(result["entry"], "src/main.sahl")
            self.assertNotIn(
                "مولدة", [p["name"] for p in result["pages"]])
            self.assertEqual(result["dead"], ["المهجورة"])

    def test_real_flagship_clean(self):
        result = dead_screen_audit.audit_screens(
            os.path.join(ROOT, "examples", "flagship-yawmy-pro"))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["dead"], [])
        self.assertEqual(result["dynamic_sites"], [])
        self.assertEqual(len(result["pages"]), 7)


if __name__ == "__main__":
    unittest.main()
