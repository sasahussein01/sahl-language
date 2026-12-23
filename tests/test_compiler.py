#!/usr/bin/env python3
# اختبارات مترجم سهل v0.4: ملفات متعددة، مشاريع، مكونات، تنقل، سمة
# شغلها: python3 tests/test_compiler.py
import io
import json
import os
import re
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError, VERSION  # noqa: E402
from sahl_lang.project import (build_apk, check_target, export_project,  # noqa: E402
                               load_config, load_program, preview_metadata,
                               write_preview)
from sahl_lang.scaffolder import create_project, gallery_source  # noqa: E402
from sahl_lang.semantic import analyze  # noqa: E402
from sahl_lang import Parser, tokenize  # noqa: E402
from transpiler import transpile  # noqa: E402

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


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run_file(path):
    out = io.StringIO()
    Interpreter(out=out).run_file(path)
    return out.getvalue()


def t_version():
    assert VERSION == "1.3.0", VERSION


def t_multi_file():
    with tempfile.TemporaryDirectory() as d:
        write(f"{d}/lib/math2.sahl", "دالة ضعف(س) { رجع س * 2 }\nمتغير ثابت_سري = 21\n")
        write(f"{d}/lib/ui.sahl",
              'استورد "math2.sahl"\n'
              'دالة بطاقة_نتيجة() { بطاقة { عنوان نص(ضعف(ثابت_سري)) } }\n')
        write(f"{d}/main.sahl",
              'استورد رياضيات\nاستورد "lib/ui.sahl"\nاستورد "lib/math2.sahl"\n'
              'تطبيق "تجربة" { بطاقة_نتيجة() عنوان نص(جذر(81)) }\n')
        out = run_file(f"{d}/main.sahl")
        assert "42" in out and "9" in out, out
        program = load_program(f"{d}/main.sahl")
        assert len(program.files) == 3, program.files  # math2 مرة واحدة رغم استيراده مرتين
        java, name, _ = transpile(open(f"{d}/main.sahl", encoding="utf-8").read(),
                                  base_dir=d)
        assert name == "تجربة"
        assert "SahlUI.currentRoot()" in java  # دالة مكون من ملف مستورد
        assert "SahlUI.card(SahlUI.currentRoot())" in java


def t_cycle_and_missing():
    with tempfile.TemporaryDirectory() as d:
        write(f"{d}/a.sahl", 'استورد "b.sahl"\nاطبع 1\n')
        write(f"{d}/b.sahl", 'استورد "a.sahl"\n')
        try:
            load_program(f"{d}/a.sahl")
            raise AssertionError("كان لازم دورة استيراد")
        except SahlError as e:
            assert "دورة" in str(e), e
        write(f"{d}/c.sahl", 'استورد "مش_موجود.sahl"\n')
        try:
            load_program(f"{d}/c.sahl")
            raise AssertionError("كان لازم ملف مش موجود")
        except SahlError as e:
            assert "مش لاقي" in str(e), e


def t_semantic():
    def errors(code):
        return analyze(Parser(tokenize(code)).parse())
    assert any("مكرر" in str(e) for e in errors(
        "دالة س() { رجع 1 }\nدالة س() { رجع 2 }"))
    assert any("استيراد مجهول" in str(e) for e in errors("استورد سحر"))
    assert any("تطبيق" in str(e) for e in errors(
        'تطبيق "أ" { }\nتطبيق "ب" { }'))
    assert any("النوع غلط" in str(e) for e in errors('متغير س: رقم = "نص"'))
    assert any("نوع مش معروف" in str(e) for e in errors("متغير س: سحر = 5"))
    assert any("صفحة مكررة" in str(e) for e in errors(
        'تطبيق "أ" { صفحة "الرئيسية" { } صفحة "الرئيسية" { } }'))
    assert any("صفحة مش موجودة" in str(e) for e in errors(
        'تطبيق "أ" { صفحة "الرئيسية" { زر "روح" { تنقل "السرية" } } }'))
    assert any("سمة مش معروفة" in str(e) for e in errors('سمة "نيون"'))
    assert any("حركة مش معروفة" in str(e) for e in errors(
        'تطبيق "أ" { حرك "انفجار" { عنوان "س" } }'))
    assert not errors('تطبيق "أ" { صفحة "الرئيسية" { عنوان "أهلا" } }')


def t_imported_app_project_mode():
    with tempfile.TemporaryDirectory() as d:
        write(f"{d}/src/main.sahl", 'استورد "screen.sahl"\nتطبيق "أ" { عنوان "س" }\n')
        write(f"{d}/src/screen.sahl", 'تطبيق "ب" { عنوان "ص" }\n')
        write(f"{d}/sahl.json", json.dumps(
            {"name": "أ", "package": "com.mostafa.a", "entry": "src/main.sahl"}))
        _t, _p, errors = check_target(d)
        assert any("المستوردة" in str(e) for e in errors), errors


def t_scaffolder():
    with tempfile.TemporaryDirectory() as d:
        for template in ("app", "expenses", "todo", "calculator"):
            dest = create_project(f"proj_{template}", template=template, parent=d)
            for rel in ("sahl.json", "README.md", "src/main.sahl",
                        "src/screens/home.sahl", "src/screens/settings.sahl",
                        "src/components/header.sahl", "src/services/storage.sahl",
                        "src/models/item.sahl", "src/themes/theme.sahl",
                        "assets/icon.svg", "tests/smoke.sahl", "docs/architecture.md",
                        "config/app.example.json", ".github/workflows/build.yml"):
                assert os.path.isfile(os.path.join(dest, rel)), (template, rel)
            cfg = load_config(dest)
            assert cfg.package == f"com.mostafa.proj{template}", cfg.package
            assert cfg.hot_reload["enabled"] is True
            _t, program, errors = check_target(dest)
            assert not errors, errors
            assert len(program.files) >= 6, program.files
            out = run_file(dest)
            assert "[صفحة: الرئيسية]" in out and "[شريط تنقل" in out, out
            java, _name, _perms = transpile(
                open(os.path.join(dest, "src/main.sahl"), encoding="utf-8").read(),
                base_dir=os.path.join(dest, "src"), theme=cfg.theme,
                project_mode=True)
            assert "SahlUI.page(root" in java and "SahlUI.bottomNav(root" in java
            assert "SahlUI.currentRoot()" in java


def t_project_config_validation():
    with tempfile.TemporaryDirectory() as d:
        write(f"{d}/sahl.json", '{"package": "غلط"}')
        try:
            load_config(d)
            raise AssertionError("package غلط كان لازم يترفض")
        except SahlError:
            pass


def t_component_and_theme_codegen():
    java, _n, _p = transpile(
        'سمة { "accent": "#2C6E7F", "background": "#F2F7F8" }\n'
        'دالة ترويسة(اسم) { بطاقة { عنوان اسم زر "تمام" ايقونة "check" { تنبيه "تمام" } } }\n'
        'تطبيق "مكونات" { حرك "نبض" { ترويسة("أهلا") } }')
    assert 'SahlUI.setup(this, "مكونات", SahlUI.themeColors("#2C6E7F", "#F2F7F8", null, null))' in java
    assert "SahlUI.card(SahlUI.currentRoot())" in java
    assert 'SahlUI.animated(root, "نبض")' in java
    assert 'SahlUI.toast("تمام")' in java
    java2, _n, _p = transpile('تطبيق "أ" { عنوان "س" }', theme="night")
    assert 'SahlUI.setup(this, "أ", "night")' in java2


def t_captured_local_promotion():
    # متغير محلي في دالة مكون بيتغير جوه زر -> حقل Java مش local (لامبدا)
    java, _n, _p = transpile(
        'دالة عداد() { متغير العدد = 0 متغير عرض = نص_عرض("0") '
        'زر "زوّد" { العدد += 1 حدث(عرض, نص(العدد)) } }\n'
        'تطبيق "أ" { عداد() }')
    # العدد + عرض حقول بس (مش locals)؛ عدّ الحقول مش كل private Object
    # لأن دالة المكون ومساعد القناة بيطابقوا النص نفسه (موجة 9)
    assert len(re.findall(r"private Object v_\w+;", java)) == 2, java
    assert "        Object v_" not in java, java     # مفيش locals ملتقطة
    assert java.count("= 0L;") >= 1


def t_navigation_dialogs_components():
    code = '''
تطبيق "تنقل" {
    درج { عنصر_قائمة "الرئيسية" ايقونة "home" { تنقل "الرئيسية" } }
    صفحة "الرئيسية" ايقونة "home" {
        بروفايل "مصطفى" "مطور"
        شارة "جديد"
        بحث "دور"
        صف { شريحة "الكل" ايقونة "apps" { تنبيه "الكل" } }
        فاصل
        قائمة { عنصر_قائمة "عنصر" ايقونة "list" { تنقل "التفاصيل" } }
        زر "حوار" { حوار "عنوان" "نص" { زر "تمام" { } زر "إلغاء" { } } }
        شيت "خيارات" { عنصر_قائمة "مشاركة" ايقونة "share" { } }
    }
    صفحة "التفاصيل" ايقونة "info" {
        تبويبات { عنصر_تنقل "الرئيسية" ايقونة "home" عنصر_تنقل "التفاصيل" ايقونة "info" }
        زر "تأكيد" { تأكيد "متأكد؟" "هيتحذف" { زر "أيوه" { تنبيه "اتحذف" } } }
        زر "ارجع" { ارجع }
    }
    شريط_تنقل { عنصر_تنقل "الرئيسية" ايقونة "home" عنصر_تنقل "التفاصيل" ايقونة "info" }
}
'''
    out = io.StringIO()
    Interpreter(out=out).run(code)
    text = out.getvalue()
    for marker in ("[صفحة: الرئيسية]", "[بروفايل: مصطفى", "[بحث: دور]",
                   "[شريحة: الكل]", "[زر: حوار]", "[شيت: خيارات]",
                   "[شريط تنقل: الرئيسية | التفاصيل]"):
        assert marker in text, (marker, text)
    java, _n, _p = transpile(code)
    for needle in ("SahlUI.drawer(root)", "SahlUI.page(root", "SahlUI.avatar(",
                   "SahlUI.badge(", "SahlUI.search(", "SahlUI.chip(",
                   "SahlUI.divider(", "SahlUI.listView(",
                   "SahlUI.listItem(", "SahlUI.dialog(", "SahlUI.sheet(",
                   "SahlUI.tabs(", "SahlUI.confirm(", "SahlUI.back()",
                   "SahlUI.bottomNav(root", 'SahlUI.navigate("التفاصيل")'):
        assert needle in java, needle


def t_preview_and_gallery():
    with tempfile.TemporaryDirectory() as d:
        dest = create_project("prevapp", template="todo", parent=d)
        out, meta = write_preview(dest)
        assert out.endswith(os.path.join("build", "preview.json"))
        assert meta["counts"]["components"] >= 3, meta
        assert meta["counts"]["screens"] >= 2, meta
        assert "home" in meta["icons"] and meta["hot_reload"]["enabled"]
        assert not meta["errors"]
        assert preview_metadata(dest)["app_name"] == "prevapp"
    java, name, _p = transpile(gallery_source())
    assert name == "معرض المكونات"
    for needle in ("SahlUI.page", "SahlUI.dialog", "SahlUI.sheet", "SahlUI.drawer",
                   "SahlUI.bottomNav", "SahlUI.animated"):
        assert needle in java, needle


def t_export_project():
    with tempfile.TemporaryDirectory() as d:
        dest = create_project("expapp", template="app", parent=d)
        out = os.path.join(d, "exp.zip")
        export_project(dest, out)
        names = zipfile.ZipFile(out).namelist()
        for rel in ("sahl.json", "src/main.sahl", "src/screens/home.sahl",
                    "sahl_lang/cli.py", "sahl_lang/codegen.py", "sahlc.py",
                    "runtime/com/sahl/runtime/SahlUI.java",
                    ".github/workflows/build.yml"):
            assert rel in names, (rel, names)


def t_integrations_hook():
    with tempfile.TemporaryDirectory() as d:
        write(f"{d}/sahl.json", json.dumps({
            "name": "أ", "package": "com.mostafa.a", "entry": "src/main.sahl",
            "integrations": ["http", "طقس", "حساسات", "قاعدة_بيانات"]}))
        cfg = load_config(d)
        assert cfg.integrations == ["http", "طقس", "حساسات", "قاعدة_بيانات"]
        from sahl_lang.project import integration_permissions
        assert integration_permissions(cfg.integrations) == ["android.permission.INTERNET"]
    java, _n, _p = transpile(
        'تطبيق "أ" { زر "هات" { اجلب_رابط("https://example.com", دالة(نص_الرد) { تنبيه نص_الرد }) } }')
    assert "SahlRT.fetchUrl" in java
    out = io.StringIO()
    Interpreter(out=out).run(
        'احفظ_في_قاعدة("اسم", "مصطفى")\nاطبع اقرا_من_قاعدة("اسم", "")')
    assert out.getvalue().strip() == "مصطفى"


for name, fn in [
    ("الإصدار 1.3.0", t_version),
    ("استيراد ملفات متعددة (مفسر+محول+مرة واحدة)", t_multi_file),
    ("دورة استيراد وملف مفقود", t_cycle_and_missing),
    ("فحص دلالي", t_semantic),
    ("تطبيق في ملف مستورد (مشروع)", t_imported_app_project_mode),
    ("منشئ المشاريع (4 قوالب)", t_scaffolder),
    ("تحقق sahl.json", t_project_config_validation),
    ("مكونات وسمة في المحول", t_component_and_theme_codegen),
    ("التقاط متغير محلي في زر (ترقية لحقل)", t_captured_local_promotion),
    ("تنقل وحوارات ومكونات", t_navigation_dialogs_components),
    ("معاينة حية ومعرض مكونات", t_preview_and_gallery),
    ("تصدير مشروع كامل + مترجم", t_export_project),
    ("خطاف التكاملات integrations", t_integrations_hook),
]:
    check(name, fn)

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
