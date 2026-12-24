#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# اختبارات المكتبة القياسية والتصميم والقوالب
# شغلها: python3 tests/test_stdlib_templates.py
#
# طريقة التحقق من وحدات stdlib والقوالب: بنجمع مصدر الوحدة/الملفات
# مع برنامج قيادة صغير وبنشغله بالمفسر (combined-source)، لأن
# استيراد الملفات بالمسار لسه بيتبني. النتائج المتوقعة حقيقية
# ومحسوبة، مش مجرد إن الكود بيتحلل.
import io
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from sahl import Interpreter, Parser, tokenize  # noqa: E402

passed = failed = 0


def run(code):
    out = io.StringIO()
    Interpreter(out=out).run(code)
    return out.getvalue().strip()


def check(name, code, expected):
    global passed, failed
    try:
        got = run(code)
        assert got == expected, f"expected {expected!r} got {got!r}"
        passed += 1
        print(f"  ✓ {name}")
    except Exception as e:
        failed += 1
        print(f"  ✗ {name}: {e}")


def check_true(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed += 1
        print(f"  ✗ {name}: {detail}")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def strip_path_imports(src):
    """شيل سطور استورد "مسار" بس، وسيب استورد مكتبة أساسية."""
    return "\n".join(
        line for line in src.splitlines()
        if not re.match(r'\s*استورد\s+".*"\s*$', line)
    )


EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]"
)

# ============================================================
print("== مكتبة سهل القياسية (stdlib) ==")
# ============================================================

STDLIB_DRIVERS = {
    "رياضيات_متقدمة": (
        'اطبع نسبة_مئوية(25، 200)\nاطبع خصم(200، 25)\nاطبع بعد_الضريبة(100)\n'
        'اطبع تقريب(قبل_الضريبة(114))\nاطبع بين(150، 0، 100)\nاطبع عاملي(5)\n'
        'اطبع عاملي(0)\nاطبع فيبوناتشي(10)\nاطبع قاسم_مشترك_اكبر(48، 36)\n'
        'اطبع مضاعف_مشترك_اصغر(4، 6)\nاطبع هل_اولي(17)\nاطبع هل_اولي(18)\n'
        'اطبع قواسم(12)\nاطبع وتر_مثلث_قائم(3، 4)\nاطبع قسط_شهري(1200، 0، 12)\n'
        'اطبع متوسط_مرجح([10، 20]، [1، 3])\nاطبع تقريب_لأقرب(47، 5)\n'
        'اطبع اختيار_عشوائي([7])\nاطبع خلط([1])\nاطبع مئوية_لفهرنهايت(100)\n'
        'اطبع تقريب(مساحة_دائرة(10))',
        "12.5\n150\n114\n100\n100\n120\n1\n55\n12\n12\nصح\nغلط\n"
        "[1، 2، 3، 4، 6، 12]\n5\n100\n17.5\n45\n7\n[1]\n212\n314",
    ),
    "نصوص_متقدمة": (
        'اطبع عكس_نص("سهل")\nاطبع عد_كلمات("أهلا بيك في سهل")\n'
        'اطبع اختصر("123456789"، 5)\nاطبع حشو_يسار("7"، 3، "0")\n'
        'اطبع هل_رقمي("٠١٢٣")\nاطبع هل_عربي("سهل")\n'
        'اطبع نظف_مسافات("  أهلا   بيك ")\nاطبع استخراج_ارقام("اتصل 0100-123")\n'
        'اطبع هل_متناظر("خوخ")\nاطبع املأ_قالب("أهلا {الاسم}"، {"الاسم": "مصطفى"})\n'
        'اطبع كبر_اول_حرف_كل_كلمة("sahl language")\n'
        'اطبع احذف_علامات_الترقيم("أهلا، بيك!")\nاطبع جزء_من("مصروفاتي"، 0، 5)\n'
        'اطبع عد_تكرار_حرف("banana"، "a")\n'
        'اطبع يبدأ_بأي("https://example.com"، ["http://"، "https://"])\n'
        'اطبع حول_ارقام_عربية("٥٠")\nاطبع كرر_نص("ها"، 3)\n'
        'اطبع اول_كلمة("أهلا بيك")\nاطبع اخر_كلمة("أهلا بيك")',
        "لهس\n4\n1234…\n007\nصح\nصح\nأهلا بيك\n0100123\nصح\nأهلا مصطفى\n"
        "Sahl Language\nأهلا بيك\nمصروف\n3\nصح\n50\nهاهاها\nأهلا\nبيك",
    ),
    "قوائم_متقدمة": (
        'اطبع فريد([1، 2، 2، 3، 1])\nاطبع اكثر_تكرارا(["أ"، "ب"، "أ"])\n'
        'اطبع طبق([1، 2، 3]، دالة(س) { رجع س * س })\n'
        'اطبع صفي([1، 2، 3، 4]، دالة(س) { رجع س % 2 == 0 })\n'
        'اطبع اجمع_ب([1، 2، 3]، 0، دالة(أ، ب) { رجع أ + ب })\n'
        'اطبع قسم_لأجزاء([1، 2، 3، 4، 5]، 2)\nاطبع تقاطع([1، 2، 3]، [2، 3، 4])\n'
        'اطبع فرق([1، 2، 3]، [2])\n'
        'متغير م = تجميع_حسب(["أكل"، "أخرى"، "أكل"]، دالة(س) { رجع س })\n'
        'اطبع طول(مفاتيح_قاموس(م))\nاطبع طول(م["أكل"])\n'
        'اطبع ابحث_عن(["أ"، "ب"]، "ج")\nاطبع ابحث_عن([]، "أ")\n'
        'اطبع هل_مرتبة([])\nاطبع خذ_اول([1، 2، 3]، 0)\n'
        'اطبع هات_او({"أ": 1}، "ب"، 99)',
        "[1، 2، 3]\nأ\n[1، 4، 9]\n[2، 4]\n6\n[[1، 2]، [3، 4]، [5]]\n"
        "[2، 3]\n[1، 3]\n2\n2\n-1\n-1\nصح\n[]\n99",
    ),
    "وقت_وتاريخ": (
        'اطبع هل_سنة_كبيسة(2024)\nاطبع هل_سنة_كبيسة(2023)\n'
        'اطبع ايام_في_الشهر(2024، 2)\nاطبع اسم_الشهر(3)\nاطبع اسم_الشهر(12)\n'
        'اطبع اسم_يوم_الاسبوع(2026، 12، 22)\nاطبع تنسيق_تاريخ(5، 3، 2026)\n'
        'اطبع تنسيق_تاريخ_طويل(5، 3، 2026)\n'
        'اطبع فرق_ايام(2026، 1، 1، 2026، 1، 31)\n'
        'متغير ت = اضف_ايام(2026، 1، 31، 1)\n'
        'اطبع تنسيق_تاريخ(ت["يوم"]، ت["شهر"]، ت["سنة"])\n'
        'متغير ت2 = اضف_ايام(2026، 1، 1، -1)\n'
        'اطبع تنسيق_تاريخ(ت2["يوم"]، ت2["شهر"]، ت2["سنة"])\n'
        'اطبع وقت_نسبي(30)\nاطبع وقت_نسبي(120)\nاطبع وقت_نسبي(300)\n'
        'اطبع وقت_نسبي(7200)\nاطبع وقت_نسبي(86400)\nاطبع تنسيق_مدة(3725)\n'
        'اطبع عمر_بالسنوات(سنة() - 20، 1، 1)',
        "صح\nغلط\n29\nمارس\nديسمبر\nالثلاثاء\n05/03/2026\n5 مارس 2026\n30\n"
        "01/02/2026\n31/12/2025\nمنذ لحظات\nمنذ دقيقتين\nمنذ 5 دقائق\n"
        "منذ ساعتين\nمنذ يوم\n01:02:05\n20",
    ),
    "تحقق": (
        'اطبع هل_بريد_الكتروني("mostafa@example.com")\n'
        'اطبع هل_بريد_الكتروني("mostafa@")\n'
        'اطبع نظف_هاتف("+20 100-123-4567")\n'
        'اطبع هل_هاتف_مصري("٠١٠٠١٢٣٤٥٦٧")\nاطبع هل_هاتف_مصري("01301234567")\n'
        'اطبع هل_رقم_قومي_مصري("29001011234567")\n'
        'اطبع هل_رقم_قومي_مصري("29013011234567")\n'
        'اطبع قوة_كلمة_السر("Sahl2026!")\nاطبع وصف_قوة_كلمة_السر("abc")\n'
        'اطبع طول(رسائل_خطأ_تسجيل(""، "غلط"، "123"، "abc"))\n'
        'اطبع طول(رسائل_خطأ_تسجيل("مصطفى حسين"، "mostafa@example.com"، "01001234567"، "Sahl2026!"))\n'
        'اطبع هل_تاريخ_صحيح(29، 2، 2024)\nاطبع هل_تاريخ_صحيح(29، 2، 2023)\n'
        'اطبع هل_مبلغ_صحيح("٥٠")\nاطبع هل_رابط("https://example.com")\n'
        'اطبع هل_اسم_صحيح("مصطفى حسين")',
        "صح\nغلط\n01001234567\nصح\nغلط\nصح\nغلط\n4\nضعيفة جدًا\n4\n0\n"
        "صح\nغلط\nصح\nصح\nصح",
    ),
    "تنسيق": (
        'اطبع فواصل_الالاف(1234567)\nاطبع فواصل_الالاف(-12345.5)\n'
        'اطبع جنيه(1250)\nاطبع جنيه_بكسور(1250.5)\nاطبع جنيه_بكسور(100)\n'
        'اطبع رقم_مختصر(999)\nاطبع رقم_مختصر(1500)\nاطبع رقم_مختصر(2500000)\n'
        'اطبع نص_عشري(2.5، 2)\nاطبع حشو_اصفار(7، 3)\nاطبع نسبة(75)\n'
        'اطبع حجم_ملف(500)\nاطبع حجم_ملف(1536)\nاطبع ارقام_عربية("2026")\n'
        'اطبع ارقام_غربية("٢٠٢٦")\n'
        'اطبع جمع_عربي(1، "مصروف"، "مصروفان"، "مصروفات"، "مصروفًا")\n'
        'اطبع جمع_عربي(5، "مصروف"، "مصروفان"، "مصروفات"، "مصروفًا")\n'
        'اطبع جمع_عربي(20، "مصروف"، "مصروفان"، "مصروفات"، "مصروفًا")\n'
        'اطبع هاتف_منسق("01001234567")\nاطبع ترتيبي(3)',
        "1,234,567\n-12,345.5\n1,250 جنيه\n1,250 جنيه و 50 قرش\n100 جنيه\n"
        "999\n1.5 ألف\n2.5 مليون\n2.50\n007\n75٪\n500 بايت\n1.5 كيلوبايت\n"
        "٢٠٢٦\n2026\nمصروف واحد\n5 مصروفات\n20 مصروفًا\n0100 123 4567\nالثالث",
    ),
    "تخزين": (
        'اطبع اقرا_نص("مفتاح"، "افتراضي")\nاطبع اقرا_رقم("عدد"، 42)\n'
        'اطبع اقرا_منطقي("مفتاح"، صح)\nاطبع قائمة_من_نص("أ|ب|ج")\n'
        'اطبع نص_من_قائمة(["أ"، "ب"])\n'
        'متغير ق = قاموس_من_نص("أ=1\\nب=2")\nاطبع ق["ب"]\n'
        'اطبع نص_من_قاموس({"أ": "1"})\nاطبع زود_عداد("فتح")\n'
        'اطبع هل_اول_فتح()\nمتغير كاش = مخزن_مؤقت()\n'
        'كاش.عين("اسم"، "مصطفى")\nاطبع كاش.هات("اسم"، "؟")\n'
        'اطبع كاش.فيه_مفتاح("اسم")\nاطبع كاش.عدد()\n'
        'كاش.امسح("اسم")\nاطبع كاش.عدد()',
        # [حفظ] من زود_عداد: المفسر بيطبعها بدل الحفظ الحقيقي على الهاتف
        "افتراضي\n42\nصح\n[أ، ب، ج]\nأ|ب\n2\nأ=1\n[حفظ]\n1\nصح\n"
        "مصطفى\nصح\n1\n0",
    ),
    "إحصاء": (
        'اطبع وسيط([3، 1، 2])\nاطبع وسيط([1، 2، 3، 4])\n'
        'اطبع منوال([1، 2، 2، 3])\nاطبع مدى_القيم([2، 9، 4])\n'
        'اطبع تباين([2، 4، 4، 4، 5، 5، 7، 9])\n'
        'اطبع انحراف_معياري([2، 4، 4، 4، 5، 5، 7، 9])\n'
        'اطبع مئوي([1، 2، 3، 4، 5، 6، 7، 8، 9، 10]، 90)\n'
        'اطبع مجموع_تراكمي([1، 2، 3])\nاطبع فروق_متتالية([1، 4، 9])\n'
        'اطبع فروق_متتالية([5])\nاطبع معدل_نمو(100، 125)\n'
        'اطبع متوسط_متحرك([1، 2، 3، 4]، 2)\n'
        'اطبع تقريب(ارتباط([1، 2، 3]، [2، 4، 6]) * 100) / 100\n'
        'متغير خ = انحدار_خطي([1، 2، 3]، [2، 4، 6])\n'
        'اطبع خ["الميل"]\nاطبع خ["التقاطع"]\n'
        'اطبع توزيع_تكراري(["أ"، "ب"، "أ"])["أ"]\n'
        'متغير م = ملخص([10، 20، 30])\nاطبع م["المتوسط"]\nاطبع م["الوسيط"]\n'
        'حاول { اطبع وسيط([]) } امسك خطأ { اطبع "اتمسك" }',
        "2\n2.5\n2\n7\n4\n2\n9\n[1، 3، 6]\n[3، 5]\n[]\n25\n"
        "[1.5، 2.5، 3.5]\n1\n2\n0\n2\n20\n20\nاتمسك",
    ),
}

for module, (driver, expected) in STDLIB_DRIVERS.items():
    src = read("stdlib", module + ".sahl")
    check(f"stdlib/{module}.sahl", src + "\n" + driver, expected)
    check_true(f"stdlib/{module}.sahl من غير إيموجي",
               not EMOJI.search(src))

stdlib_readme = read("stdlib", "README.md")
for module in STDLIB_DRIVERS:
    check_true(f"stdlib/README بيذكر {module}", module in stdlib_readme)

# ============================================================
print("== نظام التصميم (design) ==")
# ============================================================

tokens = json.loads(read("design", "tokens.json"))
check_true("tokens.json: لون أساسي calm",
           tokens["color"]["calm-light"]["accent"] == "#256B57")
check_true("tokens.json: فاتح وداكن هادئين",
           tokens["color"]["calm-dark"]["background"] == "#101010"
           and tokens["color"]["calm-light"]["background"] == "#FBFBF9")
check_true("tokens.json: تدوير بطاقة 20 وزر دائري",
           tokens["radius"]["cardDp"] == 20
           and tokens["radius"]["buttonDp"] == 999)
check_true("tokens.json: حركة دخول 260ms",
           tokens["motion"]["enter"]["durationMs"] == 260)

# التوكنز لازم تطابق ثوابت الـruntime الفعلية
runtime_ui = read("runtime", "com", "sahl", "runtime", "SahlUI.java")
for const, key in [("BG", "background"), ("SURFACE", "surface"),
                   ("ACCENT", "accent"), ("ACCENT_SOFT", "accentSoft"),
                   ("TEXT", "text"), ("OUTLINE", "outline")]:
    m = re.search(rf"{const} = 0xFF([0-9A-F]{{6}})", runtime_ui)
    check_true(f"توكن {key} مطابق للـruntime ({const})",
               m is not None
               and tokens["color"]["calm-light"][key] == "#" + m.group(1),
               f"runtime={m.group(1) if m else None} "
               f"token={tokens['color']['calm-light'][key]}")

for theme in ["هادي", "داكن", "أزرق"]:
    data = json.loads(read("design", "themes", theme + ".json"))
    check_true(f"ثيم {theme}.json كامل الألوان",
               all(k in data["color"] for k in
                   ["background", "surface", "text", "accent",
                    "teal", "gold", "error"]))
    src = read("design", "themes", f"ثيم_{theme}.sahl")
    out = run(src + '\nاطبع اسم_الثيم\nاطبع لون_الأساسي\nاطبع وصف_الثيم()')
    check_true(f"ثيم_{theme}.sahl بيشتغل",
               data["color"]["accent"] in out and theme.split()[0] in out,
               out)

icons = json.loads(read("assets", "material-icons.json"))
icons_md = read("design", "icons.md")
check_true("كتالوج الأيقونات 45 أيقونة", len(icons) == 45, str(len(icons)))
missing = [name for name in icons if f"`{name}`" not in icons_md]
check_true("icons.md بيغطي كل الأيقونات", not missing, str(missing))

for doc in ["README.md", "components.md", "gallery.md", "navigation.md",
            "dialogs.md", "icons.md", "motion.md", "animation.md",
            "live-preview.md"]:
    content = read("design", doc)
    check_true(f"design/{doc} موجود ومحترم الحجم ومن غير إيموجي",
               len(content) > 800 and not EMOJI.search(content),
               f"len={len(content)}")

components_md = read("design", "components.md")
for comp in ["بطاقة", "زر", "صف", "عمود", "حقل", "مفتاح", "شريط_تقدم",
             "متحرك", "قائمة", "بحث", "بروفايل", "شريحة", "فاصل",
             "شارة", "إعدادات", "ترحيب"]:
    check_true(f"components.md بيشرح {comp}", comp in components_md)

# ============================================================
print("== القوالب (templates) ==")
# ============================================================

REQUIRED = [
    "sahl.json", "README.md", "config/app.json",
    "src/main.sahl", "src/screens/home.sahl",
    "src/components/header.sahl", "src/services/storage.sahl",
    "src/models/item.sahl", "src/themes/theme.sahl",
    "assets/README.md", "assets/icons/README.md",
    "assets/lottie/README.md", "tests/test_main.sahl",
    "docs/README.md", "design/tokens.json", "design/colors.md",
    "build/README.md",
]
TEMPLATES = {"app": "تطبيقي", "expenses": "مصروفاتي",
             "todo": "مهامي", "calculator": "حاسبتي"}
APP_EXTRA = ["src/screens/explore.sahl", "src/screens/settings.sahl",
             "src/components/bottom_nav.sahl"]


def template_sahl_files(base):
    found = []
    for dirpath, _dirs, files in os.walk(base):
        for f in sorted(files):
            if f.endswith(".sahl"):
                found.append(os.path.join(dirpath, f))
    return sorted(found)


for name, ar_name in TEMPLATES.items():
    base = os.path.join(ROOT, "templates", name)
    required = REQUIRED + (APP_EXTRA if name == "app" else [])
    missing = [r for r in required
               if not os.path.isfile(os.path.join(base, r))]
    check_true(f"قالب {name}: الهيكل كامل", not missing, str(missing))

    manifest = json.loads(read("templates", name, "sahl.json"))
    check_true(f"قالب {name}: sahl.json صالح ونقطة دخوله موجودة",
               manifest["entry"] == "src/main.sahl"
               and manifest["nameAr"] == ar_name
               and os.path.isfile(os.path.join(base, manifest["entry"])))
    app_cfg = json.loads(read("templates", name, "config", "app.json"))
    check_true(f"قالب {name}: config/app.json صالح وRTL",
               app_cfg["rtl"] is True and app_cfg["package"] == manifest["package"])
    tpl_tokens = json.loads(read("templates", name, "design", "tokens.json"))
    check_true(f"قالب {name}: design/tokens.json صالح",
               tpl_tokens["radiusDp"]["card"] == 26
               and tpl_tokens["color"]["accent"].startswith("#"))

    main_src = read("templates", name, "src", "main.sahl")
    Parser(tokenize(main_src)).parse()
    check_true(f"قالب {name}: main.sahl بيتحلل وفيه تطبيق واحد",
               len(re.findall(r'(?m)^تطبيق\s+"', main_src)) == 1)

    # كل استيراد بمسار في main لازم يشاور على ملف موجود فعلاً
    imports = re.findall(r'استورد\s+"([^"]+)"', main_src)
    bad_imports = [i for i in imports
                   if not os.path.isfile(os.path.join(base, "src", i))]
    check_true(f"قالب {name}: استيرادات main كلها موجودة ({len(imports)})",
               imports and not bad_imports, str(bad_imports))

    # كل ملفات سهل بتتحلل، ومفيش تطبيق غير في main، ومفيش إيموجي
    parse_errors, stray_app, emoji_files = [], [], []
    for path in template_sahl_files(base):
        src = open(path, encoding="utf-8").read()
        try:
            Parser(tokenize(src)).parse()
        except Exception as e:
            parse_errors.append(f"{os.path.basename(path)}: {e}")
        if not path.endswith(os.path.join("src", "main.sahl")) \
                and re.search(r'(?m)^تطبيق\s+"', src):
            stray_app.append(os.path.basename(path))
        if EMOJI.search(src):
            emoji_files.append(os.path.basename(path))
    check_true(f"قالب {name}: كل ملفات .sahl بتتحلل",
               not parse_errors, str(parse_errors))
    check_true(f"قالب {name}: مفيش بلوك تطبيق بره main",
               not stray_app, str(stray_app))
    check_true(f"قالب {name}: مفيش إيموجي في الواجهة",
               not emoji_files, str(emoji_files))

    # تشغيل القالب كله بالمفسر بطريقة التجميع (من غير استيراد مسارات)
    order = ["src/themes/theme.sahl", "src/state.sahl",
             "src/models/item.sahl", "src/services/storage.sahl"]
    svc_folder = os.path.join(base, "src", "services")
    for f in sorted(os.listdir(svc_folder)):
        if f.endswith(".sahl") and f != "storage.sahl":
            order.append(f"src/services/{f}")
    for sub in ["src/components", "src/screens"]:
        folder = os.path.join(base, sub)
        for f in sorted(os.listdir(folder)):
            if f.endswith(".sahl"):
                order.append(f"{sub}/{f}")
    order.append("src/main.sahl")
    combined = "\n".join(
        strip_path_imports(read("templates", name, *rel.split("/")))
        for rel in order
    )
    try:
        out = run(combined)
        check_true(f"قالب {name}: بيشتغل كامل بالمفسر",
                   ar_name in out and "[زر:" in out, out[:200])
    except Exception as e:
        check_true(f"قالب {name}: بيشتغل كامل بالمفسر", False, str(e))

    # اختبارات منطق القالب نفسه
    logic = "\n".join([
        read("templates", name, "src", "themes", "theme.sahl"),
        read("templates", name, "src", "models", "item.sahl"),
        read("templates", name, "src", "services", "storage.sahl"),
        strip_path_imports(read("templates", name, "tests", "test_main.sahl")),
    ])
    check(f"قالب {name}: tests/test_main.sahl",
          logic, f"نجحت اختبارات قالب {name}")

print(f"\nالنتيجة: {passed} نجح، {failed} فشل")
sys.exit(1 if failed else 0)
