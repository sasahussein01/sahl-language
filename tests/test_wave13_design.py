#!/usr/bin/env python3
# اختبارات موجة 13 (تصميم غني): زجاج سائل/تدرجات/حزم خطوط/توكنات
# واجهات سهل الموثقة (لدليل الوكلاء AGENTS):
#   زجاج_سائل { } | زجاج_سائل({"شفافية":0.55,"ضبابية":18,"حواف":28}) { }
#   زجاج_سائل(عنصر، مواصفة؟) — تطبيق من غير ضبابية خلفية
#   زر_زجاجي("نص"، "icon"؟، دالة؟) | بطاقة_زجاجية(مواصفة؟)
#   خلفية_متدرجة() | (["#..","#.."]، "قطري"؟) | (عنصر، ألوان، اتجاه؟)
#   بطاقة_متدرجة(مواصفة؟) | زر_متدرج("نص"، "icon"؟، دالة؟)
#   متدرجة({"ألوان":[...],"اتجاه":"قطري"}) { } | زجاجية(مواصفة؟) { }
#   حزمة_خط("اسم"، {"عادي":"fonts/plex.ttf","عنوان":"fonts/kufi.ttf"})
#   حزمة_خط("اسم") | طبق_خط(عنصر، "عنوان") | حزم_خطوط()
#   حزمة_الخط_الحالية() | يدعم_ضبابية_زجاج()
#   خصص(عنصر، {"تدرج":[...]} / {"زجاج":صح} / {"خط_نمط":"عنوان"})
# حدود صادقة: ضبابية الخلفية الحقيقية API 31+ بس (RenderEffect على
# لقطة من ورا العنصر في صورة الكتلة)؛ تحت كده شفافية وحدود ولمعة
# وظل من غير ادعاء blur، والمفسر بيقول يدعم_ضبابية_زجاج()=غلط.
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sahl import Interpreter, SahlError
from sahl_lang.codegen import transpile
from sahl_lang.semantic import check as semantic_check
from sahl_lang.parser import Parser
from sahl_lang.lexer import tokenize
from sahl_lang.wave13_design import (validate_design_spec,
                                    validate_font_pack, validate_colors)

passed = failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn(); passed += 1; print(f"  ✓ {name}")
    except Exception as e:
        failed += 1; print(f"  ✗ {name}: {e}")


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue()


APP = '''
تطبيق "تصميم" {
    حزمة_خط("هادي", {"عادي": "fonts/plex.ttf",
                     "عنوان": {"ملف": "fonts/kufi.ttf", "حجم": 20}})
    توكن_تصميم("شفافية_زجاج", 0.6)
    توكن_تصميم("ضبابية_زجاج", 22)
    توكن_تصميم("تدرج_3", "#7fb894")
    توكن_تصميم("حواف_كبسولة", 999)
    توكن_تصميم("توكني_الخاص", 42)
    اطبع قيمة_توكن("شفافية_زجاج")
    اطبع قيمة_توكن("glass_blur")
    اطبع قيمة_توكن("تدرج_ج")
    اطبع قيمة_توكن("توكني_الخاص")
    صفحة "الرئيسية" {
        خلفية_متدرجة(["#FBFBF9", "#E3EFE9"], "عمودي")
        زجاج_سائل({"شفافية": 0.55, "ضبابية": 18, "حواف": 28}) {
            عنوان "زجاج سائل"
            وصف "شفاف بلمعة وحدود متدرجة"
        }
        زجاج_سائل { وصف "من غير مواصفة" }
        liquid_glass { وصف "english block" }
        زجاجية({"لمعة": 0.4}) { وصف "زجاجية" }
        متدرجة({"ألوان": ["#256B57", "#4E8A74", "#7FB894"],
                "اتجاه": "قطري"}) {
            عنوان "بطاقة متدرجة"
        }
        متغير بطاقة1 = بطاقة_متدرجة({"ظل": 10})
        متغير بطاقة2 = بطاقة_زجاجية({"حواف": 32})
        زر_متدرج("ابدأ", "check", دالة() { })
        زر_زجاجي("إلغاء", دالة() { })
        متغير عنواني = نص_عرض("أهلا")
        طبق_خط(عنواني, "عنوان")
        زجاج_سائل(عنواني, {"لمعة": 0.5})
        خلفية_متدرجة(عنواني, ["#256B57", "#7FB894"], "أفقي")
        خصص(عنواني, {"تدرج": ["#256B57", "#7FB894"], "حواف": 24,
                      "ظل": 8, "خط_نمط": "عنوان"})
        اطبع حزم_خطوط()
        اطبع حزمة_الخط_الحالية()
        اطبع يدعم_ضبابية_زجاج()
    }
}
'''


def _interp():
    out = run(APP)
    for needle in ("0.6", "22", "#7FB894", "42", "[زجاج سائل]",
                   "زجاج سائل", "بطاقة متدرجة", "[زر: ابدأ]",
                   "[زر: إلغاء]", "[هادي]", "هادي", "غلط"):
        assert needle in out, (needle, out)
check("زجاج سائل وتدرجات وحزمة خط بالمفسر", _interp)


def _codegen():
    java, _name, _ = transpile(APP)
    for needle in ("SahlDesign.liquidGlass", "SahlDesign.glass",
                   "SahlDesign.gradientCard",
                   "SahlDesign.gradientButton",
                   "SahlDesign.glassButton",
                   "SahlDesign.gradientBackground",
                   "SahlDesign.fontPack", "SahlDesign.applyFontStyle",
                   "SahlDesign.applyLiquidGlass",
                   "SahlDesign.supportsGlassBlur",
                   "SahlDesign.fontPacks",
                   "SahlDesign.currentFontPack", "SahlDesign.style"):
        assert needle in java, needle
check("المترجم بيولد واجهات التصميم الغني", _codegen)


def _font_pack_state():
    out = run('''
متغير نتيجة = حزمة_خط("حزمتي", {"عادي": "fonts/nope.ttf",
                                 "عريض": "fonts/nope-bold.ttf"})
اطبع نتيجة["مطبق"]
اطبع نتيجة["مفقود"]
اطبع حزمة_خط("حزمتي")["مطبق"]
اطبع حزمة_خط("مش_موجودة")["مطبق"]
اطبع حزمة_الخط_الحالية()
''')
    for needle in ("صح", "عادي", "عريض", "غلط", "حزمتي"):
        assert needle in out, (needle, out)
check("حزمة خط: ملفات ناقصة بتتبلغ وإعادة تطبيق واسم مجهول", _font_pack_state)


def _tokens():
    out = run('''
توكن_تصميم("شفافية_زجاج", 5)
اطبع قيمة_توكن("شفافية_زجاج")
توكن_تصميم("زاوية_تدرج", 720)
اطبع قيمة_توكن("زاوية_تدرج")
طبق_توكنات({"حواف_زجاج": 40, "ظل_ناعم": 12, "مخصص_جديد": "قيمة"})
اطبع قيمة_توكن("حواف_زجاج")
اطبع قيمة_توكن("مخصص_جديد")
اطبع توكنات_تصميم()["شفافية_حدود_زجاج"]
''')
    for needle in ("0.95", "360", "40", "قيمة", "0.55"):
        assert needle in out, (needle, out)
check("توكنات زجاج/تدرج/ظل بحدود وتوكنات مخصصة حرة", _tokens)


def _spec_validation():
    assert validate_design_spec({"opacity": 2}, "glass")["شفافية"] == 0.95
    assert validate_colors(["#256b57", "#4E8A74"]) == ["#256B57", "#4E8A74"]
    pack = validate_font_pack({"title": "fonts/kufi.ttf"})
    assert pack["عنوان"]["ملف"] == "fonts/kufi.ttf"
    for bad in (lambda: validate_design_spec({"مفتاح_غريب": 1}, "glass"),
                lambda: validate_design_spec({"لون": "أحمر"}, "glass"),
                lambda: validate_colors(["#256B57"]),
                lambda: validate_font_pack({"نمط_غريب": "fonts/x.ttf"}),
                lambda: validate_font_pack({"عادي": "../secret.ttf"})):
        try:
            bad()
        except SahlError:
            continue
        raise AssertionError("مواصفة غلط عدت من غير خطأ")
check("التحقق من مواصفات الزجاج والتدرج وحزم الخطوط", _spec_validation)


def _semantic_literals():
    bad = [
        'تطبيق "س" { صفحة "أ" { زجاج_سائل({"شفافية": "عالية"}) { } } }',
        'تطبيق "س" { حزمة_خط("ح", {"نمط_غريب": "fonts/x.ttf"}) }',
        'تطبيق "س" { صفحة "أ" { خلفية_متدرجة(["#256B57"]) } }',
        'تطبيق "س" { صفحة "أ" { متغير ع = نص_عرض("س")\n'
        'طبق_خط(ع, "نمط_غريب") } }',
    ]
    for code in bad:
        try:
            semantic_check(Parser(tokenize(code)).parse())
        except SahlError:
            continue
        raise AssertionError(f"فحص دلالي عدى: {code}")
    semantic_check(Parser(tokenize(APP)).parse())
check("الفحص الدلالي بيمسك مواصفات حرفية غلط", _semantic_literals)


def _runtime_honesty():
    root = os.path.join(os.path.dirname(__file__), "..")
    design = open(os.path.join(
        root, "runtime", "com", "sahl", "runtime", "SahlDesign.java"),
        encoding="utf-8").read()
    for needle in ("RenderEffect.createBlurEffect",
                   "Build.VERSION.SDK_INT >= 31",
                   "LiquidGlassDrawable", "createBlurEffect",
                   "installBackdropBlur", "fontPack", "applyFontStyle",
                   "gradientButton", "glassButton",
                   "gradientBackground", "supportsGlassBlur"):
        assert needle in design, needle
    # الضبابية محروسة بـAPI 31 ومفيش تطبيق RenderEffect على العنصر
    # نفسه (ده كان هيضبب النص مش الخلفية)
    assert "backdrop.setRenderEffect" in design
    assert "content.setRenderEffect" not in design
    assert "wrapper.setRenderEffect" not in design
check("الـruntime: ضبابية خلفية API31+ بس ومن غير تضبيب المحتوى",
      _runtime_honesty)


def _old_forms_still_work():
    out = run('''
تطبيق "قديم" {
    خط_مخصص("fonts/kufi.ttf")
    صفحة "أ" {
        زجاجية { وصف "زجاج" }
        متدرجة { عنوان "تدرج" }
        بطاقة { عنوان "بطاقة" }
    }
}
''')
    assert "زجاج" in out and "تدرج" in out and "بطاقة" in out, out
    java, _n, _ = transpile(
        'تطبيق "قديم" { صفحة "أ" { زجاجية { وصف "ز" } '
        'متدرجة { عنوان "ت" } } }')
    assert "SahlDesign.glass" in java
    assert "SahlDesign.gradientCard" in java
check("الصيغ القديمة زجاجية/متدرجة/خط_مخصص لسه شغالة",
      _old_forms_still_work)


print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
